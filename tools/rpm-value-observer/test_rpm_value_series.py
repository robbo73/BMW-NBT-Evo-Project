"""Offline fixture tests for the read-only engine.RPMSpeed value series.

Reuses the unchanged native-cache-reader fixtures (sparse memory image, provider,
property map, proxy). No SSH, car or BMW binary.
"""
from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import struct
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[0] / 'native-cache-reader'))
import nbt_native_cache as n  # noqa: E402
import test_rpm_property_locator as F  # noqa: E402  (fixture builders only)
import rpm_value_series as V  # noqa: E402

LAYOUT = F.LAYOUT


class Clock:
    def __init__(self):
        self.now = 1000.0
        self.slept = []

    def sleep(self, seconds):
        self.slept.append(seconds)
        self.now += seconds

    def __call__(self):
        return self.now


def setup(bound=True, handlers=1, raws=(2672,), valid=True, registered=True, names=F.NAMES):
    img, provider, prop = F.build(names, bound=bound, handlers=handlers)
    img.putw(F.PROXY + LAYOUT['registration_offset'], 1 if registered else 0)
    img.put(F.PROXY + LAYOUT['valid_offset'], b'\1' if valid else b'\0')
    tls = img.alloc(12)
    img.putw(tls, LAYOUT['tls_vtable'], 0, provider)
    img.put(F.PROXY + LAYOUT['raw_offset'], struct.pack('<H', raws[0]))
    sequence = list(raws[1:])   # the 'car' changes the value between our reads
    original = img.read
    seen = {'n': 0}

    def read(address, size):
        if address == F.PROXY and size == V.BLOCK:
            if seen['n'] and sequence:
                img.put(F.PROXY + LAYOUT['raw_offset'], struct.pack('<H', sequence.pop(0)))
            seen['n'] += 1
        return original(address, size)
    img.read = read
    return img, provider, tls


def second_provider(img):
    """An extra provider in the same image with an empty property map."""
    provider = img.alloc(0x100)
    img.putw(provider, F.REMOTING + LAYOUT['provider_vtable'])
    img.putw(provider + LAYOUT['environment_offset'], F.ENVIRONMENT)
    header = provider + 0x24
    img.putw(header, 0, 0, header, header, 0)
    tls = img.alloc(12)
    img.putw(tls, LAYOUT['tls_vtable'], 0, provider)
    return provider, tls


