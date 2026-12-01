"""Synthetic captures and mocked SSH only; no network, QNX or ARM execution."""
import contextlib
import importlib.util
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import capture_lookup_trial as C

HERE = Path(__file__).resolve().parent
GATE_PATH = HERE/'assess_trial.py'
if not GATE_PATH.exists():
    GATE_PATH = HERE.parent/'lookup-redirect-trial/assess_trial.py'
spec = importlib.util.spec_from_file_location('client_test_gate', GATE_PATH)
GATE = importlib.util.module_from_spec(spec)
spec.loader.exec_module(GATE)
SYNTHETIC = b'''BEGIN kind=native mode=normal-expiry pid=123
READY provider=456 endpoint=/dev/nbt_lookup_redirect.456 backing=/ramdisk/mm/.nbt-lookup-redirect.456/dummy-body.bin
HELD raw_offset=100 stdio=unbuffered identity=backing
HELPER exit=0 accepted=2 refused=0 last_policy=0 subtype=2 flags=1 msglen=41 backing=preserved
REAPED provider=456 expected=exit0
NEW_OPEN refused errno=2
RAW_AFTER bytes=586 seek=0 close=0
STDIO_AFTER bytes=586 tell=586 close=0 unbuffered=yes
CLEANED backing=exact-owned-file directory=exact-owned-directory
RESULT candidate=complete revision=lookup-dummy-2 kind=native mode=normal-expiry elapsed_ms=10025
'''


def captured(status=0, body=SYNTHETIC):
    return body+b'NBT_LOOKUP_PROGRAM_EXIT status='+str(status).encode()+b'\n'


def reply(raw=b'', status=0, stderr=b''):
    return subprocess.CompletedProcess([], status, raw, stderr)


class Protocol(unittest.TestCase):
    def assess(self, raw=None, status=0, stderr=b''):
        return C.evaluate(captured() if raw is None else raw, status, stderr, GATE)

    def test_complete_synthetic_profile_accepts_both_actual_zero_statuses(self):
        body, result = self.assess()
        self.assertEqual(body, SYNTHETIC)
        self.assertEqual(result['decision'], 'ACCEPT')
        self.assertTrue(result['transport_status_agrees'])
        self.assertFalse(result['native_RPM_or_HMI_verified'])

    def test_nonzero_status_or_disagreement_rejects(self):
        for program, transport in ((0, 255), (1, 0), (1, 1), (137, 137), (142, 142), (0, -9)):
            with self.subTest(program=program, transport=transport):
                self.assertEqual(self.assess(captured(program), transport)[1]['decision'], 'REJECT')

    def test_hidden_bytes_are_preserved_and_rejected(self):
        for hidden in (b'\x00', b'\xff', b'\r'):
            body = SYNTHETIC.replace(b'HELD', hidden+b'HELD')
            returned, result = self.assess(captured(body=body))
            self.assertEqual(returned, body)
            self.assertEqual(result['decision'], 'REJECT')

    def test_stderr_rejects_complete_success(self):
        self.assertEqual(self.assess(stderr=b'warning\n')[1]['decision'], 'REJECT')

    def test_trailer_malformed_missing_repeated_or_trailing_data_refuses(self):
        for raw in (SYNTHETIC, captured()[:-1], captured()+captured(body=b''),
                    captured(256), captured().replace(b'status=0', b'status=00'),
                    captured()+b'extra\n', b'x'*16485, b''):
            with self.subTest(raw=raw[-90:]):
                with self.assertRaises(C.Stop):
                    C.split_capture(raw)

    def test_every_body_truncation_is_rejected(self):
        for index in range(len(SYNTHETIC)):
            # Keep a full trailer without repairing the truncated contract body.
            try:
                result = self.assess(captured(body=SYNTHETIC[:index]))[1]
            except C.Stop:
                continue
            self.assertEqual(result['decision'], 'REJECT')

    def test_candidate_followed_by_stop_cannot_accept(self):
        self.assertEqual(self.assess(captured(body=SYNTHETIC+b'STOP phase=final-clock\n'))[1]['decision'], 'REJECT')

    def test_default_and_help_do_not_access_network_or_package(self):
        for arguments in ([], ['--help']):
            result = subprocess.run([sys.executable, '-B', str(HERE/'capture_lookup_trial.py')]+arguments,
                                    capture_output=True)
            self.assertEqual(result.returncode, 0)
            self.assertIn(b'usage:', result.stdout)
            self.assertNotIn(b'VERIFIED:', result.stdout)

    def test_forced_death_action_is_not_exposed(self):
        result = subprocess.run([sys.executable, '-B', str(HERE/'capture_lookup_trial.py'), 'forced-death'],
                                capture_output=True)
        self.assertEqual(result.returncode, 2)

    def test_remote_preserves_fixed_omap_quoting_and_separate_byte_streams(self):
        import shlex
        script = 'echo "literal text"\nexit 0\n'
        with patch.object(C.subprocess, 'run', return_value=reply()) as call:
            C.remote(script, b'binary\x00data')
        command = call.call_args.args[0]
        self.assertEqual(command[:-1], C.SSH)
        self.assertEqual(shlex.split(command[-1]), ['on', '-f', 'hu-omap', '/bin/sh', '-c', script])
        self.assertEqual(call.call_args.kwargs['stdout'], subprocess.PIPE)
        self.assertEqual(call.call_args.kwargs['stderr'], subprocess.PIPE)
        self.assertEqual(call.call_args.kwargs['input'], b'binary\x00data')
        self.assertEqual(call.call_args.kwargs['timeout'], 90)
        self.assertNotIn('shell', call.call_args.kwargs)


