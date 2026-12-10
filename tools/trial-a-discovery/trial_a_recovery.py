#!/usr/bin/env python3
"""Owner-run Trial A recovery: SSH to Jacinto, remove only the Trial A folder, then knob restart.

Primary recovery path from docs/2026-12-08-discovery-scan-and-trial-plan.md section 3.4.
It needs Jacinto SSH *and* QNET to the OMAP (/net/hu-omap). Without both, it does
nothing useful: there is no SSH-independent route in this tool.

Modes (each sends trial_a_remote.sh over one SSH session; nothing is installed):
  selftest       read-only: utilities and QNET reachability on Jacinto
  check          read-only: classify the entry (ABSENT / ARMED / DISARMED / REFUSE)
  remove         runs check, shows the exact path, asks the owner to type it back,
                 then disarms and removes only the known Trial A files
  verify-absent  read-only: run after the knob restart

The knob restart is a physical owner action. This tool never restarts, reboots,
kills or signals anything, never uses rm -f / -r, and never retries.
Offline status: logic tested against Linux fixtures only; never run on the car.
"""
import argparse
from pathlib import Path
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
REMOTE = HERE / 'trial_a_remote.sh'
ENTRY = '/net/hu-omap/var/opt/hmi/data/rw/Plugins/NbtAadXmlOnlyCheck'
DEFAULT_TARGET = 'root@192.168.16.101'  # Jacinto, as in the existing reader tools
SSH = ['ssh', '-T', '-oHostKeyAlgorithms=+ssh-rsa', '-oControlPath=none', '-oConnectTimeout=15']


def ssh_runner(target):
    def run(args):
        command = SSH + [target, '/bin/sh', '-s'] + args
        proc = subprocess.run(command, input=REMOTE.read_bytes(), stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT, timeout=120)
        return proc.returncode, proc.stdout.decode('utf-8', 'replace')
    return run


def parse_result(text):
    lines = [l for l in text.splitlines() if l.startswith('RESULT ')]
    if not lines:
        return {}
    return dict(re.findall(r'(\w+)=("[^"]*"|\S+)', lines[-1][len('RESULT '):]))


def entry_line(text):
    for line in text.splitlines():
        if line.startswith('ENTRY '):
            return line[len('ENTRY '):]
    return None


def recover(mode, run, ask=input, out=print, transcript=None):
    def call(args):
        code, text = run(args)
        out(text.rstrip())
        if transcript is not None:
            transcript.append('$ remote %s\n%s\n[exit %d]\n' % (' '.join(args), text, code))
        return code, text

    if mode in ('selftest', 'check', 'verify-absent'):
        code, _ = call([mode])
        return code
    if mode != 'remove':
        out('Unknown mode')
        return 2
    code, text = call(['check'])
    state = parse_result(text).get('state')
    if code != 0 or state not in ('ARMED', 'DISARMED', 'ABSENT'):
        out('Check did not pass (state=%s). Nothing was touched.' % state)
        return 3
    if state == 'ABSENT':
        out('Entry is already absent. Nothing to remove.')
        return 0
    shown = entry_line(text)
    if shown is None:
        out('Check output did not name the entry. Nothing was touched.')
        return 3
    out('\nAbout to disarm and remove exactly this folder and its known files:\n  %s' % shown)
    typed = ask('Type the exact path above to proceed (anything else aborts): ').strip()
    if typed != shown:
        out('Path not confirmed. Nothing was touched.')
        return 2
    code, text = call(['remove', typed])
    if code == 0 and parse_result(text).get('state') == 'ABSENT':
        out('\nRemoved. Next (owner): do the knob restart, reconnect, then run: verify-absent')
    else:
        out('\nRemoval stopped (exit %d). Read the transcript above before any further step.' % code)
    return code


def main(argv=None, runner_factory=ssh_runner, ask=input):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('mode', choices=['selftest', 'check', 'remove', 'verify-absent'])
    parser.add_argument('--target', default=DEFAULT_TARGET, help='Jacinto SSH target (default %(default)s)')
    parser.add_argument('--transcript', type=Path, help='New file for the full session text; never overwritten')
    args = parser.parse_args(argv)
    if args.transcript and (args.transcript.exists() or args.transcript.is_symlink()):
        print('REFUSED: transcript file exists; nothing run')
        return 2
    log = []
    try:
        code = recover(args.mode, runner_factory(args.target), ask=ask, transcript=log)
    except (OSError, subprocess.SubprocessError) as error:
        print('SSH failed: %s. Nothing further attempted.' % error)
        code = 6
    if args.transcript:
        with args.transcript.open('x') as stream:
            stream.write(''.join(log))
    return code


if __name__ == '__main__':
    sys.exit(main())
