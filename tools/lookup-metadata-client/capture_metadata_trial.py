#!/usr/bin/env python3
"""Chromebook capture for one inert normal-expiry metadata trial; default is help."""
import argparse
import datetime
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import shlex
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
CLIENT_REVISION = 'metadata-capture-auth-1'
NAME = 'nbt_lookup_metadata_trial'
SHA = '28cdb11b7289749644e40be2fe165a759fecd6bef5c4602153d284e0fec8b50a'
SIZE = 21416
TARGET = '/dev/shmem/nbt_lookup_metadata_trial_28cdb11b7289'
SSH = ['ssh', '-T', '-oHostKeyAlgorithms=+ssh-rsa', '-oControlPath=none',
       '-oControlMaster=no', '-oConnectTimeout=10', '-oConnectionAttempts=1',
       '-oBatchMode=no', '-oPreferredAuthentications=password',
       '-oNumberOfPasswordPrompts=1', 'root@192.168.16.101']
# Keep password authentication to one prompt, with no interactive-method
# fallback or shared connection. OpenSSH authenticates before executing the
# remote command. A bad password therefore ends that connection, rather than
# succeeding on a retry and contaminating a completed trial's stderr.
EXIT_LINE = re.compile(rb'NBT_METADATA_PROGRAM_EXIT status=(0|[1-9][0-9]{0,2})\n')
HELP = (('Usage: '+TARGET+' --normal-expiry\n') +
        'Revision: lookup-metadata-2; default/help creates nothing.\n' +
        'Fixed dummy RAM file metadata and open-handle test; no plugin, XML, HMI or RPM.\n' +
        'Offline review build: do not run on the car before target package review.\n' +
        'NBT_METADATA_HELP_EXIT status=0\n').encode('ascii')


class Stop(Exception):
    pass


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def check_local():
    """Verify frozen package files, then independently pin the ARM executable."""
    manifest = ROOT/'SHA256SUMS'
    if manifest.is_symlink() or not manifest.is_file():
        raise Stop('use the complete frozen nbt-lookup-metadata-auth-ready folder')
    seen = set()
    for line in manifest.read_text(encoding='ascii').splitlines():
        match = re.fullmatch(r'([0-9a-f]{64})  ([A-Za-z0-9_./-]+)', line)
        if not match:
            raise Stop('invalid local manifest record')
        sha, name = match.groups()
        relative = Path(name)
        if (relative.is_absolute() or '..' in relative.parts or name in seen
                or str(relative) != name):
            raise Stop('invalid or duplicate local manifest path')
        seen.add(name)
        path = ROOT
        for part in relative.parts:
            path = path/part
            if path.is_symlink():
                raise Stop('linked local package component: '+name)
        if not path.is_file() or digest(path.read_bytes()) != sha:
            raise Stop('local checksum/type mismatch: '+name)
    required = {'capture_metadata_trial.py', 'assess_metadata.py', 'PACKAGE.json',
                'README.md', 'audit.json', 'bin/'+NAME}
    if not required.issubset(seen):
        raise Stop('incomplete local manifest')
    raw = (ROOT/'bin'/NAME).read_bytes()
    if len(raw) != SIZE or digest(raw) != SHA:
        raise Stop('frozen executable mismatch')


def remote(script, data=b'', timeout=90):
    # Fixed scripts/constants only; no shell=True, custom target or password storage.
    command = 'on -f hu-omap /bin/sh -c '+shlex.quote(script)
    return subprocess.run(SSH+[command], input=data, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, timeout=timeout, check=False)


def show_stderr(raw):
    if raw:
        sys.stderr.write(raw.decode('utf-8', errors='backslashreplace'))
        sys.stderr.flush()


def readback():
    result = remote('set -e\n[ -f '+TARGET+' ]\n[ ! -L '+TARGET+' ]\n'
                    '[ -x '+TARGET+' ]\ncat '+TARGET+'\n')
    show_stderr(result.stderr)
    if (result.returncode != 0 or result.stderr or len(result.stdout) != SIZE
            or digest(result.stdout) != SHA):
        raise Stop('RAM read-back/type/mode check failed; do not run the trial')
    print('VERIFIED: '+NAME+' '+SHA, flush=True)


def copy_ram():
    script = ('set -e\nif [ -L '+TARGET+' ]; then echo STOP_LINK; exit 2; fi\n'
              'if [ -e '+TARGET+' ]; then echo NBT_RAM_EXISTS; exit 0; fi\n'
              'umask 077\n(set -C; cat > '+TARGET+')\n'
              'chmod 700 '+TARGET+'\necho RAM_COPY_COMPLETE\n')
    result = remote(script, (ROOT/'bin'/NAME).read_bytes())
    show_stderr(result.stderr)
    if (result.returncode != 0 or result.stderr or result.stdout not in
            (b'RAM_COPY_COMPLETE\n', b'NBT_RAM_EXISTS\n')):
        raise Stop('RAM transfer refused/failed; preserve the existing file')
    readback()