class PackageAndTransport(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='nbt-lookup-client-host-')
        self.root = Path(self.temp.name)/'package'
        (self.root/'bin').mkdir(parents=True)
        self.raw = b'synthetic own executable bytes, never executed'
        for name in ('capture_lookup_trial.py', 'assess_trial.py', 'PACKAGE.json', 'README.md', 'audit.json'):
            (self.root/name).write_bytes(b'synthetic package component\n')
        (self.root/'bin'/C.NAME).write_bytes(self.raw)
        self.manifest()
        self.patches = [patch.object(C, 'ROOT', self.root), patch.object(C, 'SHA', C.digest(self.raw)),
                        patch.object(C, 'SIZE', len(self.raw))]
        for item in self.patches:
            item.start()
        self.out = contextlib.redirect_stdout(io.StringIO())
        self.err = contextlib.redirect_stderr(io.StringIO())
        self.out.__enter__()
        self.err.__enter__()

    def tearDown(self):
        self.err.__exit__(None, None, None)
        self.out.__exit__(None, None, None)
        for item in reversed(self.patches):
            item.stop()
        self.temp.cleanup()

    def manifest(self):
        files = sorted(p for p in self.root.rglob('*') if p.is_file() and p.name != 'SHA256SUMS')
        (self.root/'SHA256SUMS').write_text(''.join(C.digest(p.read_bytes())+'  '+str(p.relative_to(self.root))+'\n' for p in files))

    def test_valid_package_and_tampered_executable(self):
        C.check_local()
        (self.root/'bin'/C.NAME).write_bytes(b'changed')
        with self.assertRaises(C.Stop):
            C.check_local()
        self.manifest()  # Updating the manifest cannot bypass the independent binary pin.
        with self.assertRaises(C.Stop):
            C.check_local()

    def test_missing_manifest_components_duplicate_and_traversal_refuse(self):
        original = (self.root/'SHA256SUMS').read_text()
        for bad in ('0'*64+'  ../escape\n', original+original.splitlines()[0]+'\n',
                    '\n'.join(original.splitlines()[1:])+'\n'):
            (self.root/'SHA256SUMS').write_text(bad)
            with self.assertRaises(C.Stop):
                C.check_local()

    def test_linked_manifest_or_parent_refuses(self):
        manifest = self.root/'SHA256SUMS'
        target = self.root.parent/'external-manifest'
        target.write_bytes(manifest.read_bytes())
        manifest.unlink()
        manifest.symlink_to(target)
        with self.assertRaises(C.Stop):
            C.check_local()
        manifest.unlink()
        manifest.write_bytes(target.read_bytes())
        (self.root/'bin').rename(self.root/'real-bin')
        (self.root/'bin').symlink_to('real-bin', target_is_directory=True)
        with self.assertRaises(C.Stop):
            C.check_local()

    def test_copy_new_or_existing_requires_independent_readback(self):
        for message in (b'RAM_COPY_COMPLETE\n', b'NBT_RAM_EXISTS\n'):
            with patch.object(C, 'remote', side_effect=[reply(message), reply(self.raw)]) as call:
                C.copy_ram()
                self.assertEqual(call.call_count, 2)
                self.assertIn('set -C', call.call_args_list[0].args[0])
                self.assertEqual(call.call_args_list[0].args[1], self.raw)

    def test_copy_errors_do_not_retry_or_readback(self):
        for response in (reply(b'STOP_LINK\n', 2), reply(b'RAM_COPY_COMPLETE\n', 255),
                         reply(b'RAM_COPY_COMPLETE\n', stderr=b'diagnostic')):
            with patch.object(C, 'remote', return_value=response) as call:
                with self.assertRaises(C.Stop):
                    C.copy_ram()
                self.assertEqual(call.call_count, 1)

    def test_readback_corruption_mode_error_or_stderr_refuses(self):
        for response in (reply(b'changed'), reply(self.raw, 1), reply(self.raw, stderr=b'diagnostic')):
            with patch.object(C, 'remote', return_value=response):
                with self.assertRaises(C.Stop):
                    C.readback()

    def test_help_requires_exact_revision_and_both_clean_status_and_stderr(self):
        with patch.object(C, 'readback'), patch.object(C, 'remote', return_value=reply(C.HELP)):
            C.help_only()
        for response in (reply(C.HELP, 1), reply(C.HELP, stderr=b'error'), reply(C.HELP.replace(b'dummy-2', b'dummy-1'))):
            with patch.object(C, 'readback'), patch.object(C, 'remote', return_value=response):
                with self.assertRaises(C.Stop):
                    C.help_only()

    def run_trial(self, response=None, error=None):
        with patch.object(C, 'help_only'), patch.object(C, 'load_gate', return_value=GATE), \
                patch.object(C, 'remote', return_value=response, side_effect=error) as call:
            if error is None and response.stdout == captured() and response.returncode == 0 and not response.stderr:
                C.trial()
            else:
                with self.assertRaises(C.Stop):
                    C.trial()
            self.assertEqual(call.call_count, 1)
            self.assertIn('--normal-expiry', call.call_args.args[0])
            self.assertNotIn('--forced-death', call.call_args.args[0])
        return next(self.root.parent.glob('nbt-lookup-run-*'))

    def test_complete_mock_trial_saves_exact_bytes_and_actual_statuses(self):
        folder = self.run_trial(reply(captured()))
        self.assertEqual((folder/'ssh.stdout.raw').read_bytes(), captured())
        self.assertEqual((folder/'capture.log').read_bytes(), SYNTHETIC)
        self.assertEqual((folder/'ssh.stderr.raw').read_bytes(), b'')
        result = json.loads((folder/'result.json').read_text())
        self.assertEqual(result['decision'], 'ACCEPT')
        self.assertEqual(result['program_exit'], 0)
        self.assertEqual(result['ssh_exit'], 0)

    def test_timeout_retains_partial_streams_and_rejection(self):
        folder = self.run_trial(error=subprocess.TimeoutExpired('mock ssh', 90,
                               output=b'partial\x00capture', stderr=b'connection lost\n'))
        self.assertEqual((folder/'ssh.stdout.raw').read_bytes(), b'partial\x00capture')
        self.assertEqual((folder/'ssh.stderr.raw').read_bytes(), b'connection lost\n')
        self.assertEqual(json.loads((folder/'result.json').read_text())['decision'], 'REJECT')

    def test_disconnect_retains_complete_looking_log_but_rejects(self):
        folder = self.run_trial(reply(captured(), 255, b'connection reset\n'))
        result = json.loads((folder/'result.json').read_text())
        self.assertEqual(result['decision'], 'REJECT')
        self.assertEqual(result['ssh_exit'], 255)

    def test_missing_trailer_retains_raw_capture_and_rejection(self):
        folder = self.run_trial(reply(SYNTHETIC))
        self.assertEqual((folder/'ssh.stdout.raw').read_bytes(), SYNTHETIC)
        self.assertEqual(json.loads((folder/'result.json').read_text())['decision'], 'REJECT')


if __name__ == '__main__':
    unittest.main(verbosity=2)
