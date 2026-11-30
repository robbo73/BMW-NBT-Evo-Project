import copy
from contextlib import redirect_stdout
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import struct
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('managed_records_under_test', HERE / 'nbt_managed_records.py')
R = importlib.util.module_from_spec(spec)
spec.loader.exec_module(R)
BASES = {'hmi': 0, 'app': 0x78000000}
MANAGER, VECTOR = 0x60000000, 0x60010000


class Memory:
    def __init__(self):
        self.data = {}
        self.calls = self.total = 0
        self.counts = {}
        self.mutate = None
        self.short = False
        self.closed = False
        self.header = ['bAppFramework.A.so @78000000 52K']
        self.bases = {'hmi': 0}
        self.next = 0x62000000

    def put(self, a, b):
        for i, v in enumerate(b): self.data[a + i] = v

    def words(self, a, *v): self.put(a, struct.pack('<' + 'I' * len(v), *v))

    def string(self, text):
        b = text.encode('ascii')
        a = self.next
        self.next += (len(b) + 32 + 3) & ~3
        self.words(a, 1, len(b), len(b))
        self.put(a + 12, b + b'\0')
        return a + 12

    def read(self, a, n):
        self.calls += 1
        self.total += ((a + n + 3) & ~3) - (a & ~3)
        self.counts[a] = self.counts.get(a, 0) + 1
        if a == self.mutate and self.counts[a] == 2:
            self.words(a, 0x12345678)
        b = bytes(self.data[a + i] for i in range(n))
        return b[:-1] if self.short else b

    def close(self): self.closed = True


def fixture(names=('NbtAadXmlOnlyCheck', 'OtherApp'), state=3):
    layout = json.loads((HERE / 'record-layout.json').read_text())
    m = Memory()
    seed = 1
    for key, image in layout['modules'].items():
        for fp in image['fingerprints']:
            b = bytes([seed]) * fp['bytes']
            seed += 1
            fp['sha256'] = hashlib.sha256(b).hexdigest()
            m.put(BASES[key] + fp['offset'], b)
    m.words(layout['manager_pointer'], MANAGER)
    m.words(MANAGER, layout['manager_vtable'], VECTOR if names else 0, len(names))
    pointers = []
    for i, name in enumerate(names):
        a = 0x61000000 + i * 0x1000
        pointers.append(a)
        m.words(a, layout['record_vtable'], state)
        m.words(a + 0x8c, m.string(name))
        if name in layout['selected_names']:
            m.words(a + 0x20, m.string('/ramdisk/mm/dummy'), m.string(name + '.manifest'), m.string('{xmlOnly}'))
            app = a + 0x200
            m.words(a + 0x60, 0, app, a + 0x300, 0)
            m.put(a + 0x84, b'\0\1')
            m.words(app, BASES['app'] + layout['native_app_vtable_offset'])
    if names: m.words(VECTOR, *pointers)
    return layout, m, pointers