def help_only():
    readback()
    result = remote('ulimit -c 0 || exit 1\n'+TARGET+' --help\n'
                    'nbt_status=$?\necho NBT_METADATA_HELP_EXIT status=$nbt_status\n'
                    'exit "$nbt_status"\n')
    show_stderr(result.stderr)
    if result.returncode != 0 or result.stderr or result.stdout != HELP:
        raise Stop('help-only output/startup differs from the reviewed build')
    print(result.stdout.decode('ascii'), end='', flush=True)


def split_capture(raw):
    """Strip only the final complete shell-observed trailer; preserve all other bytes."""
    if type(raw) is not bytes or not 1 <= len(raw) <= 16484 or not raw.endswith(b'\n'):
        raise Stop('missing, incomplete or oversized capture')
    end = raw.rfind(b'\n', 0, len(raw)-1)+1
    match = EXIT_LINE.fullmatch(raw[end:])
    if not match or int(match.group(1)) > 255:
        raise Stop('missing or invalid final program exit trailer')
    body = raw[:end]
    if re.search(rb'(?m)^NBT_METADATA_PROGRAM_EXIT ', body):
        raise Stop('duplicate program exit trailer')
    return body, int(match.group(1))


def load_gate():
    spec = importlib.util.spec_from_file_location('lookup_metadata_gate', ROOT/'assess_metadata.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def evaluate(raw, transport_exit, stderr, gate):
    body, status = split_capture(raw)
    result = gate.assess_normal(body, program_exit=status,
                                transport_exit=transport_exit, stderr=stderr)
    result.update(program_exit=status, ssh_exit=transport_exit,
                  transport_status_agrees=(type(transport_exit) is int and transport_exit == status))
    if not result['transport_status_agrees']:
        result['reasons'].append('SSH/QNET status disagrees with shell-observed program status')
        result['decision'] = 'REJECT'
    return body, result


def trial():
    # No retries. Revalidate volatile RAM and help before the single explicit trial.
    help_only()
    folder = Path(tempfile.mkdtemp(prefix='nbt-metadata-auth-run-', dir=str(ROOT.parent)))
    print('Capture directory: '+str(folder), flush=True)
    metadata = {
        'started_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(),
        'purpose': 'inert 586-byte metadata redirect normal-expiry trial',
        'client_revision': CLIENT_REVISION,
        'executable_sha256': SHA, 'decision': 'REJECT',
        'live_rpm_verified': False, 'hmi_integration_verified': False,
    }
    result_path = folder/'result.json'
    result_path.write_text(json.dumps(metadata, indent=2)+'\n')
    script = ('ulimit -c 0 || exit 1\n'+TARGET+' --normal-expiry\n'
              'nbt_status=$?\necho NBT_METADATA_PROGRAM_EXIT status=$nbt_status\n'
              'exit "$nbt_status"\n')
    raw, stderr = b'', b''
    try:
        result = remote(script)
        metadata['ssh_exit'] = result.returncode
        raw, stderr = result.stdout, result.stderr
        body, assessment = evaluate(raw, result.returncode, stderr, load_gate())
        (folder/'capture.log').write_bytes(body)
        metadata.update(assessment)
    except subprocess.TimeoutExpired as error:
        raw, stderr = error.output or b'', error.stderr or b''
        metadata['error'] = 'SSH/capture timeout; native outcome unverified; do not retry'
    except (Stop, OSError, ValueError) as error:
        metadata['error'] = str(error)
    except KeyboardInterrupt:
        metadata['error'] = 'Interrupted capture; native outcome unverified; do not retry'
    finally:
        (folder/'ssh.stdout.raw').write_bytes(raw)
        (folder/'ssh.stderr.raw').write_bytes(stderr)
        metadata['raw_stdout_sha256'] = digest(raw)
        metadata['raw_stderr_sha256'] = digest(stderr)
        metadata['raw_stdout_bytes'] = len(raw)
        metadata['raw_stderr_bytes'] = len(stderr)
        result_path.write_text(json.dumps(metadata, indent=2)+'\n')
    show_stderr(stderr)
    print(json.dumps(metadata, indent=2), flush=True)
    print('Saved: '+str(folder), flush=True)
    if metadata['decision'] != 'ACCEPT':
        raise Stop('trial not accepted; preserve and share the complete capture; do not retry')
    print('ACCEPT: exact metadata normal-expiry capture, program/SSH exit 0 and strict gate accepted')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', nargs='?', choices=[
        'check-local', 'copy-ram', 'check-ram', 'help-only', 'trial'])
    args = parser.parse_args()
    if args.action is None:
        parser.print_help()
        return 0
    try:
        check_local()
        if args.action == 'check-local':
            print('All local files and the unchanged revision-2 executable pin verified; client '+CLIENT_REVISION+'.')
        elif args.action == 'copy-ram':
            copy_ram()
        elif args.action == 'check-ram':
            readback()
        elif args.action == 'help-only':
            help_only()
        else:
            trial()
    except (Stop, OSError, ValueError, subprocess.TimeoutExpired) as error:
        print('STOP: '+str(error), file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
