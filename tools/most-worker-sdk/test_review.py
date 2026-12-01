"""Host-only capture-helper tests; fake SDK text is never called SDK evidence."""
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import tarfile
import tempfile
import unittest
import review_sdk as sdk


class Capture(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='nbt-sdk-helper-test-')
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def sources(self):
        for name in sdk.SOURCES:
            (self.root / name).write_text('synthetic source: ' + name)
        self.pin()

    def pin(self):
        (self.root / 'SHA256SUMS').write_text(''.join(
            hashlib.sha256((self.root / n).read_bytes()).hexdigest() + '  ' + n + '\n'
            for n in sorted(sdk.SOURCES)))

    def output(self):
        names = re.findall(r'^VALUE\((\w+),', (sdk.ROOT / 'sdk_boundary.c').read_text(), re.M)
        symbols = ['nbt_sdk_signatures', 'nbt_sdk_poll_capture', 'nbt_sdk_nonblock_capture',
                   'nbt_sdk_signal_event_capture'] + ['nbt_sdk_' + n for n in names]
        (self.root / 'compiler-version.txt').write_text('SYNTHETIC TEST COMPILER\n')
        (self.root / 'sdk_boundary.s').write_text('/* SYNTHETIC, NOT SDK EVIDENCE */\n' +
                                                '\n'.join(s + ':' for s in symbols))
        (self.root / 'sdk_boundary.macros.txt').write_text(
            '#define __QNXNTO__ 1\n#define __ARMEL__ 1\n#define __SIZEOF_POINTER__ 4\n')
        (self.root / 'sdk_boundary.i').write_text(
            '/* SYNTHETIC */ pthread_create pthread_join pthread_mutex_trylock '
            'clock_gettime timer_create waitpid nbt_sdk_signatures\n')

    def test_valid_manifest_and_changed_bytes(self):
        self.sources()
        self.assertEqual(set(sdk.verify(self.root)), sdk.SOURCES)
        (self.root / 'sdk_boundary.c').write_text('changed')
        with self.assertRaises(ValueError): sdk.verify(self.root)

    def test_missing_duplicate_extra_and_traversal_manifest_refuse(self):
        self.sources()
        original = (self.root / 'SHA256SUMS').read_text()
        variants = ['\n'.join(original.splitlines()[1:]), original + original.splitlines()[0] + '\n',
                    original + '0' * 64 + '  extra.c\n', original.replace('DESIGN.md', '../DESIGN.md')]
        for variant in variants:
            with self.subTest(variant=variant[-40:]):
                (self.root / 'SHA256SUMS').write_text(variant)
                with self.assertRaises(ValueError): sdk.verify(self.root)

    def test_symlink_source_or_manifest_refused(self):
        self.sources()
        p = self.root / 'sdk_boundary.c'
        p.rename(self.root / 'other.c'); p.symlink_to('other.c')
        with self.assertRaises(ValueError): sdk.verify(self.root)
        p.unlink(); p.write_text('regular'); self.pin()
        manifest = self.root / 'SHA256SUMS'
        manifest.rename(self.root / 'pins'); manifest.symlink_to('pins')
        with self.assertRaises(ValueError): sdk.verify(self.root)

    def test_compile_plan_only_preprocess_assembly_or_version(self):
        plan = sdk.compile_plan(Path('/source with spaces'), Path('/output with spaces'))
        self.assertEqual(len(plan), 4)
        for _, cmd in plan:
            compiler = cmd.index(sdk.COMPILER)
            args = cmd[compiler + 1:]
            self.assertTrue('--version' in args or '-S' in args or '-E' in args)
            self.assertNotIn('-c', args)
            self.assertNotIn('-shared', args)
            self.assertNotIn('-l', args)
            for arg in args:
                self.assertFalse(arg.endswith(('.o', '.so', '.exe')))
        self.assertEqual([n for n, _ in plan], ['compiler-version.txt', None, None, 'sdk_boundary.macros.txt'])

    def test_docker_plan_isolated_readonly_source_and_fixed_image(self):
        for _, cmd in sdk.compile_plan(Path('/srcroot'), Path('/outroot')):
            self.assertEqual(cmd[:5], ['sudo', 'docker', 'run', '--rm', '--network=none'])
            self.assertIn('/srcroot:/src:ro', cmd)
            self.assertIn('/outroot:/out', cmd)
            self.assertEqual(cmd.count(sdk.IMAGE), 1)
            self.assertNotIn('--privileged', cmd)
            self.assertNotIn('--net=host', cmd)

    def test_ambiguous_docker_mount_paths_refused(self):
        for path in (Path('relative'), Path('/bad:colon'), Path('/bad\nline')):
            with self.assertRaises(ValueError): sdk.compile_plan(path, Path('/out'))
            with self.assertRaises(ValueError): sdk.compile_plan(Path('/src'), path)

    def test_synthetic_outputs_exercise_validation_only(self):
        self.output()
        self.assertEqual(sdk.validate_outputs(self.root), 39)

    def test_missing_empty_and_binary_sdk_outputs_refuse(self):
        for name in sdk.OUTPUTS:
            for payload in (None, b'', b'\x7fELFfake', b'prefix\0tail'):
                with self.subTest(name=name, payload=payload):
                    self.output()
                    p = self.root / name
                    if payload is None: p.unlink()
                    else: p.write_bytes(payload)
                    with self.assertRaises(ValueError): sdk.validate_outputs(self.root)

    def test_symlink_sdk_output_refused(self):
        self.output()
        p = self.root / 'sdk_boundary.i'
        p.rename(self.root / 'copy.i'); p.symlink_to('copy.i')
        with self.assertRaises(ValueError): sdk.validate_outputs(self.root)

    def test_wrong_target_and_missing_declarations_refuse(self):
        for name, old, new in [('sdk_boundary.macros.txt', '__QNXNTO__ 1', '__linux__ 1'),
                               ('sdk_boundary.macros.txt', '__SIZEOF_POINTER__ 4', '__SIZEOF_POINTER__ 8'),
                               ('sdk_boundary.s', 'nbt_sdk_mutex_bytes:', 'missing:'),
                               ('sdk_boundary.i', 'pthread_join', 'missing')]:
            with self.subTest(name=name, old=old):
                self.output(); p = self.root / name
                p.write_text(p.read_text().replace(old, new))
                with self.assertRaises(ValueError): sdk.validate_outputs(self.root)

    def test_archive_manifest_exact_and_no_executable(self):
        (self.root / 'synthetic.txt').write_text('SYNTHETIC TEST ONLY\n')
        arc = sdk.finish_archive(self.root)
        self.addCleanup(arc.unlink)
        with tarfile.open(arc) as bundle:
            files = {Path(m.name).name: bundle.extractfile(m).read()
                     for m in bundle.getmembers() if m.isfile()}
        self.assertEqual(set(files), {'synthetic.txt', 'SHA256SUMS'})
        self.assertIn(hashlib.sha256(files['synthetic.txt']).hexdigest().encode(), files['SHA256SUMS'])
        manifest_before = (self.root / 'SHA256SUMS').read_bytes()
        with self.assertRaises(ValueError): sdk.finish_archive(self.root)
        self.assertEqual((self.root / 'SHA256SUMS').read_bytes(), manifest_before)

    def test_archive_refuses_symlinks_subdirectories_and_ELF(self):
        for kind in ('link', 'directory', 'ELF'):
            with self.subTest(kind=kind):
                p = self.root / 'unwanted'
                if kind == 'link': p.symlink_to('/not-a-file')
                elif kind == 'directory': p.mkdir()
                else: p.write_bytes(b'\x7fELFunexpected')
                with self.assertRaises(ValueError): sdk.finish_archive(self.root)
                if kind == 'directory': p.rmdir()
                else: p.unlink()

    def test_default_help_is_inert_and_bad_argument_refused(self):
        for args, code in [(['--help'], 0), (['--trial'], 2)]:
            p = subprocess.run([sys.executable, '-B', str(sdk.ROOT / 'review_sdk.py')] + args,
                               cwd=self.root, capture_output=True, timeout=5)
            self.assertEqual(p.returncode, code)
            self.assertEqual(list(self.root.iterdir()), [])

    def test_sdk_source_is_capture_not_program_or_private_ABI(self):
        c = (sdk.ROOT / 'sdk_boundary.c').read_text()
        self.assertNotRegex(c, r'\bmain\s*\(')
        self.assertNotIn('DSIClient', c)
        self.assertIn('#error', c)
        self.assertEqual(len(re.findall(r'^CHECK\(', c, re.M)), 4)
        self.assertEqual(len(re.findall(r'^VALUE\(', c, re.M)), 39)


if __name__ == '__main__':
    unittest.main()
