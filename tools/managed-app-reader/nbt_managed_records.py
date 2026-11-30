#!/usr/bin/env python3
"""Observe existing native managed-app records; no scan, creation or target write."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import struct
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'native-cache-reader'))
from nbt_native_cache import SSHMemory, Refuse, require, pointer, u32
from rpm_property_locator import Snapshot


def app_mapping(header, bases):
    require(bases['hmi'] == 0, 'Expected fixed-address HMI')
    result = {'hmi': 0}
    for line in header:
        # pidin's narrow name column has previously cropped lib to b or nothing.
        m = re.search(r'(?<![A-Za-z0-9_])(?:lib|b)?AppFramework\.A\.so[!*\s]*@([0-9a-fA-F]+)\b', line)
        if m:
            value = pointer(int(m[1], 16))
            require('app' not in result or result['app'] == value, 'Conflicting AppFramework mappings')
            result['app'] = value
    require('app' in result, 'AppFramework mapping not found; no library is loaded by this tool')
    return result


class Bounded:
    def __init__(self, memory):
        self.memory = memory
        self.calls = 0
        self.total = 0

    def read(self, address, size):
        require(type(address) is int and type(size) is int and 0 < size <= 4096
                and 0x10000 <= address and address + size < 0xff000000,
                'Managed-record read outside bounded user memory')
        self.calls += 1
        self.total += ((address + size + 3) & ~3) - (address & ~3)
        require(self.calls <= 448 and self.total <= 65536, 'Managed-record read budget exceeded')
        data = self.memory.read(address, size)
        require(len(data) == size, 'Incomplete managed-record read')
        return data


def bmw_string(snapshot, address, maximum, allow_empty=False):
    pointer(address)
    require(address >= 0x1000c, 'Invalid BasicString header address')
    header = snapshot.read(address - 12, 12)
    capacity, length = u32(header, 4), u32(header, 8)
    require((0 if allow_empty else 1) <= length <= maximum
            and length <= capacity <= 1048576, 'Managed BasicString length/capacity outside bounds')
    data = snapshot.read(address, length + 1)
    require(data[-1:] == b'\0' and all(32 <= c < 127 for c in data[:-1]),
            'Managed BasicString not terminated printable ASCII')
    return data[:-1].decode('ascii')


def inspect_records(memory, bases, layout):
    require(layout['format'] == 'nbt-managed-records/1', 'Unexpected record profile')
    require(layout['max_records'] == 32, 'Unexpected record-count bound')
    require(set(layout['modules']) == {'hmi', 'app'}
            and len(layout['modules']['hmi']['fingerprints']) == 5
            and len(layout['modules']['app']['fingerprints']) == 1,
            'Unexpected managed-record fingerprint profile')
    require(layout['layout'] == {'manager_array': 4, 'manager_count': 8, 'record_state': 4,
            'record_directory': 32, 'record_manifest': 36, 'record_library': 40,
            'record_app_info': 96, 'record_app': 100, 'record_connector': 104,
            'record_autostart': 108, 'record_coded_filter': 132, 'record_xml_only': 133,
            'record_name': 140}, 'Record-layout metadata does not match this reader')
    graph = Bounded(memory)

    def fingerprints():
        for key, module in layout['modules'].items():
            require(key in bases, 'Missing record-profile module')
            for fp in module['fingerprints']:
                require(4 <= fp['bytes'] <= 256 and 0 <= fp['offset'] < 0x4000000,
                        'Unexpected record-profile fingerprint range')
                data = graph.read(bases[key] + fp['offset'], fp['bytes'])
                require(hashlib.sha256(data).hexdigest() == fp['sha256'],
                        'Managed-record fingerprint mismatch for ' + key)
    fingerprints()
    snap = Snapshot(graph)
    manager = pointer(u32(snap.read(layout['manager_pointer'], 4)))
    require(u32(snap.read(manager, 4)) == layout['manager_vtable'], 'Wrong app-manager vtable')
    vector, count = struct.unpack('<II', snap.read(manager + 4, 8))
    require(count <= layout['max_records'], 'Managed record count exceeds reviewed bound')
    if count:
        pointer(vector)
        pointers = struct.unpack('<' + 'I' * count, snap.read(vector, count * 4))
        require(len(set(pointers)) == count, 'Duplicate managed-record pointer')
    else:
        pointers = []
    records, names = [], set()
    for address in pointers:
        pointer(address)
        vtable, state = struct.unpack('<II', snap.read(address, 8))
        require(vtable == layout['record_vtable'], 'Wrong managed-record vtable')
        name_pointer = u32(snap.read(address + 0x8c, 4))
        name = bmw_string(snap, name_pointer, 96)
        require(name not in names, 'Duplicate managed-record name')
        names.add(name)
        record = {'address': hex(address), 'name': name, 'state_raw': state}
        if name in layout['selected_names']:
            fields = snap.read(address + 0x60, 16)
            info, app, connector = struct.unpack_from('<III', fields)
            auto = fields[12]
            flags = snap.read(address + 0x84, 2)
            require(auto in (0, 1) and flags[0] in (0, 1) and flags[1] in (0, 1),
                    'Unexpected managed boolean representation')
            for value in (info, app, connector):
                if value:
                    pointer(value)
            paths = struct.unpack('<III', snap.read(address + 0x20, 12))
            record.update({'plugin_directory': bmw_string(snap, paths[0], 512, True),
                           'manifest_name': bmw_string(snap, paths[1], 128, True),
                           'file_value': bmw_string(snap, paths[2], 512, True),
                           'pluginAppInfo_pointer': hex(info), 'app_pointer': hex(app),
                           'connector_pointer': hex(connector), 'autoStart': bool(auto),
                           'coded_directory_flag': bool(flags[0]), 'xml_only_flag': bool(flags[1]),
                           'native_base_vtable_matches': None})
            if app:
                app_vtable = u32(snap.read(app, 4))
                expected = bases['app'] + layout['native_app_vtable_offset']
                record['app_vtable'] = hex(app_vtable)
                record['native_base_vtable_matches'] = app_vtable == expected
                require(not flags[1] or app_vtable == expected,
                        'XML-only app vtable differs from the captured native base')
        records.append(record)
    snap.verify()
    fingerprints()
    return {'manager_address': hex(manager), 'record_count': count, 'records': records,
            'trial_name_present': {n: n in names for n in layout['trial_names']},
            'snapshot_consistency': 'best_effort_rechecked_not_atomic',
            'observer_read_calls': graph.calls, 'observer_aligned_bytes': graph.total,
            'interpretation': 'Existing retained records and raw state markers only; no scan or app method was invoked.',
            'lifecycle_completion_verified': False, 'live_CDS_or_RPM_verified': False}


def main(argv=None, memory_factory=SSHMemory):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--pid', required=True, type=int)
    parser.add_argument('--target', default='root@192.168.16.101')
    parser.add_argument('--inspect-records', action='store_true', help='Default is mappings-only, zero memory reads')
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args(argv)
    require(not args.output.exists() and not args.output.is_symlink(), 'Preserve existing output')
    raw = Path(__file__).with_name('record-layout.json').read_bytes()
    layout = json.loads(raw)
    report = {'pid': args.pid, 'mode': 'records' if args.inspect_records else 'mappings-only',
              'profile_sha256': hashlib.sha256(raw).hexdigest(),
              'purpose': 'Read existing native managed-app metadata; no exposure, scan, creation, loading or restart',
              'live_CDS_or_RPM_verified': False}
    memory = None
    try:
        memory = memory_factory(args.target, args.pid)
        bases = app_mapping(memory.header, memory.bases)
        report['mappings'] = {k: hex(v) for k, v in bases.items()}
        if args.inspect_records:
            report['observation'] = inspect_records(memory, bases, layout)
        report['result'] = 'completed'
    except (Refuse, OSError, ValueError, KeyError, TypeError, struct.error) as error:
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
