#!/usr/bin/env python3
"""Package the exact reviewed owner ELF locally; no build, ARM execution or network."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import tarfile
import capture_metadata_trial as C


def build(binary, destination):
    binary, destination = Path(binary), Path(destination)
    if binary.is_symlink() or not binary.is_file():
        raise ValueError('reviewed owner ELF must be an ordinary file')
    raw = binary.read_bytes()
    if len(raw) != C.SIZE or C.digest(raw) != C.SHA:
        raise ValueError('owner ELF differs from the reviewed metadata build')
    here = Path(__file__).resolve().parent
    repo = here.parent.parent
    gate = repo/'tools/lookup-metadata-trial/assess_metadata.py'
    audit_path = repo/'docs/evidence/2026-12-01-lookup-metadata-capacity-ubuntu-audit.json'
    audit = json.loads(audit_path.read_text())
    if (audit['target']['sha256'] != C.SHA or audit['target']['bytes'] != C.SIZE
            or C.digest(gate.read_bytes()) != audit['files']['tools/lookup-metadata-trial/assess_metadata.py']['sha256']
            or not audit['capacity_revision_2_QNX_build_verified']):
        raise ValueError('frozen gate/build audit mismatch')
    if destination.exists() or destination.is_symlink():
        raise ValueError('destination already exists; do not overwrite a frozen package')
    destination.mkdir(parents=True)
    root = destination/'nbt-lookup-metadata-auth-ready'
    (root/'bin').mkdir(parents=True)
    (root/'bin'/C.NAME).write_bytes(raw)
    (root/'bin'/C.NAME).chmod(0o600)  # ARM is data on the Chromebook; remote copy sets execute mode.
    for name in ('capture_metadata_trial.py', 'test_client.py', 'README.md'):
        shutil.copyfile(here/name, root/name)
    shutil.copyfile(gate, root/'assess_metadata.py')
    shutil.copyfile(repo/'tools/lookup-metadata-trial/test_assess_metadata.py', root/'test_assess_metadata.py')
    shutil.copyfile(audit_path, root/'audit.json')
    package = {
        'name': 'nbt-lookup-metadata-auth-ready', 'date': '2026-12-01',
        'client_revision': C.CLIENT_REVISION,
        'SSH_authentication': {'method': 'password', 'maximum_password_prompts': 1,
                               'connection_attempts': 1, 'multiplexing': False},
        'native_binary_and_assessor_unchanged_from_reviewed_revision_2': True,
        'scope': 'revision-2 normal-expiry inert dummy metadata trial only',
        'source_snapshot': audit['source_pins'],
        'build_audit_record': str(audit_path.relative_to(repo)),
        'review_commit': None,  # Local preparation; end-of-day Git update remains pending.
        'executable': {'file': 'bin/'+C.NAME, 'bytes': C.SIZE, 'sha256': C.SHA, 'RAM_path': C.TARGET},
        'gate_sha256': C.digest(gate.read_bytes()),
        'owner_archive': audit['archive'],
        'no_ARM_execution_or_vehicle_connection_during_packaging': True,
        'native_metadata_forwarding_verified': False,
        'live_CDS_or_RPM_verified': False,
        'github_update': 'kept local pending end-of-day consolidation',
    }
    (root/'PACKAGE.json').write_text(json.dumps(package, indent=2)+'\n')
    files = sorted(p for p in root.rglob('*') if p.is_file())
    (root/'SHA256SUMS').write_text(''.join(C.digest(p.read_bytes())+'  '+str(p.relative_to(root))+'\n' for p in files))
    archive = destination/'nbt-lookup-metadata-auth-ready.tar.gz'
    with tarfile.open(archive, 'w:gz') as bundle:
        for path in [root]+sorted(root.rglob('*')):
            info = bundle.gettarinfo(str(path), str(path.relative_to(destination)))
            info.uid = info.gid = 0
            info.uname = info.gname = ''
            info.mode = 0o755 if path.is_dir() else 0o644
            if path.is_file():
                with path.open('rb') as stream:
                    bundle.addfile(info, stream)
            else:
                bundle.addfile(info)
    sha = hashlib.sha256(archive.read_bytes()).hexdigest()
    (destination/(archive.name+'.sha256')).write_text(sha+'  '+archive.name+'\n')
    print(sha+'  '+str(archive))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('reviewed_owner_elf')
    parser.add_argument('new_destination')
    args = parser.parse_args()
    build(args.reviewed_owner_elf, args.new_destination)
