"""Synthetic/mocked captures and local ssh -G; no network, QNX or ARM execution."""
import contextlib
import importlib.util
import io
import struct
import json
import shutil
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import capture_metadata_trial as C

HERE = Path(__file__).resolve().parent
GATE_PATH = HERE/'assess_metadata.py'
if not GATE_PATH.exists():
    GATE_PATH = HERE.parent/'lookup-metadata-trial/assess_metadata.py'
spec = importlib.util.spec_from_file_location('client_test_gate', GATE_PATH)
GATE = importlib.util.module_from_spec(spec)
spec.loader.exec_module(GATE)
FRAME=struct.pack('<HHIHHIIIIHHHHBBH',0x100,1,0,2048,16,0x11223344,0x55667788,0x880,0,0x40,0,0,1,0,0,8)+b'\0'+b'padding'+struct.pack('<HHI',0x104,8,0)
SYNTHETIC=('''BEGIN kind=native mode=normal-expiry pid=123
READY provider=456 endpoint=/dev/nbt_lookup_metadata.456 backing=/ramdisk/mm/.nbt-lookup-metadata.456/dummy-body.bin
STAT_BEFORE bytes=586 mode=0444 identity=backing
HELD raw_offset=100 stdio=unbuffered identity=backing
STAT_FRAME policy=0 msglen=56 capacity=2056 offset=0 captured=56 clipped=0 hex='''+FRAME.hex()+'''
HELPER exit=0 accepted=3 opens=2 stats=1 refused=0 last_policy=0 subtype=2 flags=1 msglen=41 backing=preserved
REAPED provider=456 expected=exit0
NEW_OPEN refused errno=2
STAT_AFTER refused errno=2
RAW_AFTER bytes=586 seek=0 close=0
STDIO_AFTER bytes=586 tell=586 close=0 unbuffered=yes
CLEANED backing=exact-owned-file directory=exact-owned-directory
RESULT candidate=complete revision=lookup-metadata-2 kind=native mode=normal-expiry elapsed_ms=10100
''').encode()


