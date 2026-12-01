#!/usr/bin/env python3
"""Run Linux-only callback/containment tests; no QNX/DSI/BMW operation."""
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
SOURCES=frozenset(('README.md','DESIGN.md','PROVENANCE.json','LICENSE',
    'worker_host.h','worker_host.c','host_fixture.c','rpm_policy.c','rpm_policy.h',
    'test_worker.py','review_host.py'))
def sha(raw): return hashlib.sha256(raw).hexdigest()
def verify():
    manifest=ROOT/'SHA256SUMS'; pins={}
    if manifest.is_symlink() or not manifest.is_file(): raise ValueError('Missing/linked source manifest')
    for line in manifest.read_text(encoding='ascii').splitlines():
        match=re.fullmatch(r'([0-9a-f]{64})  ([A-Za-z0-9_.-]+)',line)
        if not match: raise ValueError('Invalid manifest record')
        digest,name=match.groups(); path=ROOT/name
        if (name in pins or name not in SOURCES or path.is_symlink() or not path.is_file()
                or sha(path.read_bytes())!=digest): raise ValueError('Source hash/type mismatch: '+name)
        pins[name]=digest
    if set(pins)!=SOURCES: raise ValueError('Incomplete source set')
    prior=json.loads((ROOT/'PROVENANCE.json').read_text())['prior_model']['unchanged_files']
    for name,digest in prior.items():
        if pins.get(name)!=digest: raise ValueError('Prior model pin changed: '+name)
    return pins

def run(parent):
    pins=verify()
    if platform.system()!='Linux': raise ValueError('This fixture requires Linux')
    for name in sorted(pins): print(name+': OK',flush=True)
    parent=parent.expanduser().resolve()
    if not parent.is_dir(): raise ValueError('Output parent must exist')
    out=Path(tempfile.mkdtemp(prefix='nbt-most-worker-host-review.',dir=str(parent)))
    print('Review directory: '+str(out),flush=True)
    for name in pins: shutil.copyfile(ROOT/name,out/name)
    shutil.copyfile(ROOT/'SHA256SUMS',out/'SOURCE-SHA256SUMS')
    cc=shlex.split(os.environ.get('HOST_CC','cc'))
    if not cc: raise ValueError('HOST_CC is empty')
    result=subprocess.run(cc+['--version'],capture_output=True,check=True,timeout=15)
    (out/'compiler-version.txt').write_bytes(result.stdout+result.stderr)
    host={'python':platform.python_version(),'system':platform.system(),'machine':platform.machine()}
    (out/'host-environment.json').write_text(json.dumps(host,indent=2)+'\n')
    tests=subprocess.run([sys.executable,'-B','-m','unittest','-v','test_worker'],cwd=ROOT,
        stdout=subprocess.PIPE,stderr=subprocess.STDOUT,check=False,timeout=60)
    (out/'host-tests.txt').write_bytes(tests.stdout)
    text=tests.stdout.decode('utf-8',errors='backslashreplace'); print(text,end='',flush=True)
    if (tests.returncode or 'skipped' in text
            or not re.search(r'\nRan 26 tests in [0-9.]+s\n\nOK\n',text)):
        raise RuntimeError('Host checks did not all pass; preserve '+str(out))
    rows=[]
    with tempfile.TemporaryDirectory(prefix='nbt-worker-host-build-') as temporary:
        exe=Path(temporary)/'host_fixture'
        subprocess.run(cc+['-std=c99','-O2','-Wall','-Wextra','-Werror','-pthread',
            str(ROOT/'worker_host.c'),str(ROOT/'host_fixture.c'),str(ROOT/'rpm_policy.c'),
            '-lrt','-o',str(exe)],check=True,timeout=30)
        for name,expected in (('good',0),('queue-full',1),('stuck',1)):
            result=subprocess.run([str(exe),'--scenario',name],capture_output=True,timeout=3)
            row=json.loads(result.stdout)
            if (result.returncode!=expected or result.stderr or row.get('kind')!='host_worker_fixture'
                    or row.get('native_execution') is not False or row.get('live_RPM_verified') is not False
                    or row.get('synthetic_packet') is not True
                    or row.get('fixture_complete') is not (expected==0)):
                raise ValueError('Host fixture status/scope mismatch: '+name)
            rows.append({'process_exit':result.returncode,'fixture':row})
    (out/'fixture-results.json').write_text(json.dumps(rows,indent=2)+'\n')
    if verify()!=pins: raise ValueError('Source changed during host review')
    for name,digest in pins.items():
        if sha((out/name).read_bytes())!=digest: raise ValueError('Copied source changed: '+name)
    review={'kind':'Linux_host_queue_and_containment_review','host':host,
        'source_sha256':pins,'host_tests_passed':26,'skipped':0,'fixture_results':3,
        'actual_Linux_threads_processes_and_kernel_timers_exercised':True,
        'namespace_or_root_or_proc_access_required':False,
        'QNX_build_or_execution':False,'DSI_or_BMW_library_loaded':False,
        'vehicle_or_network_connection':False,'packet_and_route_metadata_synthetic':True,
        'private_DSI_ABI_or_native_callback_quiescence_verified':False,
        'producer_freshness_verified':False,'live_RPM_verified':False}
    (out/'review.json').write_text(json.dumps(review,indent=2)+'\n')
    files=sorted(out.iterdir())
    for path in files:
        if path.is_symlink() or not path.is_file() or path.read_bytes().startswith(b'\x7fELF'):
            raise ValueError('Unexpected link/directory/ELF in review')
    (out/'SHA256SUMS').write_text(''.join(sha(p.read_bytes())+'  '+p.name+'\n' for p in files))
    archive=out.with_name(out.name+'.tar.gz')
    if archive.exists() or archive.is_symlink(): raise ValueError('Archive exists; preserve it')
    with tarfile.open(archive,'w:gz') as bundle: bundle.add(out,arcname=out.name)
    print(sha(archive.read_bytes())+'  '+str(archive),flush=True)
    print('HOST ONLY: 26 checks and three synthetic-packet process fixtures passed; no QNX/BMW operation.',flush=True)
    print('Review archive: '+str(archive),flush=True)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check-local',action='store_true')
    parser.add_argument('--output-parent',type=Path,default=Path.home())
    args=parser.parse_args()
    try:
        if args.check_local:
            verify(); print('All eleven source pins verified. No tests or child fixture run.')
        else: run(args.output_parent)
    except (OSError,ValueError,RuntimeError,subprocess.SubprocessError) as error:
        print('STOP: '+str(error),file=sys.stderr); sys.exit(1)
