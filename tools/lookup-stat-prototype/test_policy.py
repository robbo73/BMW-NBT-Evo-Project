"""Pure byte/field policy tests. No SDK emulation, network, ARM or QNX execution."""
import ctypes as C
import os
from pathlib import Path
import random
import shlex
import struct
import subprocess
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
EXAMPLE = struct.pack('<HHI', 0x104, 8, 0)


class Policy(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory(prefix='nbt-stat-host-')
        library = Path(cls.temp.name)/'stat_policy.so'
        subprocess.run(shlex.split(os.environ.get('HOST_CC', 'cc'))+[
            '-std=c99', '-O2', '-Wall', '-Wextra', '-Werror', '-fPIC', '-shared',
            str(HERE/'stat_policy.c'), '-o', str(library)], check=True)
        cls.lib = C.CDLL(str(library))
        cls.fn = cls.lib.nbt_stat_policy
        cls.fn.argtypes = [C.c_uint, C.c_uint32, C.c_uint, C.c_uint, C.c_size_t,
                           C.c_void_p, C.c_size_t, C.c_void_p, C.c_size_t]
        cls.fn.restype = C.c_int

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def call(self, subtype=1, flags=0x880, eflag=0, extra_type=0, extra_length=8,
             path=b'\0', path_length=None, operation=EXAMPLE, operation_length=None):
        p = C.create_string_buffer(path) if path is not None else None
        o = C.create_string_buffer(operation) if operation is not None else None
        pn = len(path) if path_length is None and path is not None else path_length or 0
        on = len(operation) if operation_length is None and operation is not None else operation_length or 0
        before = (p.raw if p else None, o.raw if o else None)
        rc = self.fn(subtype, flags, eflag, extra_type, extra_length, p, pn, o, on)
        self.assertEqual(before, (p.raw if p else None, o.raw if o else None))
        return rc

    def test_exact_independent_little_endian_example_accepts(self):
        self.assertEqual(EXAMPLE, b'\x04\x01\x08\x00\x00\x00\x00\x00')
        self.assertEqual(self.call(), 0)

    def test_all_other_subtypes_refuse(self):
        for subtype in list(range(32))+[65535, 0xffffffff]:
            if subtype != 1:
                self.assertNotEqual(self.call(subtype=subtype), 0)

    def test_flags_are_exact_not_a_readonly_bitmask(self):
        for flags in (0, 1, 2, 3, 0x80, 0x800, 0x881, 0x882, 0x980, 0xffffffff):
            self.assertNotEqual(self.call(flags=flags), 0)
        for bit in range(32):
            self.assertNotEqual(self.call(flags=0x880 ^ (1 << bit)), 0)

    def test_nonzero_eflag_and_extra_type_refuse(self):
        for value in (1, 2, 4, 255, 65535, 0xffffffff):
            self.assertNotEqual(self.call(eflag=value), 0)
            self.assertNotEqual(self.call(extra_type=value), 0)

    def test_extra_and_tail_lengths_must_each_be_eight(self):
        for length in (0, 1, 7, 9, 16, 65535, C.c_size_t(-1).value):
            self.assertNotEqual(self.call(extra_length=length), 0)
            self.assertNotEqual(self.call(operation_length=length), 0)

    def test_no_suffix_traversal_or_embedded_path_data(self):
        for path in (b'', b'.\0', b'..\0', b'/\0', b'file\0', b'\0hidden', b'\xff', b'x'):
            self.assertNotEqual(self.call(path=path), 0)

    def test_null_inputs_refuse(self):
        self.assertNotEqual(self.call(path=None), 0)
        self.assertNotEqual(self.call(operation=None), 0)

    def test_all_single_byte_substitutions_refuse(self):
        for index, original in enumerate(EXAMPLE):
            for value in range(256):
                if value != original:
                    changed = EXAMPLE[:index]+bytes([value])+EXAMPLE[index+1:]
                    self.assertNotEqual(self.call(operation=changed), 0)

    def test_chmod_chown_devctl_and_other_messages_refuse(self):
        for kind in (0x100, 0x101, 0x102, 0x106, 0x10a, 0x10b, 0x10c, 0xffff):
            self.assertNotEqual(self.call(operation=struct.pack('<HHI', kind, 8, 0)), 0)

    def test_chain_bit_wrong_size_and_second_operation_refuse(self):
        for tail in (struct.pack('<HHI', 0x104, 0x8008, 0),
                     struct.pack('<HHI', 0x104, 0, 0),
                     EXAMPLE+struct.pack('<HHI', 0x10a, 8, 0)):
            self.assertNotEqual(self.call(operation=tail), 0)

    def test_random_tail_oracle_accepts_only_the_exact_eight_bytes(self):
        rng = random.Random(20261130)
        for _ in range(2000):
            tail = bytes(rng.randrange(256) for _ in range(rng.randrange(17)))
            self.assertEqual(self.call(operation=tail) == 0, tail == EXAMPLE)

    def test_misaligned_tail_is_read_bytewise(self):
        raw = C.create_string_buffer(b'x'+EXAMPLE)
        path = C.create_string_buffer(b'\0')
        self.assertEqual(self.fn(1, 0x880, 0, 0, 8, path, 1, C.byref(raw, 1), 8), 0)


if __name__ == '__main__':
    unittest.main(verbosity=2)
