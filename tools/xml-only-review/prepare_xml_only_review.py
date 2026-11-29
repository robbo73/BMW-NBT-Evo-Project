#!/usr/bin/env python3
"""Prepare a separate LOCAL XML-only review variant; no SSH or activation."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import tarfile
import tempfile
import xml.etree.ElementTree as ET
import zipfile

EXPECTED = {
    'nbt_aad_app.cpp': '1b3b8e343dcabea75036e2c473ccc71a51a2cbd240c84d5de5eb070e0accf853',
    'libNbtAad.so': 'a1e5bd912a24984bac48d420bb711beecce83d87ad6678f7c1c322e46881faf3',
    'nbt_aad_app_init_check.cpp': 'd742b624263cc16f30d7809d942e6ac1e5267466fa312db985977f9a3dc3c776',
    'libNbtAadInitCheck.so': '9cc395b60a97eea6b1d7ff9c1e58d98260bc90392bf1f6e466894e98b0d6329d',
    'NbtAad.manifest': 'cc09123717fea5c41698c1ff4c08b4cd5dde620fda1b3d00b0e8699a3c621af2',
    'NbtAad.xml': '4a84717f83cee07e1f52cea95ddef932428e7c5470ee9227789dd045558d25e4',
    'NbtAad_ALL_Texts.zip': '2b3ad02ec34cc476f53539070e5da7d9da4143ce75452e94499ad536532ad14b',
    'NbtAad_ALL_Images.zip': '38539939b8cf14343176e765d82144447918e6f26298f813fa6597381537047c',
}
NAME = 'NbtAadXmlOnlyCheck'
RESOURCES = ['NbtAad.xml', 'NbtAad_ALL_Texts.zip', 'NbtAad_ALL_Images.zip']


def require(condition, message):
    if not condition:
        raise ValueError(message)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('project', type=Path, help='Existing milestone-7 directory; read only')
    parser.add_argument('--output-parent', type=Path, default=Path.home())
    args = parser.parse_args()
    project = args.project.resolve(strict=True)
    parent = args.output_parent.resolve(strict=True)
    require(project.is_dir() and parent.is_dir(), 'Expected project/output directories')
    require(parent != project and project not in parent.parents,
            'Output must be outside the milestone-7 project')
    inputs = {}
    for name, expected in EXPECTED.items():
        path = project / 'rhmiapp' / name
        require(path.is_file() and path.stat().st_size <= 2000000,
                'Missing or oversized input: ' + name)
        data = path.read_bytes()
        require(hashlib.sha256(data).hexdigest() == expected, 'Input hash mismatch: ' + name)
        inputs[name] = data
    manifest = ET.fromstring(inputs['NbtAad.manifest'])
    require(manifest.tag == 'plugin' and manifest.findtext('type') == 'App', 'Unexpected manifest type')
    require(manifest.findtext('name') == 'NbtAad', 'Unexpected original name')
    require(manifest.findtext('file') == '{pluginDir}/NbtAad', 'Unexpected original library path')
    require(manifest.findtext('config/autoStart') == 'yes', 'Unexpected original autoStart')
    connector = manifest.find('config/dependencies/pluginAppConnector')
    require(connector is not None and connector.findtext('type') == 'Etch'
            and connector.findtext('id') == '210'
            and connector.findtext('asyncCallbacks') == 'yes', 'Unexpected connector')
    for key, name in [('DescFile', RESOURCES[0]), ('TextDBFile', RESOURCES[1]), ('ImageDBFile', RESOURCES[2])]:
        require(manifest.findtext('config/parameters/' + key) == '{pluginDir}/' + name,
                'Unexpected resource path: ' + key)
    require(ET.fromstring(inputs['NbtAad.xml']).tag == 'pluginApps', 'Unexpected description root')
    import io
    for name in RESOURCES[1:]:
        with zipfile.ZipFile(io.BytesIO(inputs[name])) as archive:
            require(archive.testzip() is None, 'ZIP integrity failure: ' + name)
    manifest.find('name').text = NAME
    manifest.find('file').text = '{xmlOnly}'
    manifest.find('config/autoStart').text = 'no'
    encoded = b'<?xml version="1.0" encoding="utf-8"?>\n' + ET.tostring(manifest, encoding='utf-8') + b'\n'
    checked = ET.fromstring(encoded)
    require(checked.findtext('file') == '{xmlOnly}' and checked.findtext('config/autoStart') == 'no',
            'Generated proposal validation failed')
    # All input validation completes before creating output. No source file is opened for writing.
    output = Path(tempfile.mkdtemp(prefix='nbt-xml-only-review.', dir=str(parent)))
    payload = output / NAME
    payload.mkdir()
    (payload / (NAME + '.manifest')).write_bytes(encoded)
    for name in RESOURCES:
        (payload / name).write_bytes(inputs[name])
    require(len(list(payload.iterdir())) == 4, 'Unexpected payload member count')
    records = []
    for path in sorted(payload.iterdir()):
        data = path.read_bytes()
        require(not data.startswith(b'\x7fELF') and '.so' not in path.name, 'ELF/library payload forbidden')
        records.append({'file': path.name, 'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest()})
    # Recheck retained source bytes; nothing is repaired or silently substituted.
    for name, expected in EXPECTED.items():
        require(hashlib.sha256((project / 'rhmiapp' / name).read_bytes()).hexdigest() == expected,
                'Original input changed during preparation: ' + name)
    facts = {'purpose': 'LOCAL OFFLINE REVIEW ONLY: XML-only native-host control proposal',
             'name': NAME, 'manifest_file_value': '{xmlOnly}', 'autoStart': 'no',
             'connector_type': 'Etch', 'connector_id': 210,
             'inputs': EXPECTED, 'payload': records,
             'new_ELF_or_shared_library': False, 'BMW_connection_performed': False,
             'milestone_source_changed': False, 'vehicle_XML_only_operation_verified': False,
             'native_schema_admission_or_lifecycle_verified': False, 'live_RPM_verified': False,
             'notes': ['Existing AA-labelled description/text/images are retained as a resource control; this is not an Android Auto implementation.',
                       'autoStart=no is a preparation default, not an activation plan or guarantee of inactivity if discovered.',
                       'The inherited UI/action IDs and connector 210 need collision/admission review before any exposure.',
                       'No CDS subscription, application callback or RPM query is added.',
                       'No resource-manager, promotion, restart or remote command is included.']}
    (output / 'REVIEW.json').write_text(json.dumps(facts, indent=2) + '\n')
    trace = Path(__file__).with_name('NATIVE-TRACE.json')
    shutil.copyfile(trace, output / trace.name)
    (output / 'REVIEW-NOTES.txt').write_text(
        'OFFLINE PROPOSAL ONLY. Do not copy into a vehicle plugin discovery root.\n'
        'The XML-only branch avoids our custom shared library but still uses HMI code.\n'
        'Native admission, resource parsing, app lifecycle and recovery remain untested.\n'
        'Full RPM and initialization-check sources/binaries/stages are unchanged.\n')
    files = sorted(p for p in output.rglob('*') if p.is_file())
    (output / 'SHA256SUMS').write_text(''.join(hashlib.sha256(p.read_bytes()).hexdigest()
        + '  ' + str(p.relative_to(output)) + '\n' for p in files))
    archive_path = Path(str(output) + '.tar.gz')
    with tarfile.open(archive_path, 'x:gz') as archive:
        for path in sorted(p for p in output.rglob('*') if p.is_file()):
            archive.add(path, arcname=str(Path(output.name) / path.relative_to(output)), recursive=False)
    print('Verified all eight input hashes, description XML and ZIP integrity.')
    print('Created local review variant:', payload)
    print('Four payload files; exact {xmlOnly} marker; autoStart=no; no ELF/shared library.')
    print('Original milestone-7 inputs unchanged; no BMW connection or activation.')
    print('SHA256:', hashlib.sha256(archive_path.read_bytes()).hexdigest())
    print('Review archive:', archive_path)


if __name__ == '__main__':
    try:
        main()
    except (ValueError, OSError, ET.ParseError, zipfile.BadZipFile) as error:
        raise SystemExit('STOP: ' + str(error))
