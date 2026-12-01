#!/usr/bin/env python3
"""Capture public QNX SDK declarations/assembly only; no target link or run."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile

ROOT = Path(__file__).resolve().parent
SOURCES = frozenset(('README.md', 'DESIGN.md', 'PROVENANCE.json',
                     'sdk_boundary.c', 'review_sdk.py', 'test_review.py'))
COMPILER = 'arm-unknown-nto-qnx6.5.0eabi-gcc'
IMAGE = 'qnx65-armv7-toolchain:4.9'
FLAGS = ['-std=gnu99', '-O2', '-Wall', '-Wextra', '-Werror', '-D_QNX_SOURCE',
         '-march=armv7-a', '-mfpu=vfpv3', '-mfloat-abi=softfp']
OUTPUTS = ('sdk_boundary.s', 'sdk_boundary.i', 'sdk_boundary.macros.txt')


def sha(data):
    return hashlib.sha256(data).hexdigest()


def verify(root):
    manifest = root / 'SHA256SUMS'
    if manifest.is_symlink() or not manifest.is_file():
        raise ValueError('Missing/linked source manifest')
    pins = {}
    for line in manifest.read_text(encoding='ascii').splitlines():
        match = re.fullmatch(r'([0-9a-f]{64})  ([A-Za-z0-9_.-]+)', line)
        if not match:
            raise ValueError('Invalid manifest record')
        digest, name = match.groups()
        path = root / name
        if (name in pins or name not in SOURCES or path.is_symlink()
                or not path.is_file() or sha(path.read_bytes()) != digest):
            raise ValueError('Source hash/type/name mismatch: ' + name)
        pins[name] = digest
    if set(pins) != SOURCES:
        raise ValueError('Incomplete source manifest')
    return pins


def compile_plan(root, out):
    for path in (root, out):
        if not path.is_absolute() or any(c in str(path) for c in ':\r\n'):
            raise ValueError('Docker mount paths must be absolute without colon/newline')
    docker = ['sudo', 'docker', 'run', '--rm', '--network=none', '--user',
              str(os.getuid()) + ':' + str(os.getgid()),
              '-v', str(root) + ':/src:ro', '-v', str(out) + ':/out',
              '-w', '/src', IMAGE, COMPILER]
    src = '/src/sdk_boundary.c'
    return [
        ('compiler-version.txt', docker + ['--version']),
        (None, docker + FLAGS + ['-S', '-o', '/out/sdk_boundary.s', src]),
        (None, docker + FLAGS + ['-E', '-P', '-o', '/out/sdk_boundary.i', src]),
        ('sdk_boundary.macros.txt', docker + FLAGS + ['-dM', '-E', src])
    ]


def validate_outputs(out):
    data = {}
    for name in ('compiler-version.txt',) + OUTPUTS:
        path = out / name
        if path.is_symlink() or not path.is_file():
            raise ValueError('Missing/linked SDK output: ' + name)
        raw = path.read_bytes()
        if not raw or len(raw) > 4 * 1024 * 1024 or b'\0' in raw or raw.startswith(b'\x7fELF'):
            raise ValueError('Not bounded text SDK output: ' + name)
        data[name] = raw.decode('ascii')
    macros = data['sdk_boundary.macros.txt']
    for pattern in (r'^#define __QNXNTO__ 1$', r'^#define __ARMEL__ 1$',
                    r'^#define __SIZEOF_POINTER__ 4$'):
        if not re.search(pattern, macros, re.M):
            raise ValueError('Compiler target macros differ from QNX little-endian ARM32')
    assembly = data['sdk_boundary.s']
    names = re.findall(r'^VALUE\((\w+),', (ROOT / 'sdk_boundary.c').read_text(), re.M)
    for symbol in ['nbt_sdk_signatures', 'nbt_sdk_poll_capture',
                   'nbt_sdk_nonblock_capture', 'nbt_sdk_signal_event_capture'] + [
                       'nbt_sdk_' + name for name in names]:
        if not re.search(r'^' + re.escape(symbol) + r':', assembly, re.M):
            raise ValueError('Missing assembly symbol: ' + symbol)
    preprocessed = data['sdk_boundary.i']
    for token in ('pthread_create', 'pthread_join', 'pthread_mutex_trylock',
                  'clock_gettime', 'timer_create', 'waitpid', 'nbt_sdk_signatures'):
        if not re.search(r'\b' + token + r'\b', preprocessed):
            raise ValueError('Incomplete SDK preprocessing: ' + token)
    return len(names)


def finish_archive(out):
    archive = out.with_name(out.name + '.tar.gz')
    if archive.exists() or archive.is_symlink() or (out / 'SHA256SUMS').exists():
        raise ValueError('Archive/output manifest already exists; preserve it')
    files = sorted(out.iterdir())
    for path in files:
        if (path.is_symlink() or not path.is_file()
                or path.read_bytes().startswith(b'\x7fELF')):
            raise ValueError('Unexpected link/directory/ELF in review: ' + path.name)
    (out / 'SHA256SUMS').write_text(''.join(
        sha(path.read_bytes()) + '  ' + path.name + '\n' for path in files))
    with tarfile.open(archive, 'w:gz') as bundle:
        bundle.add(out, arcname=out.name)
    return archive


def run(parent):
    pins = verify(ROOT)
    for name in sorted(pins):
        print(name + ': OK', flush=True)
    parent = parent.expanduser().resolve()
    if not parent.is_dir():
        raise ValueError('Output parent must be an existing directory')
    out = Path(tempfile.mkdtemp(prefix='nbt-most-worker-sdk-review.', dir=str(parent)))
    print('Review directory: ' + str(out), flush=True)
    for name in pins:
        shutil.copyfile(ROOT / name, out / name)
    shutil.copyfile(ROOT / 'SHA256SUMS', out / 'SOURCE-SHA256SUMS')
    tests = subprocess.run([sys.executable, '-B', '-m', 'unittest', '-v', 'test_review'],
                           cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                           timeout=60, check=False)
    (out / 'host-tests.txt').write_bytes(tests.stdout)
    text = tests.stdout.decode('utf-8', errors='backslashreplace')
    print(text, end='', flush=True)
    match = re.search(r'\nRan (\d+) tests in [0-9.]+s\n\nOK\n', text)
    if tests.returncode or not match or 'skipped' in text:
        raise RuntimeError('Capture-helper host tests did not all pass; preserve ' + str(out))
    plan = compile_plan(ROOT, out)
    (out / 'compile-plan.json').write_text(json.dumps(plan, indent=2) + '\n')
    host = {'python': platform.python_version(), 'system': platform.system(),
            'machine': platform.machine()}
    (out / 'host-environment.json').write_text(json.dumps(host, indent=2) + '\n')
    for index, (stdout_name, command) in enumerate(plan):
        print('SDK capture step ' + str(index + 1) + '/4', flush=True)
        result = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                check=False, timeout=180)
        (out / ('compiler-step-' + str(index + 1) + '.stderr.txt')).write_bytes(result.stderr)
        if stdout_name:
            (out / stdout_name).write_bytes(result.stdout)
        elif result.stdout:
            raise RuntimeError('Unexpected compiler stdout; preserve ' + str(out))
        if result.returncode:
            print(result.stderr.decode('utf-8', errors='backslashreplace'), file=sys.stderr)
            raise RuntimeError('SDK capture failed; preserve ' + str(out))
    constants = validate_outputs(out)
    if verify(ROOT) != pins:
        raise ValueError('Source changed during capture')
    for name, digest in pins.items():
        if sha((out / name).read_bytes()) != digest:
            raise ValueError('Copied source changed: ' + name)
    review = {'kind': 'QNX_public_SDK_compile_only_capture',
              'source_sha256': pins, 'host': host,
              'helper_host_tests_passed': int(match.group(1)), 'skipped': 0,
              'named_sdk_constants_emitted': constants,
              'SDK_compiler_completed': True, 'target_ELF_linked_or_executed': False,
              'DSI_or_BMW_library_loaded': False, 'vehicle_connection': False,
              'private_DSI_ABI_verified': False,
              'real_deadlines_or_callback_quiescence_verified': False,
              'native_worker_implemented': False, 'live_RPM_verified': False}
    (out / 'review.json').write_text(json.dumps(review, indent=2) + '\n')
    archive = finish_archive(out)
    print(sha(archive.read_bytes()) + '  ' + str(archive), flush=True)
    print('SDK text capture complete: no target ELF, execution, library load or BMW connection.', flush=True)
    print('Review archive: ' + str(archive), flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check-local', action='store_true', help='verify source only; no Docker')
    parser.add_argument('--output-parent', type=Path, default=Path.home())
    args = parser.parse_args()
    try:
        if args.check_local:
            verify(ROOT)
            print('All six source pins verified. No SDK operation performed.')
        else:
            run(args.output_parent)
    except (OSError, UnicodeError, ValueError, RuntimeError, subprocess.SubprocessError) as error:
        print('STOP: ' + str(error), file=sys.stderr)
        sys.exit(1)
