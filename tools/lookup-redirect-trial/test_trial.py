"""Linux control-flow stand-ins; not a QNX redirect or IPC emulator."""
import fcntl
import os
from pathlib import Path
import shutil
import signal
import subprocess
import tempfile
import time
import unittest

ROOT = Path(__file__).resolve().parent
PROTOTYPE = ROOT.parent / 'lookup-reply-prototype'


class Trial(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory(prefix='nbt-lookup-control-')
        cls.root = Path(cls.temp.name) / 'fixture'
        cls.binary = Path(cls.temp.name) / 'trial'
        subprocess.run(['cc', '-std=gnu99', '-O2', '-Wall', '-Wextra', '-Werror',
                        '-DNBT_LOOKUP_HOST_TEST',
                        '-DNBT_TEST_ROOT="%s"' % cls.root, '-I', str(PROTOTYPE),
                        str(ROOT / 'lookup_trial.c'),
                        str(ROOT / 'test_support/wait_faults.c'),
                        '-Wl,--wrap=waitpid', '-Wl,--wrap=kill',
                        '-Wl,--wrap=write', '-Wl,--wrap=clock_gettime',
                        '-o', str(cls.binary)], check=True)

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def setUp(self):
        if self.root.is_symlink():
            self.root.unlink()
        elif self.root.exists():
            shutil.rmtree(self.root)
        self.root.mkdir()

    def run_trial(self, mode='--normal-expiry', case=None, fault=None, clock_fault=None):
        env = dict(os.environ)
        env.pop('NBT_TEST_CASE', None)
        env.pop('NBT_TEST_WAIT', None)
        env.pop('NBT_TEST_CLOCK', None)
        if case:
            env['NBT_TEST_CASE'] = case
        if fault:
            env['NBT_TEST_WAIT'] = fault
        if clock_fault:
            env['NBT_TEST_CLOCK'] = clock_fault
        r = subprocess.run([str(self.binary), mode], env=env, text=True,
                           stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                           timeout=6)
        self.assertNotIn('HOST_UNOWNED_SIGNAL', r.stderr)
        return r

    def assert_stop(self, result, phase=None):
        self.assertNotEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertNotIn('PASS:', result.stdout)
        self.assertNotIn('RESULT candidate=complete', result.stdout)
        if phase:
            self.assertIn('STOP phase=' + phase, result.stdout)

    def test_help_creates_nothing(self):
        for args in ([], ['--help']):
            r = subprocess.run([str(self.binary)] + args, capture_output=True,
                               text=True, timeout=2)
            self.assertEqual(r.returncode, 0)
            self.assertEqual(list(self.root.iterdir()), [])

    def test_bad_arguments_create_nothing(self):
        for args in (['--serve'], ['--normal-expiry', '/tmp/anything']):
            r = subprocess.run([str(self.binary)] + args, capture_output=True,
                               text=True, timeout=2)
            self.assertEqual(r.returncode, 2)
            self.assertEqual(list(self.root.iterdir()), [])

    def test_normal_standin_checks_both_handles_and_cleans(self):
        r = self.run_trial()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        for token in ('HELD raw_offset=100 stdio=unbuffered', 'NEW_OPEN refused',
                      'RAW_AFTER bytes=586', 'STDIO_AFTER bytes=586',
                      'CLEANED backing=',
                      'RESULT candidate=complete revision=lookup-dummy-2 kind=host-standin'):
            self.assertIn(token, r.stdout)
        self.assertEqual(list(self.root.iterdir()), [])

    def test_late_clock_failure_keeps_result_provisional_and_exit_nonzero(self):
        r = self.run_trial(clock_fault='after-result')
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn('RESULT candidate=complete', r.stdout)
        self.assertIn('STOP ', r.stdout)
        self.assertNotIn('PASS:', r.stdout)

    def test_forced_death_does_not_accept_a_surviving_ordinary_symlink(self):
        r = self.run_trial('--forced-death')
        self.assert_stop(r, 'new-open-refusal')
        self.assertIn('REAPED', r.stdout)
        self.assertNotIn('RAW_AFTER', r.stdout)
        self.assertTrue(list(self.root.glob('*/dummy-body.bin')))

    def test_wrong_body_aborts_before_holding_or_forcing_child(self):
        r = self.run_trial('--forced-death', case='bad-body')
        self.assert_stop(r, 'direct-control')
        self.assertNotIn('HELD', r.stdout)
        self.assertNotIn('number=9', r.stderr)

    def test_surviving_name_refuses_post_expiry_probes(self):
        r = self.run_trial(case='keep-name')
        self.assert_stop(r, 'new-open-refusal')
        self.assertNotIn('RAW_AFTER', r.stdout)

    def test_wrong_child_exit_prevents_probe_phase(self):
        r = self.run_trial(case='error-exit')
        self.assert_stop(r, 'provider-exit')
        self.assertNotIn('NEW_OPEN', r.stdout)

    def test_no_ready_child_is_independently_bounded(self):
        started = time.monotonic()
        r = self.run_trial(case='no-ready')
        self.assert_stop(r, 'setup')
        self.assertLess(time.monotonic() - started, 2.5)

    def test_linked_root_is_refused_without_writing_through_it(self):
        self.root.rmdir()
        other = Path(self.temp.name) / 'other'
        other.mkdir(exist_ok=True)
        self.root.symlink_to(other, target_is_directory=True)
        r = self.run_trial()
        self.assert_stop(r, 'setup')
        self.assertEqual(list(other.iterdir()), [])

    def test_closed_output_aborts_before_fork(self):
        read_fd, write_fd = os.pipe()
        os.close(read_fd)
        try:
            r = subprocess.run([str(self.binary), '--normal-expiry'],
                               stdout=write_fd, stderr=subprocess.PIPE, timeout=2)
        finally:
            os.close(write_fd)
        self.assertEqual(r.returncode, 1)
        self.assertEqual(list(self.root.iterdir()), [])

    def test_whole_trial_alarm_bounds_blocked_begin_output(self):
        read_fd, write_fd = os.pipe()
        flags = fcntl.fcntl(write_fd, fcntl.F_GETFL)
        fcntl.fcntl(write_fd, fcntl.F_SETFL, flags | os.O_NONBLOCK)
        try:
            while True:
                os.write(write_fd, b'x' * 4096)
        except BlockingIOError:
            pass
        fcntl.fcntl(write_fd, fcntl.F_SETFL, flags)
        try:
            r = subprocess.run([str(self.binary), '--normal-expiry'],
                               stdout=write_fd, stderr=subprocess.PIPE, timeout=5)
        finally:
            os.close(write_fd)
            os.close(read_fd)
        self.assertEqual(r.returncode, -signal.SIGALRM)
        self.assertEqual(list(self.root.iterdir()), [])

    def test_echild_does_not_signal_collected_child(self):
        r = self.run_trial(fault='ECHILD')
        self.assert_stop(r, 'provider-exit')
        self.assertNotIn('HOST_OWNED_SIGNAL', r.stderr)

    def test_other_wait_error_preserves_ownership_for_abort(self):
        r = self.run_trial(fault='EIO')
        self.assert_stop(r, 'provider-exit')
        self.assertIn('HOST_OWNED_SIGNAL number=15', r.stderr)

    def test_parent_death_leaves_backing_while_standin_expires(self):
        p = subprocess.Popen([str(self.binary), '--normal-expiry'],
                             stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                             text=True)
        try:
            for line in p.stdout:
                if line.startswith('HELD '):
                    p.terminate()
                    break
            out, err = p.communicate(timeout=3)
            self.assertEqual(p.returncode, -signal.SIGTERM, out + err)
            deadline = time.monotonic() + 2
            while list(self.root.glob('nbt_lookup_redirect.*')) and time.monotonic() < deadline:
                time.sleep(0.02)
            self.assertEqual(list(self.root.glob('nbt_lookup_redirect.*')), [])
            files = list(self.root.glob('*/dummy-body.bin'))
            self.assertEqual(len(files), 1)
            self.assertEqual(files[0].read_bytes(), bytes((i*37+11) % 256 for i in range(586)))
        finally:
            if p.poll() is None:
                p.kill()
                p.communicate(timeout=2)


if __name__ == '__main__':
    unittest.main()
