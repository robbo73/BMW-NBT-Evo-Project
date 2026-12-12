#!/usr/bin/env python3
"""Read-only time series of the stock engine.RPMSpeed value field, while an external
subscription (for example AAIdrive via Connected Apps) is live.

Uses the unchanged ../native-cache-reader transport and object checks (SSHMemory,
CacheGraph, inspect_rpm_property). It only reads /proc/PID/as through stock `dd`:
no CDS session, subscribe, get, packet, injection, write, library load or restart.

What is read, per distinct ICarDataServer provider (at most four):
  * the engine.RPMSpeed property state before and after (bind flag, handler list);
  * a series of the CEngineSpeed2 proxy block (vehicle+0x4508): vtable at +0,
    registration word +0x10, valid byte +0x60, raw u16 +0x78 (RPM = raw/4).
    This is the field the stock property getter reads (static-findings.md).

Read budget: the tool stops sampling before 480 calls / 240 KiB, below the
transport's own 512 / 256 KiB, and keeps a reserve for the final checks.

Default is mappings-only (zero memory reads); --read-values is required.
Offline status: fixture-tested only. Owner-gated car read; not scheduled.
"""
import argparse
import json
from pathlib import Path
import struct
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'native-cache-reader'))
from nbt_native_cache import CacheGraph, Refuse, SSHMemory, require, u32  # noqa: E402
from rpm_property_locator import inspect_rpm_property  # noqa: E402

MAX_PROVIDERS = 4
MAX_SAMPLES = 120
MIN_INTERVAL, MAX_INTERVAL = 0.25, 5.0
CALL_CAP, BYTE_CAP = 480, 240 * 1024
RECHECK_EVERY = 10
BLOCK = 0x7c


def budget_left(graph):
    memory = graph.memory
    return CALL_CAP - memory.calls, BYTE_CAP - memory.total


def decode(block, layout):
    raw = struct.unpack_from('<H', block, layout['raw_offset'])[0]
    valid = bool(block[layout['valid_offset']])
    registered = bool(u32(block, layout['registration_offset']))
    rpm = raw // 4 if registered and valid and raw != 65535 and raw // 4 <= 9000 else None
    return raw, valid, registered, rpm


def series(graph, tls, provider, count, interval, reserve_calls, sleep=time.sleep, clock=time.monotonic):
    """Sample the proxy block `count` times; stop early (never exceed) on budget."""
    require(1 <= count <= MAX_SAMPLES, 'Sample count outside 1..%d' % MAX_SAMPLES)
    require(MIN_INTERVAL <= interval <= MAX_INTERVAL, 'Interval outside %.2f..%.1f s' % (MIN_INTERVAL, MAX_INTERVAL))
    layout = graph.layout
    require(graph.word(tls + 8) == provider, 'Cached provider changed before series')
    chain = graph.proxy(provider)
    speed = chain[2]
    samples, truncated = [], False
    for index in range(count):
        calls, nbytes = budget_left(graph)
        if calls <= reserve_calls + 1 or nbytes <= BLOCK * 4 + 4096:
            truncated = True
            break
        if index:
            sleep(interval)
        block = graph.read(speed, BLOCK)
        require(u32(block) == layout['engine_speed_vtable'], 'Speed proxy vtable changed during series')
        raw, valid, registered, rpm = decode(block, layout)
        samples.append({'monotonic_time': clock(), 'raw_u16': raw, 'status_valid': valid,
                        'registration_word_nonzero': registered, 'cached_rpm': rpm})
        if (index + 1) % RECHECK_EVERY == 0:
            require(graph.word(tls + 8) == provider and graph.proxy(provider) == chain,
                    'Object chain changed during series')
    require(graph.word(tls + 8) == provider and graph.proxy(provider) == chain,
            'Object chain changed during series')
    return {'proxy_address': hex(speed), 'requested_samples': count, 'samples': samples,
            'truncated_by_read_budget': truncated, 'summary': summarise(samples)}


def summarise(samples):
    valid = [s['cached_rpm'] for s in samples if s['cached_rpm'] is not None]
    raws = [s['raw_u16'] for s in samples]
    steps = [abs(b - a) for a, b in zip(valid, valid[1:])]
    result = {
        'sample_count': len(samples), 'valid_count': len(valid),
        'distinct_raw_count': len(set(raws)),
        'distinct_valid_rpm': sorted(set(valid))[:32],
        'min_rpm': min(valid) if valid else None, 'max_rpm': max(valid) if valid else None,
        'largest_step_rpm': max(steps) if steps else None,
        'span_seconds': (samples[-1]['monotonic_time'] - samples[0]['monotonic_time']) if len(samples) > 1 else 0.0,
    }
    if len(set(valid)) > 1:
        result['value_change'] = 'valid_values_changed'
        result['interpretation'] = (
            'The stock CEngineSpeed2 field that the engine.RPMSpeed getter reads held changing valid '
            'values in this provider during the series. It does not show delivery to any CDS client, '
            'update cadence, cluster agreement, or anything about our own app.')
    elif valid:
        result['value_change'] = 'valid_but_constant'
        result['interpretation'] = ('Valid but unchanged in this series. Freshness is unverified: a '
                                    'constant value is not proof of a live or a stale feed.')
    else:
        result['value_change'] = 'no_valid_value'
        result['interpretation'] = ('No valid sample in this provider. Raw values are not RPM when '
                                    'invalid. This provider may not back the live subscription.')
    return result


