#!/usr/bin/env python3
"""Assemble the exact Trial A rw/Plugins entry offline and emit a layout/hash manifest.

Host-only. Reads the four reviewed XML-only payload files, checks each one against
the hashes recorded in docs/2026-11-30-xml-only-ubuntu-review-results.md, and copies
them flat into a fresh directory tree:

    <output>/var/opt/hmi/data/rw/Plugins/NbtAadXmlOnlyCheck/<four files>
    <output>/TRIAL-A-LAYOUT.json      (outside the entry folder)
    <output>/SHA256SUMS               (outside the entry folder)

No network, SSH, vehicle access, compiler or BMW binary is used. Nothing is
repaired: any unexpected input stops the run before output is created. The
output must be outside the Git checkout, because the resource ZIPs stay out of Git.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import stat
import sys
import xml.etree.ElementTree as ET

sys.path.insert(0, str(Path(__file__).resolve().parent))
import manifest_scan_rule  # noqa: E402

ENTRY_NAME = 'NbtAadXmlOnlyCheck'
MANIFEST = ENTRY_NAME + '.manifest'
ROOT_PARTS = ('var', 'opt', 'hmi', 'data', 'rw', 'Plugins')
CAR_ENTRY = '/var/opt/hmi/data/rw/Plugins/' + ENTRY_NAME
# Recorded in docs/2026-11-30-xml-only-ubuntu-review-results.md (owner Ubuntu review).
PAYLOAD = {
    MANIFEST: (549, '0f593cb72de523538875df1b08237bb86a7de2da7ff9bab525663f1e2b0b2a0f'),
    'NbtAad.xml': (10951, '4a84717f83cee07e1f52cea95ddef932428e7c5470ee9227789dd045558d25e4'),
    'NbtAad_ALL_Texts.zip': (7487, '2b3ad02ec34cc476f53539070e5da7d9da4143ce75452e94499ad536532ad14b'),
    'NbtAad_ALL_Images.zip': (55671, '38539939b8cf14343176e765d82144447918e6f26298f813fa6597381537047c'),
}
DEFAULT_SOURCE = Path.home() / 'nbt-xml-only-review.v4kxtp03' / ENTRY_NAME
REPO = Path(__file__).resolve().parents[2]


class Refuse(Exception):
    pass


def require(condition, message):
    if not condition:
        raise Refuse(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def read_verified(folder):
    """Return {name: bytes} for exactly the four pinned files, or refuse."""
    require(folder.is_dir() and not folder.is_symlink(), 'Source must be a real directory: %s' % folder)
    names = sorted(os.listdir(folder))
    require(names == sorted(PAYLOAD), 'Source must hold exactly the four Trial A files, found %s' % names)
    files = {}
    for name in names:
        path = folder / name
        mode = os.lstat(path).st_mode
        require(stat.S_ISREG(mode), 'Source file is not a regular file (links refused): %s' % name)
        data = path.read_bytes()
        size, sha = PAYLOAD[name]
        require(len(data) == size, '%s is %d bytes, recorded %d' % (name, len(data), size))
        require(digest(data) == sha, '%s SHA-256 differs from the recorded review hash' % name)
        require(not data.startswith(b'\x7fELF'), '%s is an ELF; Trial A is library-free' % name)
        files[name] = data
    return files


def check_manifest(data):
    """Structural identity checks on the pinned manifest (not BMW schema acceptance)."""
    root = ET.fromstring(data)
    require(root.tag == 'plugin', 'Manifest root is not <plugin>')
    require(root.findtext('name') == ENTRY_NAME, 'Manifest name is not ' + ENTRY_NAME)
    require(root.findtext('file') == '{xmlOnly}', 'Manifest file marker is not {xmlOnly}')
    require(root.findtext('config/autoStart') == 'no', 'Manifest autoStart is not no')
    require(root.findtext('config/dependencies/pluginAppConnector/id') == '210', 'Connector id is not 210')
    params = root.find('config/parameters')
    wanted = {'DescFile': '{pluginDir}/NbtAad.xml', 'TextDBFile': '{pluginDir}/NbtAad_ALL_Texts.zip',
              'ImageDBFile': '{pluginDir}/NbtAad_ALL_Images.zip'}
    require(params is not None and {c.tag: c.text for c in params} == wanted,
            'Manifest resource parameters differ from the reviewed {pluginDir} set')


def assemble(source, output):
    output = Path(os.path.abspath(output))
    require(not output.exists() and not output.is_symlink(), 'Output already exists; nothing overwritten')
    require(REPO not in output.parents and output != REPO, 'Output must be outside the Git checkout')
    files = read_verified(Path(source))
    check_manifest(files[MANIFEST])
    plugins = output.joinpath(*ROOT_PARTS)
    entry = plugins / ENTRY_NAME
    entry.mkdir(parents=True)
    for name, data in sorted(files.items()):
        target = entry / name
        with open(target, 'xb') as stream:
            stream.write(data)
        os.chmod(target, 0o644)
    os.chmod(entry, 0o755)
    # Re-read what was written and re-run the scan model on the assembled tree.
    written = read_verified(entry)
    require(written == files, 'Assembled bytes differ from the verified source')
    scan = manifest_scan_rule.scan_root(str(plugins))
    require(scan == {ENTRY_NAME: [MANIFEST]}, 'Scan model does not select exactly one Trial A manifest: %s' % scan)
    rows = [{'path': CAR_ENTRY + '/' + name, 'bytes': PAYLOAD[name][0], 'sha256': PAYLOAD[name][1]}
            for name in sorted(PAYLOAD)]
    layout = {
        'format': 'nbt-trial-a-layout/1',
        'entry_directory': CAR_ENTRY,
        'scan_root_as_registered': '/var/opt/hmi/data/rw//Plugins',
        'files': rows,
        'directory_mode': '0755', 'file_mode': '0644',
        'scan_model_selection': {ENTRY_NAME: [MANIFEST]},
        'library_present': False,
        'source_hash_reference': 'docs/2026-11-30-xml-only-ubuntu-review-results.md',
        'evidence': '[P] local assembly and hashes only; BMW acceptance, discovery and recovery are not tested here',
        'vehicle_action_taken': False,
    }
    (output / 'TRIAL-A-LAYOUT.json').write_text(json.dumps(layout, indent=2) + '\n')
    sums = ''.join('%s  %s\n' % (PAYLOAD[n][1], '/'.join(ROOT_PARTS + (ENTRY_NAME, n))) for n in sorted(PAYLOAD))
    (output / 'SHA256SUMS').write_text(sums)
    return layout


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--source', type=Path, default=DEFAULT_SOURCE,
                        help='Folder holding the four reviewed files (default: %(default)s)')
    parser.add_argument('--output', type=Path, required=True, help='Fresh directory, outside the checkout')
    args = parser.parse_args(argv)
    try:
        layout = assemble(args.source, args.output)
    except (Refuse, OSError, ET.ParseError) as error:
        print('REFUSED:', error, file=sys.stderr)
        return 1
    print(json.dumps(layout, indent=2))
    print('Assembled:', Path(args.output).resolve())
    return 0


if __name__ == '__main__':
    sys.exit(main())
