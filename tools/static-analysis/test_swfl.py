"""Synthetic tests for swfl.py. Containers are built here; no firmware is used.

Run: python3 -I -m unittest discover -s tools/static-analysis -v
"""
from contextlib import redirect_stdout
import hashlib
import io
import os
import struct
import tempfile
import unittest

import swfl


def rec(t, i, payload, flags=1):
    return struct.pack('<BHIH', t, i, len(payload), flags) + payload


def hdr(i, path, name, extra='', cpu='Omap', flags=1):
    text = 'TargetPath=%s;Name=%s;Tag=FIL;%sCPU=%s;' % (path, name, extra, cpu)
    return rec(2, i, text.encode(), flags)


def container(*records):
    return rec(1, 1, b'\x01') + b''.join(records)


class Walk(unittest.TestCase):

    def test_records_cover_the_whole_buffer(self):
        buf = container(hdr(20, '/a/', 'x'), rec(4, 20, b'abc'))
        got = [(t, i, n) for _, t, i, n, _ in swfl.walk(buf)]
        self.assertEqual(got, [(1, 1, 1), (2, 20, len(b'TargetPath=/a/;Name=x;Tag=FIL;CPU=Omap;')), (4, 20, 3)])

    def test_overrun_is_refused(self):
        buf = container(hdr(20, '/a/', 'x')) + struct.pack('<BHIH', 4, 20, 99, 1) + b'short'
        with self.assertRaises(swfl.FormatError):
            list(swfl.walk(buf))

    def test_truncated_prefix_is_refused(self):
        with self.assertRaises(swfl.FormatError):
            list(swfl.walk(container() + b'\x04\x14\x00'))

    def test_header_fields(self):
        self.assertEqual(swfl.parse_header('TargetPath=/p/;Name=n;Append=On;CPU=Omap;'),
                         {'TargetPath': '/p/', 'Name': 'n', 'Append': 'On', 'CPU': 'Omap'})


class Files(unittest.TestCase):

    def test_single_file(self):
        buf = container(hdr(20, '/a/', 'x'), rec(4, 20, b'hello'))
        [f] = swfl.files(buf)
        self.assertEqual((f['path'], f['size'], f['cpu']), ('/a/x', 5, 'Omap'))
        self.assertEqual(swfl.content(buf, f), b'hello')
        self.assertEqual(swfl.sha256(buf, f), hashlib.sha256(b'hello').hexdigest())

    def test_data_split_over_records_and_append_header(self):
        buf = container(
            hdr(20, '/bin/', 'big'), rec(4, 20, b'AAAA'),
            hdr(21, '/bin/zipped/', 'big'), rec(4, 21, b'zz'),
            hdr(22, '/bin/', 'big', 'Append=On;', flags=2), rec(4, 22, b'BBBB'), rec(4, 22, b'CC', flags=2),
            hdr(23, '/lib/', 'small'), rec(4, 23, b'x'))
        fs = swfl.files(buf)
        self.assertEqual([f['path'] for f in fs], ['/bin/big', '/bin/zipped/big', '/lib/small'])
        self.assertEqual(swfl.content(buf, fs[0]), b'AAAABBBBCC')
        self.assertEqual(fs[0]['size'], 10)
        self.assertEqual(swfl.sha256(buf, fs[0]), hashlib.sha256(b'AAAABBBBCC').hexdigest())
        self.assertEqual(swfl.content(buf, fs[1]), b'zz')

    def test_append_without_earlier_file_is_refused(self):
        buf = container(hdr(22, '/bin/', 'big', 'Append=On;'), rec(4, 22, b'x'))
        with self.assertRaises(swfl.FormatError):
            swfl.files(buf)

    def test_data_without_header_is_refused(self):
        with self.assertRaises(swfl.FormatError):
            swfl.files(container(rec(4, 30, b'x')))

    def test_empty_file(self):
        [f] = swfl.files(container(hdr(20, '/a/', 'empty')))
        self.assertEqual((f['size'], swfl.content(container(), f)), (0, b''))

    def test_cli_lists_from_a_mapped_file(self):
        buf = container(hdr(20, '/a/', 'x'), rec(4, 20, b'\x7fELFdata'))
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, 'c.bin')
            with open(p, 'wb') as fh:
                fh.write(buf)
            m = swfl.open_map(p)
            [f] = swfl.files(m)
            self.assertEqual(swfl.content(m, f), b'\x7fELFdata')
            m.close()

    def test_cli_prefix_uses_only_file_bytes_across_parts(self):
        buf = container(
            hdr(20, '/a/', 'short'), rec(4, 20, b'AB'),
            hdr(21, '/a/', 'split'), rec(4, 21, b'CD'), rec(4, 21, b'EFG'))
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, 'container.bin')
            with open(path, 'wb') as fh:
                fh.write(buf)
            output = io.StringIO()
            with redirect_stdout(output):
                swfl.main(['list', path])
        self.assertEqual([line.split()[2] for line in output.getvalue().splitlines()],
                         ['4142', '43444546'])


if __name__ == '__main__':
    unittest.main()