class Records(unittest.TestCase):
    def test_existing_xml_record_reports_flags_and_native_app_only(self):
        p, m, _ = fixture()
        before = dict(m.data)
        result = R.inspect_records(m, BASES, p)
        self.assertEqual(m.data, before)
        self.assertEqual(result['record_count'], 2)
        row = result['records'][0]
        self.assertTrue(row['xml_only_flag'])
        self.assertTrue(row['native_base_vtable_matches'])
        self.assertFalse(row['autoStart'])
        self.assertEqual(row['file_value'], '{xmlOnly}')
        self.assertEqual(row['pluginAppInfo_pointer'], '0x0')
        self.assertTrue(result['trial_name_present']['NbtAadXmlOnlyCheck'])
        self.assertFalse(result['lifecycle_completion_verified'])
        self.assertEqual(result['observer_read_calls'], m.calls)
        self.assertEqual(result['observer_aligned_bytes'], m.total)

    def test_empty_manager_reports_absence_without_creating_record(self):
        p, m, _ = fixture(())
        before = dict(m.data)
        result = R.inspect_records(m, BASES, p)
        self.assertEqual(result['records'], [])
        self.assertFalse(any(result['trial_name_present'].values()))
        self.assertEqual(m.data, before)

    def test_missing_trial_name_does_not_mean_historical_absence(self):
        p, m, _ = fixture(('OtherApp',))
        r = R.inspect_records(m, BASES, p)
        self.assertFalse(any(r['trial_name_present'].values()))
        self.assertFalse(r['lifecycle_completion_verified'])

    def test_state_four_is_not_reported_as_completed_lifecycle(self):
        p, m, _ = fixture(state=4)
        r = R.inspect_records(m, BASES, p)
        self.assertEqual(r['records'][0]['state_raw'], 4)
        self.assertFalse(r['lifecycle_completion_verified'])

    def test_unknown_state_is_preserved_without_guessing(self):
        p, m, _ = fixture(state=0xffffffff)
        r = R.inspect_records(m, BASES, p)
        self.assertEqual(r['records'][0]['state_raw'], 0xffffffff)

    def test_maximum_record_count_stays_within_budgets(self):
        p, m, _ = fixture(('NbtAadXmlOnlyCheck', 'NbtAadInitCheck', 'NbtAad', 'SecurityMenu', 'ActiveSeating')
                          + tuple('Other%02d' % i for i in range(27)))
        r = R.inspect_records(m, BASES, p)
        self.assertEqual(r['record_count'], 32)
        self.assertLessEqual(m.calls, 448)
        self.assertLessEqual(m.total, 65536)

    def test_excessive_count_and_duplicate_pointers_refused(self):
        for mode in ('count', 'duplicate'):
            p, m, ptrs = fixture()
            if mode == 'count': m.words(MANAGER + 8, 33)
            else: m.words(VECTOR, ptrs[0], ptrs[0])
            with self.assertRaises(R.Refuse): R.inspect_records(m, BASES, p)

    def test_wrong_manager_record_and_xml_app_vtables_refused(self):
        for kind in ('manager', 'record', 'app'):
            p, m, ptrs = fixture()
            address = MANAGER if kind == 'manager' else ptrs[0] if kind == 'record' else ptrs[0] + 0x200
            m.words(address, 0)
            with self.assertRaises(R.Refuse): R.inspect_records(m, BASES, p)

    def test_duplicate_names_refused(self):
        p, m, _ = fixture(('OtherApp', 'OtherApp'))
        with self.assertRaisesRegex(R.Refuse, 'Duplicate managed-record name'):
            R.inspect_records(m, BASES, p)

    def test_bmw_header_and_terminator_and_name_bounds_checked(self):
        for kind in ('gnu_header', 'terminator', 'length'):
            p, m, ptrs = fixture()
            a = struct.unpack('<I', bytes(m.data[ptrs[0] + 0x8c + i] for i in range(4)))[0]
            if kind == 'gnu_header': m.words(a - 12, 20, 20, 0)
            elif kind == 'terminator': m.put(a + len('NbtAadXmlOnlyCheck'), b'x')
            else: m.words(a - 12, 1, 200, 200)
            with self.assertRaises(R.Refuse): R.inspect_records(m, BASES, p)

    def test_boolean_representation_refused(self):
        p, m, ptrs = fixture()
        m.put(ptrs[0] + 0x6c, b'\2')
        with self.assertRaisesRegex(R.Refuse, 'boolean'): R.inspect_records(m, BASES, p)

    def test_vector_and_record_and_string_mutation_refused(self):
        for kind in ('vector', 'record', 'name'):
            p, m, ptrs = fixture()
            if kind == 'vector': m.mutate = VECTOR
            elif kind == 'record': m.mutate = ptrs[0]
            else: m.mutate = struct.unpack('<I', bytes(m.data[ptrs[0] + 0x8c + i] for i in range(4)))[0]
            with self.assertRaises(R.Refuse): R.inspect_records(m, BASES, p)

    def test_fingerprint_and_short_read_refused(self):
        p, m, _ = fixture()
        m.put(p['modules']['hmi']['fingerprints'][0]['offset'], b'x')
        with self.assertRaisesRegex(R.Refuse, 'fingerprint'): R.inspect_records(m, BASES, p)
        p, m, _ = fixture()
        m.short = True
        with self.assertRaisesRegex(R.Refuse, 'Incomplete'): R.inspect_records(m, BASES, p)

    def test_cropped_full_missing_and_conflicting_app_mappings(self):
        for name in ('libAppFramework.A.so', 'bAppFramework.A.so', 'AppFramework.A.so'):
            self.assertEqual(R.app_mapping([name + '! @78000000'], {'hmi': 0}), BASES)
        for lines in ([], ['bAppFramework.A.so @78000000', 'libAppFramework.A.so @78100000']):
            with self.assertRaises(R.Refuse): R.app_mapping(lines, {'hmi': 0})

    def test_mapping_only_has_no_memory_reads(self):
        m = Memory()
        with tempfile.TemporaryDirectory() as d, redirect_stdout(io.StringIO()):
            path = Path(d) / 'mapping.json'
            rc = R.main(['--pid', '278582', '--output', str(path)], lambda *_: m)
            report = json.loads(path.read_text())
        self.assertEqual(rc, 0)
        self.assertEqual(m.calls, 0)
        self.assertTrue(m.closed)
        self.assertNotIn('observation', report)

    def test_existing_output_and_missing_mapping_are_preserved(self):
        with tempfile.TemporaryDirectory() as d, redirect_stdout(io.StringIO()):
            path = Path(d) / 'keep.json'
            path.write_text('keep')
            with self.assertRaises(R.Refuse):
                R.main(['--pid', '278582', '--output', str(path)], lambda *_: self.fail('must not connect'))
            self.assertEqual(path.read_text(), 'keep')
            m = Memory(); m.header = []
            stopped = Path(d) / 'stopped.json'
            self.assertEqual(R.main(['--pid', '278582', '--inspect-records', '--output', str(stopped)], lambda *_: m), 1)
            self.assertEqual(json.loads(stopped.read_text())['result'], 'stopped')
            self.assertEqual(m.calls, 0)
            self.assertTrue(m.closed)


if __name__ == '__main__':
    unittest.main()
