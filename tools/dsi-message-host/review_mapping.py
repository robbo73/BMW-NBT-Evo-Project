#!/usr/bin/env python3
"""Host-only copied-message decoder review; no DSI/QNX/BMW operation."""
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
NAMES=frozenset(('README.md','DESIGN.md','PROVENANCE.json','LICENSE','dsi_message.h',
                 'dsi_message.c','test_mapping.py','review_mapping.py'))
def sha(b): return hashlib.sha256(b).hexdigest()
def verify():
    manifest=ROOT/'SHA256SUMS'; pins={}
    if manifest.is_symlink() or not manifest.is_file(): raise ValueError('Missing/linked manifest')
    for line in manifest.read_text(encoding='ascii').splitlines():
        m=re.fullmatch(r'([0-9a-f]{64})  ([A-Za-z0-9_.-]+)',line)
        if not m: raise ValueError('Malformed manifest')
        digest,name=m.groups(); p=ROOT/name
        if name in pins or name not in NAMES or p.is_symlink() or not p.is_file() or sha(p.read_bytes())!=digest:
            raise ValueError('Source hash/type mismatch: '+name)
        pins[name]=digest
    if set(pins)!=NAMES: raise ValueError('Unexpected/incomplete source set')
    return pins
def run(parent):
    pins=verify()
    if platform.system()!='Linux': raise ValueError('Use the Ubuntu/Linux host')
    for name in sorted(pins): print(name+': OK',flush=True)
    parent=parent.expanduser().resolve()
    if not parent.is_dir(): raise ValueError('Output parent must exist')
    out=Path(tempfile.mkdtemp(prefix='nbt-dsi-message-host-review.',dir=str(parent)))
    print('Review directory: '+str(out),flush=True)
    for name in pins: shutil.copyfile(ROOT/name,out/name)
    shutil.copyfile(ROOT/'SHA256SUMS',out/'SOURCE-SHA256SUMS')
    cc=shlex.split(os.environ.get('HOST_CC','cc'))
    if not cc: raise ValueError('HOST_CC is empty')
    compiler=subprocess.run(cc+['--version'],capture_output=True,check=True,timeout=15)
    (out/'compiler-version.txt').write_bytes(compiler.stdout+compiler.stderr)
    host={'python':platform.python_version(),'system':platform.system(),'machine':platform.machine()}
    (out/'host-environment.json').write_text(json.dumps(host,indent=2)+'\n')
    result=subprocess.run([sys.executable,'-B','-m','unittest','-v','test_mapping'],cwd=ROOT,
        stdout=subprocess.PIPE,stderr=subprocess.STDOUT,check=False,timeout=60)
    (out/'host-tests.txt').write_bytes(result.stdout)
    text=result.stdout.decode('utf-8',errors='backslashreplace'); print(text,end='',flush=True)
    if result.returncode or 'skipped' in text or not re.search(r'\nRan 21 tests in [0-9.]+s\n\nOK\n',text):
        raise RuntimeError('Host checks failed; preserve '+str(out))
    import test_mapping
    with tempfile.TemporaryDirectory(prefix='nbt-dsi-map-build-') as temporary:
        library=Path(temporary)/'mapping.so'
        test_mapping.build(library)
        lib=test_mapping.load(library)
        fixtures=test_mapping.fixtures(lib)
        for row in fixtures:
            for field in ('request_cookie_echo_verified','producer_freshness_verified',
                          'old_live_model_bridge_available','native_execution','live_RPM_verified'):
                if row[field] is not False: raise ValueError('Fixture scope changed')
    (out/'mapping-fixtures.json').write_text(json.dumps(fixtures,indent=2)+'\n')
    if verify()!=pins: raise ValueError('Sources changed during review')
    for name,digest in pins.items():
        if sha((out/name).read_bytes())!=digest: raise ValueError('Copied source changed')
    review={'kind':'host_only_copied_DSI_message_mapping','source_sha256':pins,'host':host,
        'host_tests_passed':21,'skipped':0,'synthetic_mapping_fixtures':len(fixtures),
        'alignment_aware_body_prefix_bytes':32,'QNX_build_or_execution':False,
        'DSI_or_BMW_library_loaded':False,'vehicle_or_network_connection':False,
        'native_MOST_schema_verified':False,'request_cookie_echo_verified':False,
        'old_live_model_bridge_available':False,'live_RPM_verified':False}
    (out/'review.json').write_text(json.dumps(review,indent=2)+'\n')
    files=sorted(out.iterdir())
    for p in files:
        if p.is_symlink() or not p.is_file() or p.read_bytes().startswith(b'\x7fELF'):
            raise ValueError('Unexpected link/directory/ELF in review')
    (out/'SHA256SUMS').write_text(''.join(sha(p.read_bytes())+'  '+p.name+'\n' for p in files))
    archive=out.with_name(out.name+'.tar.gz')
    if archive.exists() or archive.is_symlink(): raise ValueError('Archive already exists')
    with tarfile.open(archive,'w:gz') as bundle: bundle.add(out,arcname=out.name)
    print(sha(archive.read_bytes())+'  '+str(archive),flush=True)
    print('HOST ONLY: 21 checks and four synthetic mapping fixtures passed; no QNX/BMW operation.',flush=True)
    print('Review archive: '+str(archive),flush=True)
if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check-local',action='store_true')
    parser.add_argument('--output-parent',type=Path,default=Path.home())
    args=parser.parse_args()
    try:
        if args.check_local: verify(); print('All eight source pins verified. No compilation or tests performed.')
        else: run(args.output_parent)
    except (OSError,ValueError,RuntimeError,subprocess.SubprocessError) as error:
        if isinstance(error,subprocess.CalledProcessError) and error.stderr:
            print(error.stderr.decode('utf-8',errors='backslashreplace'),file=sys.stderr)
        print('STOP: '+str(error),file=sys.stderr); sys.exit(1)
