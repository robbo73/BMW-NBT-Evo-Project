"""Offline tests for Trial A packaging, scan model, discovery comparison and recovery logic.

No network, SSH, vehicle or BMW binary. The recovery shell script runs locally
against a fixture tree under NBT_FIXTURE_ROOT with dash, bash --posix and busybox sh
(QNX's shell itself is not available here).
"""
import copy
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest import mock

HERE = Path(__file__).resolve().parent


def load(name):
    spec = importlib.util.spec_from_file_location(name + '_under_test', HERE / (name + '.py'))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


S = load('manifest_scan_rule')
A = load('assemble_trial_a')
C = load('discovery_compare')
R = load('trial_a_recovery')
NAME = 'NbtAadXmlOnlyCheck'
MAN = NAME + '.manifest'
SIZES = {MAN: 549, 'NbtAad.xml': 10951, 'NbtAad_ALL_Texts.zip': 7487, 'NbtAad_ALL_Images.zip': 55671}
REAL_SOURCE = Path.home() / 'nbt-xml-only-review.v4kxtp03' / NAME
SHELLS = [cmd for cmd in (['dash'], ['bash', '--posix'], ['busybox', 'sh']) if shutil.which(cmd[0])]

MANIFEST_TEXT = b'''<?xml version="1.0" encoding="utf-8"?>
<plugin>
\t<name>NbtAadXmlOnlyCheck</name>
\t<type>App</type>
\t<file>{xmlOnly}</file>
\t<config>
\t\t<autoStart>no</autoStart>
\t\t<dependencies>
\t\t\t<pluginAppConnector>
\t\t\t\t<type>Etch</type>
\t\t\t\t<id>210</id>
\t\t\t\t<asyncCallbacks>yes</asyncCallbacks>
\t\t\t</pluginAppConnector>
\t\t</dependencies>
\t\t<parameters>
\t\t\t<DescFile>{pluginDir}/NbtAad.xml</DescFile>
\t\t\t<TextDBFile>{pluginDir}/NbtAad_ALL_Texts.zip</TextDBFile>
\t\t\t<ImageDBFile>{pluginDir}/NbtAad_ALL_Images.zip</ImageDBFile>
\t\t</parameters>
\t</config>
</plugin>
'''


def synthetic_payload():
    """Same names/sizes as Trial A; manifest text is the reviewed one, resources are filler."""
    files = {MAN: MANIFEST_TEXT}
    for name in ('NbtAad.xml', 'NbtAad_ALL_Texts.zip', 'NbtAad_ALL_Images.zip'):
        files[name] = (name.encode() * 10000)[:SIZES[name]]
    return files


def tree(root):
    """Content snapshot of a directory tree (type, link target, bytes)."""
    rows = {}
    for dirpath, dirnames, filenames in os.walk(root):
        for n in dirnames + filenames:
            p = os.path.join(dirpath, n)
            rel = os.path.relpath(p, root)
            if os.path.islink(p):
                rows[rel] = ('link', os.readlink(p))
            elif os.path.isdir(p):
                rows[rel] = ('dir',)
            else:
                rows[rel] = ('file', hashlib.sha256(Path(p).read_bytes()).hexdigest())
    return rows


# ---------------------------------------------------------------- scan model
class ScanRule(unittest.TestCase):
    def test_suffix_rule_matches_strstr_then_strcmp(self):
        self.assertTrue(S.suffix_matches(MAN))
        self.assertTrue(S.suffix_matches('.manifest'))
        for name in (MAN + '.used', MAN + '.bak', NAME + '.MANIFEST', NAME + '.Manifest',
                     NAME + '.manifes', 'a.manifest.manifest', NAME + '.manifest '):
            self.assertFalse(S.suffix_matches(name), name)

    def test_rename_to_used_moves_suffix_off_tail_so_next_scan_skips_it(self):
        with tempfile.TemporaryDirectory() as d:
            entry = Path(d) / NAME
            entry.mkdir()
            for n, b in synthetic_payload().items():
                (entry / n).write_bytes(b)
            self.assertEqual(S.scan_root(d), {NAME: [MAN]})
            os.rename(entry / MAN, entry / (MAN + '.used'))  # the Trial B / recovery disarm step
            self.assertEqual(S.manifests_in(str(entry)), [])
            self.assertEqual(S.scan_root(d), {})

    def test_two_levels_dirs_links_and_multiple_manifests(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / 'root-level.manifest').write_text('x')        # root file: never seen
            (root / 'F').mkdir()
            (root / 'F' / 'a.manifest').write_text('x')
            (root / 'F' / 'b.manifest').write_text('x')          # two manifests = two apps
            (root / 'F' / 'dir.manifest').mkdir()                 # directory: skipped
            (root / 'F' / 'link.manifest').symlink_to(root / 'F' / 'a.manifest')   # stat follows
            (root / 'F' / 'dangling.manifest').symlink_to(root / 'missing')        # stat fails
            (root / 'F' / 'deep').mkdir()
            (root / 'F' / 'deep' / 'c.manifest').write_text('x')  # third level: never seen
            (root / 'L').symlink_to(root / 'F')                   # linked folder stats as dir
            (root / 'Gone').symlink_to(root / 'nowhere')          # dangling folder: skipped
            want = ['a.manifest', 'b.manifest', 'link.manifest']
            self.assertEqual(S.scan_root(d), {'F': want, 'L': want})


