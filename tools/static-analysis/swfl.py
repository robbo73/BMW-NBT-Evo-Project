#!/usr/bin/env python3
"""Read-only walker for BMW SWFL flash containers (format as observed).

The container is a sequence of records, each with a 9-byte prefix:

    type (u8) | id (LE u16) | payload length (LE u32) | flags (LE u16)

followed by the payload. Observed types: 1 = container header (one record),
2 = file header text such as
``TargetPath=/fs/sda0/...;Name=HmiMain3D;Tag=FIL;CPU=Omap;``, and
4 = file data for the header with the same id. One header's data may be split
over several type-4 records (seen at 20,000,000 bytes each). A file larger
than that may also continue in a later header with the same TargetPath and
Name and ``Append=On``; its data is appended to the earlier file's.

The container is only read (memory-mapped); nothing in it is executed or
written out. Usage:

    python3 -I swfl.py list CONTAINER [REGEX]   # path, size, SHA-256, magic
"""
import hashlib
import mmap
import re
import struct
import sys

PREFIX = struct.Struct('<BHIH')


class FormatError(ValueError):
    pass


def walk(buf):
    """Yield (offset, type, id, length, flags) for every record; check coverage."""
    off, n = 0, len(buf)
    while off < n:
        if off + PREFIX.size > n:
            raise FormatError('truncated record prefix at %#x' % off)
        t, i, length, flags = PREFIX.unpack_from(buf, off)
        if off + PREFIX.size + length > n:
            raise FormatError('record at %#x overruns the container' % off)
        yield off, t, i, length, flags
        off += PREFIX.size + length


def parse_header(text):
    return dict(f.split('=', 1) for f in text.split(';') if '=' in f)


def files(buf):
    """Return files in container order as dicts.

    Each has path, name, cpu, header (fields), parts [(offset, length)] and
    size. ``Append=On`` headers extend the most recent file with the same
    TargetPath and Name.
    """
    headers, out, last = {}, [], {}
    for off, t, i, length, _ in walk(buf):
        start = off + PREFIX.size
        if t == 2:
            fields = parse_header(bytes(buf[start:start + length]).decode('latin1'))
            key = (fields.get('TargetPath', ''), fields.get('Name', ''))
            if fields.get('Append') == 'On':
                if key not in last:
                    raise FormatError('Append=On without an earlier %s%s' % key)
                headers[i] = last[key]
            else:
                f = {'path': key[0] + key[1], 'name': key[1], 'cpu': fields.get('CPU'),
                     'header': fields, 'parts': []}
                out.append(f)
                last[key] = headers[i] = f
        elif t == 4:
            if i not in headers:
                raise FormatError('data record id %d at %#x has no header' % (i, off))
            headers[i]['parts'].append((start, length))
    for f in out:
        f['size'] = sum(length for _, length in f['parts'])
    return out


def content(buf, f):
    """The file's bytes: its parts joined in order."""
    return b''.join(bytes(buf[s:s + length]) for s, length in f['parts'])


def sha256(buf, f):
    h = hashlib.sha256()
    for s, length in f['parts']:
        h.update(buf[s:s + length])
    return h.hexdigest()


def open_map(path):
    with open(path, 'rb') as source:
        return mmap.mmap(source.fileno(), 0, access=mmap.ACCESS_READ)


def main(argv):
    if len(argv) not in (2, 3) or argv[0] != 'list':
        raise SystemExit('usage: swfl.py list CONTAINER [REGEX]')
    rx = re.compile(argv[2]) if len(argv) == 3 else None
    with open_map(argv[1]) as buf:
        for f in files(buf):
            if rx and not rx.search(f['path']):
                continue
            prefix = bytearray()
            for offset, length in f['parts']:
                count = min(length, 4 - len(prefix))
                prefix.extend(buf[offset:offset + count])
                if len(prefix) == 4:
                    break
            print('%-10d %s %s %s %s' % (f['size'], sha256(buf, f), prefix.hex(), f['cpu'], f['path']))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