class Series(unittest.TestCase):
    def test_changing_valid_values_are_reported_as_changed_not_as_delivery(self):
        raws = [2672, 2640, 2668, 2624, 2668]           # 668, 660, 667, 656, 667 rpm
        img, provider, tls = setup(raws=raws)
        clock = Clock()
        before = bytes(img.mem)
        r = V.observe(F.graph_for(img), [(0x3a96a68, tls, provider)], 5, 0.5, sleep=clock.sleep, clock=clock)
        self.assertEqual(bytes(img.mem)[:F.PROXY - F.BASE], before[:F.PROXY - F.BASE])
        row = r['providers'][0]
        self.assertEqual(row['scope_address'], '0x3a96a68')
        self.assertEqual(row['property_before']['current_state'], 'bound_with_handlers')
        s = row['series']['summary']
        self.assertEqual([x['cached_rpm'] for x in row['series']['samples']], [668, 660, 667, 656, 667])
        self.assertEqual(s['value_change'], 'valid_values_changed')
        self.assertEqual((s['min_rpm'], s['max_rpm'], s['largest_step_rpm']), (656, 668, 11))
        self.assertEqual(clock.slept, [0.5] * 4)
        self.assertEqual(s['span_seconds'], 2.0)
        self.assertFalse(r['live_cds_callback_verified'])
        self.assertFalse(r['delivery_to_our_app_verified'])
        self.assertIn('does not show delivery', s['interpretation'])

    def test_invalid_or_unregistered_or_special_raw_is_never_rpm(self):
        for kwargs in ({'valid': False}, {'registered': False}, {'raws': (65535,)}, {'raws': (40000,)}):
            with self.subTest(**{k: str(v) for k, v in kwargs.items()}):
                img, provider, tls = setup(**kwargs)
                r = V.observe(F.graph_for(img), [(1, tls, provider)], 3, 0.25, sleep=lambda _: None)
                s = r['providers'][0]['series']['summary']
                self.assertEqual(s['valid_count'], 0)
                self.assertEqual(s['value_change'], 'no_valid_value')

    def test_constant_valid_value_is_not_called_live(self):
        img, provider, tls = setup(raws=(2672,))
        r = V.observe(F.graph_for(img), [(1, tls, provider)], 4, 0.25, sleep=lambda _: None)
        s = r['providers'][0]['series']['summary']
        self.assertEqual(s['value_change'], 'valid_but_constant')
        self.assertIn('Freshness is unverified', s['interpretation'])

    def test_only_bound_provider_is_sampled_when_one_exists(self):
        img, provider, tls = setup()
        other, other_tls = second_provider(img)
        alias_tls = img.alloc(12)
        img.putw(alias_tls + 8, provider)
        r = V.observe(F.graph_for(img), [(1, other_tls, other), (2, tls, provider),
                                        (3, alias_tls, provider)], 3, 0.25, sleep=lambda _: None)
        rows = r['providers']
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[1]['scope_addresses'], ['0x2', '0x3'])
        self.assertEqual(rows[1]['scope_address'], '0x2')
        self.assertFalse(rows[0]['property_before']['property_found'])
        self.assertIn('not sampled', rows[0]['series'])
        self.assertEqual(rows[1]['series']['summary']['sample_count'], 3)
        self.assertIn('bound', r['selection'])

    def test_shared_provider_alias_change_stops_observation(self):
        img, provider, tls = setup()
        alias_tls = img.alloc(12)
        img.putw(alias_tls + 8, provider)

        def change_alias(_):
            img.putw(alias_tls + 8, 0)

        with self.assertRaisesRegex(V.Refuse, 'scope cache changed'):
            V.observe(F.graph_for(img), [(1, tls, provider), (2, alias_tls, provider)],
                      2, 0.25, sleep=change_alias)

    def test_no_bound_property_samples_all_for_context(self):
        img, provider, tls = setup(bound=False, handlers=0)
        r = V.observe(F.graph_for(img), [(1, tls, provider)], 2, 0.25, sleep=lambda _: None)
        self.assertIn('all providers sampled for context', r['selection'])
        self.assertEqual(r['providers'][0]['property_before']['current_state'], 'no_current_bind_observed')

    def test_budget_truncates_before_transport_bound_and_keeps_reserve(self):
        img, provider, tls = setup()
        cap = V.CALL_CAP
        V.CALL_CAP = 150          # one provider x 120 samples fits 480; force the cap path
        try:
            r = V.observe(F.graph_for(img), [(1, tls, provider)], V.MAX_SAMPLES, 0.25, sleep=lambda _: None)
        finally:
            V.CALL_CAP = cap
        row = r['providers'][0]
        self.assertLess(row['series']['summary']['sample_count'], V.MAX_SAMPLES)
        self.assertTrue(row['series']['truncated_by_read_budget'])
        self.assertLessEqual(img.calls, 150)
        self.assertNotEqual(row['property_after'].get('current_state'), 'inspection_stopped')

    def test_more_than_four_providers_refused(self):
        img, provider, tls = setup()
        extra = [second_provider(img) for _ in range(4)]
        providers = [(i, t, p) for i, (p, t) in enumerate(extra)] + [(9, tls, provider)]
        with self.assertRaisesRegex(n.Refuse, 'four'):
            V.observe(F.graph_for(img), providers, 2, 0.25, sleep=lambda _: None)

    def test_bounds_on_count_and_interval(self):
        img, provider, tls = setup()
        g = F.graph_for(img)
        for count, interval in ((0, 0.5), (V.MAX_SAMPLES + 1, 0.5), (3, 0.1), (3, 10.0)):
            with self.assertRaises(n.Refuse):
                V.series(g, tls, provider, count, interval, 0, sleep=lambda _: None)

    def test_chain_or_vtable_change_during_series_stops(self):
        for target in ('vtable', 'tls'):
            with self.subTest(target):
                img, provider, tls = setup()
                original = img.read
                count = {'n': 0}

                def read(address, size):
                    data = original(address, size)
                    if address == F.PROXY and size == V.BLOCK:
                        count['n'] += 1
                        if count['n'] == 2:
                            if target == 'vtable':
                                img.putw(F.PROXY, 0)
                            else:
                                img.putw(tls + 8, 0x0BADBAD0)
                    return data
                img.read = read
                with self.assertRaises(n.Refuse):
                    V.series(F.graph_for(img), tls, provider, 12, 0.25, 0, sleep=lambda _: None)

    def test_property_change_after_series_is_recorded_not_fatal(self):
        img, provider, tls = setup()
        g = F.graph_for(img)
        original = V.inspect_rpm_property
        calls = {'n': 0}

        def flaky(*a, **k):
            calls['n'] += 1
            if calls['n'] == 2:
                raise n.Refuse('Observed memory changed during final recheck')
            return original(*a, **k)
        V.inspect_rpm_property = flaky
        try:
            r = V.observe(g, [(1, tls, provider)], 3, 0.25, sleep=lambda _: None)
        finally:
            V.inspect_rpm_property = original
        row = r['providers'][0]
        self.assertEqual(row['series']['summary']['sample_count'], 3)
        self.assertEqual(row['property_after']['current_state'], 'inspection_stopped')

    def test_reads_only(self):
        img, provider, tls = setup(raws=(2672,))
        before = bytes(img.mem)
        V.observe(F.graph_for(img), [(1, tls, provider)], 5, 0.25, sleep=lambda _: None)
        self.assertEqual(bytes(img.mem), before)


