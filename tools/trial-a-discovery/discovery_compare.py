#!/usr/bin/env python3
"""Compare two managed-app-reader reports under the PROPOSED Trial A "discovered" definition.

Offline and read-only: it reads two JSON reports already written by
tools/managed-app-reader/nbt_managed_records.py --inspect-records (baseline,
then after a knob restart) and writes a verdict. It opens no connection and
does not change the reader.

The definition implemented here is docs/2026-12-08-discovery-scan-and-trial-plan.md,
"Discovery criterion for Trial A". It is still PROPOSED and needs Codex/owner
sign-off; the verdict label says so.

Verdicts:
  DISCOVERED      baseline lacks the name; after has one record with that name whose
                  directory (repeated slashes collapsed, one trailing slash dropped),
                  bare manifest filename (record +0x24 holds the directory-entry name,
                  confirmed in the record constructor 0x243ba74),
                  file marker and autoStart all match.
  FIELD_MISMATCH  a new record with the name exists but a gated field differs.
  NOT_DISCOVERED  both snapshots are valid and the name is absent after.
  INCONCLUSIVE    a report is unusable (stopped, wrong mode, profile mismatch,
                  name already in baseline, inconsistent fields). Interpret nothing.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys

NAME = 'NbtAadXmlOnlyCheck'
EXPECTED = {
    'plugin_directory': '/var/opt/hmi/data/rw/Plugins/' + NAME,  # compared after normalise_directory()
    'manifest_name': NAME + '.manifest',
    'file_value': '{xmlOnly}',
    'autoStart': False,
}
PROFILE = Path(__file__).resolve().parents[1] / 'managed-app-reader' / 'record-layout.json'
DEFINITION = 'docs/2026-12-08-discovery-scan-and-trial-plan.md#discovery-criterion-for-trial-a-2026-12-08'


class Unusable(Exception):
    pass


def normalise_directory(path):
    """Collapse runs of '/', then drop one trailing '/'.

    Static trace (HmiMain3D 027cf939): the per-root scan builds the folder path as
    registered root + "/" + directory-entry name (0x2439be8/0x2439c04, literal "/"),
    so a trailing slash cannot arise from the scan itself; stripping it is defensive.
    """
    collapsed = re.sub('/{2,}', '/', path)
    return collapsed[:-1] if len(collapsed) > 1 and collapsed.endswith('/') else collapsed


def _pointer_set(value):
    return isinstance(value, str) and value.startswith('0x') and int(value, 16) != 0


def usable(report, label, profile_sha):
    if not isinstance(report, dict):
        raise Unusable('%s report is not a JSON object' % label)
    if report.get('result') != 'completed':
        raise Unusable('%s report did not complete (%s)' % (label, report.get('reason', report.get('result'))))
    if report.get('mode') != 'records' or 'observation' not in report:
        raise Unusable('%s report is mappings-only; --inspect-records is required' % label)
    if report.get('profile_sha256') != profile_sha:
        raise Unusable('%s report used a different reader profile' % label)
    obs = report['observation']
    records = obs.get('records')
    if not isinstance(records, list) or obs.get('record_count') != len(records):
        raise Unusable('%s record_count does not match its record list' % label)
    names = [r.get('name') for r in records]
    if len(set(names)) != len(names):
        raise Unusable('%s has duplicate names' % label)
    present = obs.get('trial_name_present', {}).get(NAME)
    if present is not (NAME in names):
        raise Unusable('%s trial_name_present disagrees with its record list' % label)
    return obs, names


def compare(before, after, profile_sha, lifecycle_before=None, lifecycle_after=None):
    result = {
        'definition': DEFINITION,
        'definition_status': 'PROPOSED - needs Codex/owner sign-off before this verdict is relied on',
        'claim_under_test': 'HmiMain3D boot scan found, parsed and retained a managed record for '
                            + NAME + '; not that any app ran',
        'live_CDS_or_RPM_verified': False,
        'lifecycle_completion_verified': False,
    }
    try:
        b_obs, b_names = usable(before, 'baseline', profile_sha)
        a_obs, a_names = usable(after, 'after', profile_sha)
        if NAME in b_names:
            raise Unusable('baseline already holds %s; the before/after comparison is invalid' % NAME)
    except Unusable as error:
        result.update(verdict='INCONCLUSIVE', reason=str(error))
        return result

    result['corroboration'] = {
        'record_count_before': b_obs['record_count'],
        'record_count_after': a_obs['record_count'],
        'record_count_delta': a_obs['record_count'] - b_obs['record_count'],
        'new_names': sorted(set(a_names) - set(b_names)),
        'removed_names': sorted(set(b_names) - set(a_names)),
        'pid_before': before.get('pid'), 'pid_after': after.get('pid'),
        'pid_note': 'QNX PIDs can recur across boots; a PID is not restart evidence on its own',
        'lifecycle_before': lifecycle_before, 'lifecycle_after': lifecycle_after,
        'lifecycle_advanced_by_one': (None if lifecycle_before is None or lifecycle_after is None
                                      else lifecycle_after == lifecycle_before + 1),
        'menu_entry': 'screen observation only; not part of the gate',
    }
    if NAME not in a_names:
        result.update(verdict='NOT_DISCOVERED',
                      reason='No retained record named %s in the after snapshot (this snapshot only)' % NAME)
        return result

    record = a_obs['records'][a_names.index(NAME)]
    gated, failures = {}, []
    for key, want in EXPECTED.items():
        if key not in record:
            failures.append('%s missing from the record (name not in the reader selected_names?)' % key)
            continue
        raw = record[key]
        got = normalise_directory(raw) if key == 'plugin_directory' and isinstance(raw, str) else raw
        gated[key] = {'raw': raw, 'compared': got, 'expected': want, 'match': got == want}
        if got != want:
            failures.append('%s: %r != %r' % (key, got, want))
    result['gated_fields'] = gated
    # Recorded for lifecycle context only; deliberately excluded from the gate.
    state = record.get('state_raw')
    result['excluded_context'] = {
        'xml_only_flag': record.get('xml_only_flag'),
        'app_pointer': record.get('app_pointer'),
        'app_pointer_set': _pointer_set(record.get('app_pointer')),
        'connector_pointer': record.get('connector_pointer'),
        'connector_pointer_set': _pointer_set(record.get('connector_pointer')),
        'pluginAppInfo_pointer': record.get('pluginAppInfo_pointer'),
        'state_raw': state,
        'state_at_least_5': isinstance(state, int) and state >= 5,
        'native_base_vtable_matches': record.get('native_base_vtable_matches'),
        'cds_most_rpm_activity': 'not observed by this tool',
        'note': 'autoStart=no means no app instance is expected; state 4 is set before start()',
    }
    if failures:
        result.update(verdict='FIELD_MISMATCH', reason='; '.join(failures))
    else:
        result.update(verdict='DISCOVERED',
                      reason='New name-matched retained record with the expected directory, manifest, '
                             'marker and autoStart (by HmiMain3D only; says nothing about ShiftDeck)')
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--before', type=Path, required=True, help='Baseline managed-record report')
    parser.add_argument('--after', type=Path, required=True, help='Report after the knob restart')
    parser.add_argument('--lifecycle-before', type=int, help='Owner-read Current Lifecycle (corroboration only)')
    parser.add_argument('--lifecycle-after', type=int)
    parser.add_argument('--output', type=Path, required=True, help='New verdict file; never overwritten')
    args = parser.parse_args(argv)
    if args.output.exists() or args.output.is_symlink():
        print('REFUSED: output exists; nothing overwritten', file=sys.stderr)
        return 2
    profile_sha = hashlib.sha256(PROFILE.read_bytes()).hexdigest()
    try:
        before = json.loads(args.before.read_text())
        after = json.loads(args.after.read_text())
    except (OSError, ValueError) as error:
        before = after = None
        result = {'verdict': 'INCONCLUSIVE', 'reason': 'cannot read reports: %s' % error,
                  'definition_status': 'PROPOSED - needs Codex/owner sign-off'}
    else:
        result = compare(before, after, profile_sha, args.lifecycle_before, args.lifecycle_after)
    result['inputs'] = {'before': str(args.before), 'after': str(args.after), 'profile_sha256': profile_sha}
    with args.output.open('x') as stream:
        json.dump(result, stream, indent=2)
        stream.write('\n')
    print(json.dumps(result, indent=2))
    return 0 if result['verdict'] == 'DISCOVERED' else 1


if __name__ == '__main__':
    sys.exit(main())