# ---------------------------------------------------------------- assembly
class Assembly(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.src = Path(self.tmp.name) / 'src'
        self.src.mkdir()
        self.files = synthetic_payload()
        for n, b in self.files.items():
            (self.src / n).write_bytes(b)
        pins = {n: (len(b), hashlib.sha256(b).hexdigest()) for n, b in self.files.items()}
        patcher = mock.patch.object(A, 'PAYLOAD', pins)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_flat_layout_hashes_and_sidecars_outside_entry(self):
        out = Path(self.tmp.name) / 'out'
        layout = A.assemble(self.src, out)
        entry = out / 'var/opt/hmi/data/rw/Plugins' / NAME
        self.assertEqual(sorted(os.listdir(entry)), sorted(self.files))
        self.assertEqual(sorted(os.listdir(out)), ['SHA256SUMS', 'TRIAL-A-LAYOUT.json', 'var'])
        for n, b in self.files.items():
            self.assertEqual((entry / n).read_bytes(), b)
            self.assertEqual(os.stat(entry / n).st_mode & 0o777, 0o644)
        self.assertEqual(layout['entry_directory'], '/var/opt/hmi/data/rw/Plugins/' + NAME)
        self.assertEqual(layout['scan_model_selection'], {NAME: [MAN]})
        self.assertFalse(layout['vehicle_action_taken'])
        sums = (out / 'SHA256SUMS').read_text().splitlines()
        self.assertEqual(len(sums), 4)
        check = subprocess.run(['sha256sum', '-c', 'SHA256SUMS'], cwd=out, stdout=subprocess.PIPE)
        self.assertEqual(check.returncode, 0)

    def test_refusals_create_nothing(self):
        cases = {
            'extra': lambda: (self.src / (MAN + '.bak')).write_bytes(b'x'),
            'hash': lambda: (self.src / 'NbtAad.xml').write_bytes(b'y' * SIZES['NbtAad.xml']),
            'size': lambda: (self.src / 'NbtAad.xml').write_bytes(b'short'),
            'link': lambda: ((self.src / 'NbtAad.xml').unlink(),
                             (self.src / 'NbtAad.xml').symlink_to(self.src / MAN)),
            'missing': lambda: (self.src / 'NbtAad_ALL_Texts.zip').unlink(),
        }
        for label, damage in cases.items():
            with self.subTest(label):
                shutil.rmtree(self.src)
                self.src.mkdir()
                for n, b in self.files.items():
                    (self.src / n).write_bytes(b)
                damage()
                out = Path(self.tmp.name) / ('out-' + label)
                with self.assertRaises(A.Refuse):
                    A.assemble(self.src, out)
                self.assertFalse(out.exists())

    def test_existing_output_and_checkout_output_refused(self):
        out = Path(self.tmp.name) / 'exists'
        out.mkdir()
        with self.assertRaisesRegex(A.Refuse, 'exists'):
            A.assemble(self.src, out)
        with self.assertRaisesRegex(A.Refuse, 'outside the Git checkout'):
            A.assemble(self.src, HERE / 'should-not-be-created')
        self.assertFalse((HERE / 'should-not-be-created').exists())

    def test_manifest_identity_checks(self):
        for old, new in ((b'{xmlOnly}', b'{xmlOnlX}'), (b'>no<', b'>ye<'), (b'>210<', b'>211<')):
            with self.subTest(old):
                with self.assertRaises(A.Refuse):
                    A.check_manifest(MANIFEST_TEXT.replace(old, new))

class RealPayload(unittest.TestCase):
    @unittest.skipUnless(REAL_SOURCE.is_dir(), 'reviewed payload not on this machine')
    def test_real_reviewed_payload_matches_recorded_hashes(self):
        files = A.read_verified(REAL_SOURCE)
        self.assertEqual(sorted(files), sorted(A.PAYLOAD))
        A.check_manifest(files[MAN])
        self.assertEqual(files[MAN], MANIFEST_TEXT)  # the fixture manifest is the reviewed one


# ---------------------------------------------------------------- comparison
def report(names=(), pid=1, directory='/var/opt/hmi/data/rw//Plugins/' + NAME, state=3, **override):
    records = []
    for i, n in enumerate(names):
        row = {'address': hex(0x61000000 + i * 0x1000), 'name': n, 'state_raw': state}
        if n == NAME:
            row.update({'plugin_directory': directory, 'manifest_name': MAN, 'file_value': '{xmlOnly}',
                        'pluginAppInfo_pointer': '0x0', 'app_pointer': '0x0', 'connector_pointer': '0x0',
                        'autoStart': False, 'coded_directory_flag': False, 'xml_only_flag': False,
                        'native_base_vtable_matches': None})
            row.update(override)
        records.append(row)
    return {'pid': pid, 'mode': 'records', 'profile_sha256': 'P', 'result': 'completed',
            'observation': {'record_count': len(records), 'records': records,
                            'trial_name_present': {NAME: NAME in names, 'NbtAadInitCheck': False,
                                                   'NbtAad': False}}}


class Compare(unittest.TestCase):
    def test_doubled_slash_record_is_discovered(self):
        r = C.compare(report(()), report((NAME,), pid=2), 'P', 4766, 4767)
        self.assertEqual(r['verdict'], 'DISCOVERED')
        self.assertEqual(r['gated_fields']['plugin_directory']['raw'],
                         '/var/opt/hmi/data/rw//Plugins/' + NAME)
        self.assertEqual(r['corroboration']['record_count_delta'], 1)
        self.assertTrue(r['corroboration']['lifecycle_advanced_by_one'])
        self.assertIn('PROPOSED', r['definition_status'])
        self.assertFalse(r['live_CDS_or_RPM_verified'])

    def test_single_slash_and_extra_unrelated_record_still_discovered(self):
        after = report((NAME, 'SecurityMenu'), directory='/var/opt/hmi/data/rw/Plugins/' + NAME)
        r = C.compare(report(('SecurityMenu',)), after, 'P')
        self.assertEqual(r['verdict'], 'DISCOVERED')
        self.assertEqual(r['corroboration']['new_names'], [NAME])
        # count delta can exceed one when something else registers; name match decides
        r = C.compare(report(()), report((NAME, 'Other')), 'P')
        self.assertEqual(r['verdict'], 'DISCOVERED')
        self.assertEqual(r['corroboration']['record_count_delta'], 2)

    def test_trailing_slash_is_dropped_defensively(self):
        for directory in ('/var/opt/hmi/data/rw//Plugins/' + NAME + '/',
                          '/var/opt/hmi/data/rw/Plugins/' + NAME + '//'):
            r = C.compare(report(()), report((NAME,), directory=directory), 'P')
            self.assertEqual(r['verdict'], 'DISCOVERED', directory)
        self.assertEqual(C.normalise_directory('/'), '/')
        self.assertEqual(C.normalise_directory('//'), '/')

    def test_excluded_fields_never_gate(self):
        after = report((NAME,), state=6, xml_only_flag=True, app_pointer='0x62000000',
                       connector_pointer='0x62000100', native_base_vtable_matches=True)
        r = C.compare(report(()), after, 'P')
        self.assertEqual(r['verdict'], 'DISCOVERED')
        ctx = r['excluded_context']
        self.assertTrue(ctx['state_at_least_5'] and ctx['app_pointer_set'] and ctx['connector_pointer_set'])
        self.assertEqual(ctx['cds_most_rpm_activity'], 'not observed by this tool')

    def test_gated_field_mismatches(self):
        for field, value in (('plugin_directory', '/var/opt/hmi/data/rw/Plugins/Other'),
                             ('plugin_directory', '/ramdisk/mm/' + NAME),
                             ('manifest_name', MAN + '.used'),
                             ('manifest_name', '/var/opt/hmi/data/rw/Plugins/' + NAME + '/' + MAN),
                             ('file_value', 'libNbtAad.so'), ('autoStart', True)):
            with self.subTest(field=field, value=value):
                r = C.compare(report(()), report((NAME,), **{field: value}), 'P')
                self.assertEqual(r['verdict'], 'FIELD_MISMATCH')
                self.assertIn(field, r['reason'])

    def test_absent_after_is_not_discovered(self):
        r = C.compare(report(('SecurityMenu',)), report(('SecurityMenu',)), 'P')
        self.assertEqual(r['verdict'], 'NOT_DISCOVERED')

    def test_unusable_inputs_are_inconclusive(self):
        stopped = report(()); stopped['result'] = 'stopped'; stopped['reason'] = 'fingerprint'
        mappings = report(()); mappings['mode'] = 'mappings-only'; del mappings['observation']
        count = report((NAME,)); count['observation']['record_count'] = 2
        flag = report((NAME,)); flag['observation']['trial_name_present'][NAME] = False
        dupe = report(('X', 'X'))
        cases = [(stopped, report((NAME,)), 'P'), (report(()), mappings, 'P'),
                 (report(()), count, 'P'), (report(()), flag, 'P'), (dupe, report((NAME,)), 'P'),
                 (report((NAME,)), report((NAME,)), 'P'),          # name already in baseline
                 (report(()), report((NAME,)), 'OTHER-PROFILE')]
        for before, after, prof in cases:
            with self.subTest(before=before.get('result'), after=after.get('mode')):
                self.assertEqual(C.compare(before, after, prof)['verdict'], 'INCONCLUSIVE')

    def test_cli_writes_new_file_and_uses_live_profile_hash(self):
        prof = hashlib.sha256(C.PROFILE.read_bytes()).hexdigest()
        b, a = report(()), report((NAME,))
        b['profile_sha256'] = a['profile_sha256'] = prof
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            (d / 'b.json').write_text(json.dumps(b)); (d / 'a.json').write_text(json.dumps(a))
            args = ['--before', str(d / 'b.json'), '--after', str(d / 'a.json'), '--output', str(d / 'v.json')]
            with mock.patch('sys.stdout'), mock.patch('sys.stderr'):
                self.assertEqual(C.main(args), 0)
                self.assertEqual(json.loads((d / 'v.json').read_text())['verdict'], 'DISCOVERED')
                self.assertEqual(C.main(args), 2)  # existing output preserved

    def test_reader_profile_still_selects_trial_name(self):
        layout = json.loads(C.PROFILE.read_text())
        self.assertIn(NAME, layout['selected_names'])
        self.assertIn(NAME, layout['trial_names'])


# ---------------------------------------------------------------- recovery
class Recovery(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name) / 'fx'
        self.base = self.root / 'net/hu-omap/var/opt/hmi/data/rw/Plugins'
        self.entry = self.base / NAME
        self.base.mkdir(parents=True)
        (self.base / 'OtherPlugin').mkdir()
        (self.base / 'OtherPlugin' / 'Other.manifest').write_text('keep')
        (self.base / 'root-note.txt').write_text('keep')
        life = self.root / 'net/hu-omap/fs/sda1/dump/save'
        life.mkdir(parents=True)
        (life / 'Lifecycle.log').write_text('Current Lifecycle: 4766\n')
        self.shim = Path(self.tmp.name) / 'shim'

    def place(self, files=None):
        self.entry.mkdir()
        for n, b in (files or synthetic_payload()).items():
            (self.entry / n).write_bytes(b)

    def sh(self, shell, *args, fail_rm=None):
        env = dict(os.environ, NBT_FIXTURE_ROOT=str(self.root))
        if fail_rm:
            self.shim.mkdir(exist_ok=True)
            fake = self.shim / 'rm'
            fake.write_text('#!/bin/sh\ncase "$1" in *%s) exit 1;; esac\nexec /bin/rm "$@"\n' % fail_rm)
            fake.chmod(0o755)
            env['PATH'] = str(self.shim) + os.pathsep + env['PATH']
        proc = subprocess.run(shell + ['-s'] + list(args), input=(HERE / 'trial_a_remote.sh').read_bytes(),
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=env)
        return proc.returncode, proc.stdout.decode()

    def confirmed(self):
        return str(self.root) + R.ENTRY

    def others(self):
        return {k: v for k, v in tree(self.root).items() if not k.startswith(str(self.entry.relative_to(self.root)))}

    def test_script_never_forces_or_recurses(self):
        text = (HERE / 'trial_a_remote.sh').read_text()
        code = [l.split('#')[0] for l in text.splitlines()]
        for bad in ('rm -', 'rmdir -', 'mv -', 'reboot', 'shutdown', 'kill', 'slay', 'on -f', 'OnOffDSICommander'):
            self.assertFalse(any(bad in l for l in code), bad)

    def test_check_states_are_read_only(self):
        for shell in SHELLS:
            with self.subTest(shell=shell[0]):
                before = tree(self.root)
                code, out = self.sh(shell, 'check')
                self.assertEqual((code, R.parse_result(out)['state']), (0, 'ABSENT'))
                self.assertIn('FIXTURE MODE', out)
                self.place()
                before = tree(self.root)
                code, out = self.sh(shell, 'check')
                self.assertEqual((code, R.parse_result(out)['state']), (0, 'ARMED'))
                self.assertIn('LIFECYCLE Current Lifecycle: 4766', out)
                self.assertEqual(tree(self.root), before)
                shutil.rmtree(self.entry)

    def test_unexpected_content_refuses_and_touches_nothing(self):
        files = synthetic_payload()
        cases = {
            'extra file': lambda: (self.entry / 'notes.txt').write_text('x'),
            'hidden file': lambda: (self.entry / '.hidden').write_text('x'),
            'wrong size': lambda: (self.entry / 'NbtAad.xml').write_bytes(b'x'),
            'file link': lambda: ((self.entry / 'NbtAad.xml').unlink(),
                                  (self.entry / 'NbtAad.xml').symlink_to(self.base / 'root-note.txt')),
            'subdir': lambda: (self.entry / 'NbtAad.xml').unlink() or (self.entry / 'NbtAad.xml').mkdir(),
            'both manifests': lambda: (self.entry / (MAN + '.used')).write_bytes(files[MAN]),
            'foreign manifest': lambda: (self.entry / MAN).write_bytes(
                files[MAN].replace(b'{xmlOnly}', b'{xmlOnlY}')),
        }
        for label, damage in cases.items():
            for shell in SHELLS:
                with self.subTest(label=label, shell=shell[0]):
                    self.place(files)
                    damage()
                    before = tree(self.root)
                    code, out = self.sh(shell, 'check')
                    self.assertEqual((code, R.parse_result(out)['state']), (3, 'REFUSE'))
                    code, out = self.sh(shell, 'remove', self.confirmed())
                    self.assertEqual(code, 3)
                    self.assertEqual(tree(self.root), before)
                    shutil.rmtree(self.entry)

    def test_symlinked_entry_folder_refused(self):
        real = self.root / 'elsewhere'
        real.mkdir()
        for n, b in synthetic_payload().items():
            (real / n).write_bytes(b)
        self.entry.symlink_to(real)
        before = tree(self.root)
        for shell in SHELLS:
            code, out = self.sh(shell, 'remove', self.confirmed())
            self.assertEqual(code, 3, out)
        self.assertEqual(tree(self.root), before)

    def test_wrong_confirmation_touches_nothing(self):
        self.place()
        before = tree(self.root)
        for shell in SHELLS:
            for typed in ('', self.confirmed() + '/', self.confirmed().replace(NAME, 'OtherPlugin'),
                          str(self.root) + '/net/hu-omap/var/opt/hmi/data/rw/Plugins'):
                code, out = self.sh(shell, 'remove', typed)
                self.assertEqual(code, 2, out)
                self.assertEqual(R.parse_result(out)['state'], 'NOT_TOUCHED')
        self.assertEqual(tree(self.root), before)

    def test_remove_happy_path_only_removes_entry(self):
        for shell in SHELLS:
            with self.subTest(shell=shell[0]):
                self.place()
                others = self.others()
                code, out = self.sh(shell, 'remove', self.confirmed())
                self.assertEqual(code, 0, out)
                self.assertEqual(R.parse_result(out)['state'], 'ABSENT')
                self.assertIn('DONE rename', out)
                self.assertFalse(os.path.lexists(self.entry))
                self.assertEqual(self.others(), others)
                code, out = self.sh(shell, 'verify-absent')
                self.assertEqual((code, R.parse_result(out)['state']), (0, 'ABSENT'))

    def test_failure_mid_removal_stops_disarmed_and_resumes(self):
        # busybox sh runs its built-in rm applet and ignores the PATH shim, so it cannot inject this fault.
        for shell in [s for s in SHELLS if s[0] != 'busybox']:
            with self.subTest(shell=shell[0]):
                self.place()
                others = self.others()
                code, out = self.sh(shell, 'remove', self.confirmed(), fail_rm='NbtAad_ALL_Images.zip')
                self.assertEqual(code, 4, out)
                self.assertIn('stopping, nothing further attempted', out)
                self.assertEqual(R.parse_result(out)['state'], 'DISARMED')
                # Already disarmed: the scan model now skips the folder.
                self.assertEqual(S.manifests_in(str(self.entry)), [])
                self.assertNotIn(NAME, S.scan_root(str(self.base)))
                self.assertTrue((self.entry / 'NbtAad.xml').exists())  # later steps never ran
                code, out = self.sh(shell, 'verify-absent')
                self.assertEqual(code, 5)
                code, out = self.sh(shell, 'remove', self.confirmed())  # owner re-run resumes
                self.assertEqual(code, 0, out)
                self.assertNotIn('DONE rename', out)
                self.assertFalse(os.path.lexists(self.entry))
                self.assertEqual(self.others(), others)
                (self.shim / 'rm').unlink()

    def test_missing_scan_root_refuses(self):
        shutil.rmtree(self.root / 'net')
        for shell in SHELLS:
            code, out = self.sh(shell, 'check')
            self.assertEqual(code, 3)
            self.assertIn('scan root not reachable', out)
            code, out = self.sh(shell, 'selftest')
            self.assertIn('QNET /net/hu-omap NOT reachable', out)

    def test_selftest_and_unknown_mode(self):
        for shell in SHELLS:
            code, out = self.sh(shell, 'selftest')
            self.assertEqual((code, R.parse_result(out)['selftest']), (0, 'ok'), out)
            code, out = self.sh(shell, 'rm-everything')
            self.assertEqual(code, 2)

    # ---- wrapper: confirmation flow, with the script run locally instead of over SSH
    def local_runner(self, shell, sent):
        def run(args):
            sent.append(list(args))
            return self.sh(shell, *args)
        return run

    def test_wrapper_sends_remove_only_after_exact_typed_path(self):
        shell = SHELLS[0]
        self.place()
        before = tree(self.root)
        sent = []
        quiet = lambda *_: None
        code = R.recover('remove', self.local_runner(shell, sent), ask=lambda _: 'yes', out=quiet)
        self.assertEqual(code, 2)
        self.assertEqual(sent, [['check']])
        self.assertEqual(tree(self.root), before)
        sent.clear()
        log = []
        code = R.recover('remove', self.local_runner(shell, sent), ask=lambda _: self.confirmed(),
                         out=quiet, transcript=log)
        self.assertEqual(code, 0)
        self.assertEqual(sent, [['check'], ['remove', self.confirmed()]])
        self.assertFalse(os.path.lexists(self.entry))
        self.assertIn('[exit 0]', ''.join(log))

    def test_wrapper_never_removes_after_failed_check(self):
        self.place()
        (self.entry / 'extra').write_text('x')
        sent = []
        code = R.recover('remove', self.local_runner(SHELLS[0], sent), ask=lambda _: self.fail('asked'),
                         out=lambda *_: None)
        self.assertEqual(code, 3)
        self.assertEqual(sent, [['check']])

    def test_ssh_command_shape(self):
        with mock.patch.object(R.subprocess, 'run') as run:
            run.return_value = subprocess.CompletedProcess([], 0, b'RESULT state=ABSENT\n')
            R.ssh_runner('root@192.168.16.101')(['check'])
            argv = run.call_args[0][0]
        self.assertEqual(argv[0], 'ssh')
        self.assertEqual(argv[-4:], ['root@192.168.16.101', '/bin/sh', '-s', 'check'])
        self.assertEqual(run.call_args[1]['input'], (HERE / 'trial_a_remote.sh').read_bytes())

    def test_cli_refuses_existing_transcript_without_connecting(self):
        with tempfile.TemporaryDirectory() as d:
            t = Path(d) / 't.txt'
            t.write_text('keep')
            with mock.patch('sys.stdout'):
                code = R.main(['check', '--transcript', str(t)], runner_factory=lambda *_: self.fail('ran'))
            self.assertEqual(code, 2)
            self.assertEqual(t.read_text(), 'keep')


if __name__ == '__main__':
    unittest.main()