class Cli(unittest.TestCase):
    class Fake:
        def __init__(self):
            self.calls = self.total = 0
            self.bases = {'plugin': 0x70000000, 'remoting': 0x71000000, 'cpp': 0x72000000, 'hmi': 0}
            self.closed = False

        def read(self, address, size):
            self.calls += 1
            self.total += size
            return b'\0' * size   # fingerprints will not match

        def close(self):
            self.closed = True

    def run_main(self, args, fake):
        with redirect_stdout(io.StringIO()):
            return V.main(args, memory_factory=lambda *_: fake, sleep=lambda _: None)

    def test_mappings_only_has_zero_reads(self):
        fake = self.Fake()
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / 'm.json'
            self.assertEqual(self.run_main(['--pid', '1', '--output', str(out)], fake), 0)
            report = json.loads(out.read_text())
        self.assertEqual(fake.calls, 0)
        self.assertNotIn('observation', report)
        self.assertTrue(fake.closed)

    def test_wrong_build_stops_with_saved_report(self):
        fake = self.Fake()
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / 'v.json'
            self.assertEqual(self.run_main(['--pid', '1', '--read-values', '--output', str(out)], fake), 1)
            report = json.loads(out.read_text())
        self.assertEqual(report['result'], 'stopped')
        self.assertIn('fingerprint', report['reason'])

    def test_existing_output_and_out_of_bound_arguments_refused_before_connecting(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / 'keep.json'
            out.write_text('keep')
            with self.assertRaises(n.Refuse):
                V.main(['--pid', '1', '--output', str(out)], memory_factory=lambda *_: self.fail('connected'))
            self.assertEqual(out.read_text(), 'keep')
            for extra in (['--samples', '500'], ['--interval', '0.01']):
                with self.assertRaises(n.Refuse):
                    V.main(['--pid', '1', '--output', str(Path(d) / 'x.json')] + extra,
                           memory_factory=lambda *_: self.fail('connected'))


if __name__ == '__main__':
    unittest.main()