def captured(status=0, body=SYNTHETIC):
    return body+b'NBT_METADATA_PROGRAM_EXIT status='+str(status).encode()+b'\n'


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
        self.assertFalse(result['live_RPM_or_HMI_verified'])
        self.assertEqual(result['first_stat_frame_bytes'], 56)
        self.assertTrue(result['first_stat_frame_header_and_tail_match'])

    def test_invalid_stat_header_is_preserved_and_rejected(self):
        bad_frame = bytearray(FRAME)
        bad_frame[2] = 2  # Ordinary-open subtype cannot stand in for combined stat.
        bad = SYNTHETIC.replace(FRAME.hex().encode(), bytes(bad_frame).hex().encode())
        body, result = self.assess(captured(body=bad))
        self.assertEqual(body, bad)
        self.assertEqual(result['decision'], 'REJECT')

    def test_old_open_only_capture_cannot_pass_metadata_gate(self):
        old = b''.join(line for line in SYNTHETIC.splitlines(keepends=True)
                       if not line.startswith((b'STAT_BEFORE ', b'STAT_FRAME ', b'STAT_AFTER ')))
        old = old.replace(b'lookup-metadata-2', b'lookup-dummy-2')
        body, result = self.assess(captured(body=old))
        self.assertEqual(body, old)
        self.assertEqual(result['decision'], 'REJECT')

    def test_capacity_above_reviewed_2056_bound_cannot_accept(self):
        bad=SYNTHETIC.replace(b'capacity=2056',b'capacity=2057')
        body,result=self.assess(captured(body=bad))
        self.assertEqual(body,bad)
        self.assertEqual(result['decision'],'REJECT')

    def test_original_failed_request_cannot_pass_with_substituted_status(self):
        bad=b'\n'.join((
            b'BEGIN kind=native mode=normal-expiry pid=5406837',
            b'READY provider=5410934 endpoint=/dev/nbt_lookup_metadata.5410934 backing=/ramdisk/mm/.nbt-lookup-metadata.5410934/dummy-body.bin',
            b'STAT_FRAME policy=7 msglen=56 capacity=2056 offset=0 captured=56 clipped=0 hex=0001010000000000b8090f000000000000000000800800000000000040000000000001000000080000000000000000000401080000000000',
            b'HELPER exit=1 accepted=0 opens=0 stats=0 refused=1 last_policy=7 subtype=1 flags=2176 msglen=56 backing=preserved',
            b'STOP phase=metadata-control errno_snapshot=13 fixtures=preserved-if-created',b''))
        for status in (0,1):
            body,result=self.assess(captured(status,body=bad),status)
            self.assertEqual(body,bad)
            self.assertEqual(result['decision'],'REJECT')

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
            result = subprocess.run([sys.executable, '-B', str(HERE/'capture_metadata_trial.py')]+arguments,
                                    capture_output=True)
            self.assertEqual(result.returncode, 0)
            self.assertIn(b'usage:', result.stdout)
            self.assertNotIn(b'VERIFIED:', result.stdout)

    def test_forced_death_action_is_not_exposed(self):
        result = subprocess.run([sys.executable, '-B', str(HERE/'capture_metadata_trial.py'), 'forced-death'],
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

    def test_real_ssh_effective_auth_options_override_config_without_connecting(self):
        if not shutil.which('ssh'):
            self.skipTest('OpenSSH client unavailable; no server/network test is attempted')
        with tempfile.TemporaryDirectory(prefix='nbt-ssh-config-') as temp:
            config = Path(temp)/'config'
            config.write_text('Host *\n  NumberOfPasswordPrompts 7\n'
                              '  PreferredAuthentications publickey,keyboard-interactive,password\n'
                              '  BatchMode yes\n  ControlMaster auto\n'
                              '  ControlPath /tmp/nbt-test-unopened-socket\n'
                              '  ConnectionAttempts 4\n')
            # -G only evaluates configuration. It does not authenticate,
            # open a connection, ask for passwords, or run a remote command.
            result = subprocess.run(C.SSH[:-1]+['-F',str(config),'-G',C.SSH[-1]],
                                    capture_output=True, timeout=5, check=True)
        values = dict(line.split(None,1) for line in result.stdout.decode().splitlines()
                      if len(line.split(None,1)) == 2)
        self.assertEqual(values['numberofpasswordprompts'],'1')
        self.assertEqual(values['preferredauthentications'],'password')
        self.assertEqual(values['batchmode'],'no')
        self.assertEqual(values['controlmaster'],'false')
        # OpenSSH versions may omit ControlPath entirely when it is disabled.
        self.assertIn(values.get('controlpath'),(None,'none'))
        self.assertEqual(values['connectionattempts'],'1')


class PackageAndTransport(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='nbt-lookup-client-host-')
        self.root = Path(self.temp.name)/'package'
        (self.root/'bin').mkdir(parents=True)
        self.raw = b'synthetic own executable bytes, never executed'
        for name in ('capture_metadata_trial.py', 'assess_metadata.py', 'PACKAGE.json', 'README.md', 'audit.json'):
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
        for response in (reply(C.HELP, 1), reply(C.HELP, stderr=b'error'), reply(C.HELP.replace(b'lookup-metadata-2', b'lookup-metadata-1'))):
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
        return next(self.root.parent.glob('nbt-metadata-auth-run-*'))

    def test_readback_auth_failure_cannot_reach_help_or_active_trial(self):
        with patch.object(C,'remote',return_value=reply(status=255,stderr=b'Permission denied.\n')) as call:
            with self.assertRaises(C.Stop):
                C.trial()
        self.assertEqual(call.call_count,1)
        self.assertNotIn('--help',call.call_args.args[0])
        self.assertNotIn('--normal-expiry',call.call_args.args[0])
        self.assertEqual(list(self.root.parent.glob('nbt-metadata-auth-run-*')),[])

    def test_help_auth_failure_cannot_reach_active_trial(self):
        with patch.object(C,'remote',side_effect=[reply(self.raw),reply(status=255,stderr=b'Permission denied.\n')]) as call:
            with self.assertRaises(C.Stop):
                C.trial()
        self.assertEqual(call.call_count,2)
        self.assertIn('--help',call.call_args_list[1].args[0])
        self.assertTrue(all('--normal-expiry' not in c.args[0] for c in call.call_args_list))
        self.assertEqual(list(self.root.parent.glob('nbt-metadata-auth-run-*')),[])

    def test_final_connection_auth_failure_saves_exact_streams_and_does_not_retry(self):
        error=b'root@192.168.16.101: Permission denied (publickey,password).\r\n'
        folder=self.run_trial(reply(status=255,stderr=error))
        self.assertEqual((folder/'ssh.stdout.raw').read_bytes(),b'')
        self.assertEqual((folder/'ssh.stderr.raw').read_bytes(),error)
        result=json.loads((folder/'result.json').read_text())
        self.assertEqual(result['decision'],'REJECT')
        self.assertEqual(result['ssh_exit'],255)
        self.assertNotIn('program_exit',result)

    def test_original_auth_retry_warnings_are_preserved_and_still_reject(self):
        warnings=b'Permission denied, please try again.\r\n'*2
        folder=self.run_trial(reply(captured(),stderr=warnings))
        self.assertEqual((folder/'ssh.stdout.raw').read_bytes(),captured())
        self.assertEqual((folder/'ssh.stderr.raw').read_bytes(),warnings)
        result=json.loads((folder/'result.json').read_text())
        self.assertEqual(result['decision'],'REJECT')
        self.assertEqual(result['reasons'],['Separate byte streams and empty stderr required'])

    def test_client_revision_is_recorded_separately_from_native_identity(self):
        folder=self.run_trial(reply(captured()))
        result=json.loads((folder/'result.json').read_text())
        self.assertEqual(result['client_revision'],'metadata-capture-auth-1')
        self.assertEqual(result['executable_sha256'],C.SHA)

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