def observe(graph, providers, samples, interval, sleep=time.sleep, clock=time.monotonic):
    """providers: [(scope, tls, provider)] as returned by CacheGraph.scope_providers."""
    by_provider = {}
    for scope, tls, provider in providers:
        by_provider.setdefault(provider, []).append((scope, tls))
    require(len(by_provider) <= MAX_PROVIDERS, 'More than four distinct providers; stop for review')

    rows, property_cost = [], 0
    for provider, associations in by_provider.items():
        first_scope, first_tls = associations[0]
        chain = graph.proxy(provider)
        before_calls = graph.memory.calls
        try:
            state = inspect_rpm_property(graph, provider, expected_proxy=chain[2])
        except Refuse as error:  # recorded; this provider is then not sampled
            state = {'current_state': 'inspection_stopped', 'reason': str(error)}
        property_cost = max(property_cost, graph.memory.calls - before_calls)
        rows.append({'scope_address': hex(first_scope),
                     'scope_addresses': [hex(scope) for scope, _ in associations],
                     'provider_address': hex(provider), 'tls': first_tls,
                     'provider': provider, 'property_before': state})
    bound = [r for r in rows if r['property_before'].get('current_state') == 'bound_with_handlers']
    targets = bound or [r for r in rows if r['property_before'].get('current_state') != 'inspection_stopped']
    reserve = len(targets) * (property_cost + 16)
    per_target = max(1, samples)
    for row in targets:
        row['series'] = series(graph, row['tls'], row['provider'], per_target, interval,
                               reserve, sleep=sleep, clock=clock)
    for row in targets:
        try:
            row['property_after'] = inspect_rpm_property(graph, row['provider'])
        except Refuse as error:  # keep the series; report the final-check stop
            row['property_after'] = {'current_state': 'inspection_stopped', 'reason': str(error)}
    for provider, associations in by_provider.items():
        for tls in {tls for _, tls in associations}:
            require(graph.word(tls + 8) == provider,
                    'A scope cache changed providers during the observation')
    for row in rows:
        row.pop('tls'), row.pop('provider')
        if 'series' not in row:
            row['series'] = ('not sampled: property inspection stopped'
                             if row['property_before'].get('current_state') == 'inspection_stopped' else
                             'not sampled: another provider had a bound engine.RPMSpeed property')
    return {
        'selection': ('providers with a bound engine.RPMSpeed property' if bound else
                      'no bound engine.RPMSpeed property found; all providers sampled for context'),
        'providers': rows,
        'live_cds_callback_verified': False, 'delivery_to_our_app_verified': False,
        'cluster_agreement_verified': False, 'freshness': 'unverified',
        'snapshot_consistency': 'values intentionally unchecked between samples; object chain rechecked',
    }


def main(argv=None, memory_factory=SSHMemory, sleep=time.sleep):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--pid', type=int, required=True, help='Fresh HmiMain3D PID on hu-omap')
    parser.add_argument('--target', default='root@192.168.16.101')
    parser.add_argument('--read-values', action='store_true', help='Default is mappings-only, zero memory reads')
    parser.add_argument('--samples', type=int, default=40, help='Per sampled provider (1..%d)' % MAX_SAMPLES)
    parser.add_argument('--interval', type=float, default=0.5, help='Seconds between samples')
    parser.add_argument('--phone-note', default='', help='Owner note, e.g. AAIdrive RPM seen during the run')
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args(argv)
    require(not args.output.exists() and not args.output.is_symlink(), 'Output already exists; preserve it first')
    require(1 <= args.samples <= MAX_SAMPLES and MIN_INTERVAL <= args.interval <= MAX_INTERVAL,
            'Samples or interval outside the reviewed bounds')
    layout = json.loads((Path(__file__).resolve().parents[1] / 'native-cache-reader' /
                         'vehicle-layout.json').read_text())
    report = {'pid': args.pid, 'mode': 'values' if args.read_values else 'mappings-only',
              'purpose': 'Read the stock engine.RPMSpeed value field over time; no CDS call, packet or write',
              'phone_note': args.phone_note, 'live_cds_callback_verified': False}
    memory = None
    try:
        memory = memory_factory(args.target, args.pid)
        report['mappings'] = {k: hex(v) for k, v in memory.bases.items()}
        if args.read_values:
            graph = CacheGraph(memory, memory.bases, layout)
            graph.verify_images()
            providers = graph.scope_providers(graph.find_cache())
            report['observation'] = observe(graph, providers, args.samples, args.interval, sleep=sleep)
            graph.verify_images()
        report['result'] = 'completed'
    except (Refuse, OSError, ValueError, BrokenPipeError) as error:
        report['result'] = 'stopped'
        report['reason'] = str(error)
    finally:
        if memory:
            report['memory_bytes_read'] = memory.total
            report['memory_read_calls'] = memory.calls
            memory.close()
        with args.output.open('x') as stream:
            json.dump(report, stream, indent=2)
            stream.write('\n')
    print(json.dumps(report, indent=2))
    print('Saved:', args.output)
    return 0 if report['result'] == 'completed' else 1


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (Refuse, OSError, ValueError) as error:
        sys.exit(str(error))
