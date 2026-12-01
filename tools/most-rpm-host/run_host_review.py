#!/usr/bin/env python3
"""Verify sources and run host-only policy/model checks. No network or QNX SDK."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import shlex
import shutil
import subprocess
import sys
import tarfile
import tempfile

ROOT=Path(__file__).resolve().parent
SCENARIOS=('success','pending','timeout','no-server','bad-clock','stop-stuck',
           'cleanup-failed','wrong-session','refused','late-send')

def digest(raw):return hashlib.sha256(raw).hexdigest()

def verify():
    pins={}
    for line in (ROOT/'SHA256SUMS').read_text(encoding='ascii').splitlines():
        m=re.fullmatch(r'([0-9a-f]{64})  ([A-Za-z0-9_.-]+)',line)
        if not m:raise ValueError('Invalid source manifest record')
        sha,name=m.groups();p=ROOT/name
        if name in pins or p.is_symlink() or not p.is_file() or digest(p.read_bytes())!=sha:
            raise ValueError('Source hash/type mismatch: '+name)
        pins[name]=sha
    required={'README.md','DESIGN.md','LICENSE','PROVENANCE.json','rpm_policy.c',
              'rpm_policy.h','host_replay.c','test_policy.py','run_host_review.py'}
    if set(pins)!=required:raise ValueError('Incomplete or unexpected source set')
    return pins

def run(parent):
    pins=verify()
    for name in sorted(pins):print(name+': OK',flush=True)
    parent=parent.expanduser().resolve()
    if not parent.is_dir():raise ValueError('Output parent must be an existing local directory')
    out=Path(tempfile.mkdtemp(prefix='nbt-most-rpm-host-review.',dir=str(parent)))
    for name in pins:shutil.copyfile(ROOT/name,out/name)
    shutil.copyfile(ROOT/'SHA256SUMS',out/'SOURCE-SHA256SUMS')
    cc=shlex.split(os.environ.get('HOST_CC','cc'))
    if not cc:raise ValueError('HOST_CC is empty')
    version=subprocess.run(cc+['--version'],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,check=True)
    (out/'compiler-version.txt').write_bytes(version.stdout)
    host={'python':platform.python_version(),'system':platform.system(),'machine':platform.machine()}
    (out/'host-environment.json').write_text(json.dumps(host,indent=2)+'\n')
    tests=subprocess.run([sys.executable,'-B','-m','unittest','-v','test_policy'],
                         cwd=ROOT,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,check=False)
    (out/'host-tests.txt').write_bytes(tests.stdout)
    print(tests.stdout.decode('utf-8',errors='backslashreplace'),end='',flush=True)
    text=tests.stdout.decode('utf-8')
    if tests.returncode or not re.search(r'\nRan 32 tests in [0-9.]+s\n\nOK\n',text):
        raise RuntimeError('Host checks did not all pass; retain '+str(out))
    reports=[]
    with tempfile.TemporaryDirectory(prefix='nbt-most-replay-build-') as temporary:
        exe=Path(temporary)/'host_replay'
        subprocess.run(cc+['-std=c99','-O2','-Wall','-Wextra','-Werror',
                          str(ROOT/'rpm_policy.c'),str(ROOT/'host_replay.c'),'-o',str(exe)],check=True)
        for case in SCENARIOS:
            p=subprocess.run([str(exe),'--replay',case],stdout=subprocess.PIPE,stderr=subprocess.PIPE,check=True,timeout=5)
            if p.stderr:raise RuntimeError('Unexpected host replay stderr')
            row=json.loads(p.stdout)
            if (row['kind']!='synthetic_most_rpm_model' or row['native_execution'] or row['live_RPM_verified']
                    or row['producer_freshness_verified'] or not row['route_and_session_fixture_only']):
                raise ValueError('Replay scope marker changed')
            reports.append(row)
    (out/'replay.json').write_text(json.dumps(reports,indent=2)+'\n')
    review={'scope':'HOST ONLY: deterministic protocol/lifecycle fixture, not a native worker',
            'host_tests_passed':32,'skipped':0,'synthetic_replays':len(reports),
            'source_sha256':pins,'Linux_compiler':cc,'host':host,
            'DSI_or_BMW_library_loaded':False,'vehicle_or_network_connection':False,
            'ARM_QNX_build_or_execution':False,'OS_watchdog_or_real_callback_quiescence_verified':False,
            'route_session_and_device_mapping_verified_on_car':False,'live_RPM_verified':False}
    (out/'review.json').write_text(json.dumps(review,indent=2)+'\n')
    files=sorted(p for p in out.iterdir() if p.is_file())
    for p in files:
        if p.read_bytes().startswith(b'\x7fELF'):raise ValueError('Do not include host ELF in review archive')
    (out/'SHA256SUMS').write_text(''.join(digest(p.read_bytes())+'  '+p.name+'\n' for p in files))
    archive=out.with_name(out.name+'.tar.gz')
    with tarfile.open(archive,'w:gz') as bundle:bundle.add(out,arcname=out.name)
    print(digest(archive.read_bytes())+'  '+str(archive),flush=True)
    print('HOST ONLY: 32 checks and ten synthetic replays passed; no QNX/BMW operation.',flush=True)
    print('Review archive: '+str(archive),flush=True)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-parent',type=Path,default=Path.home(),help='existing local output parent (default: home)')
    args=parser.parse_args()
    try:run(args.output_parent)
    except (OSError,ValueError,RuntimeError,subprocess.SubprocessError) as error:
        print('STOP: '+str(error),file=sys.stderr);sys.exit(1)
