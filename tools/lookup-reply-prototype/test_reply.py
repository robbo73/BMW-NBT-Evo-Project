"""Host-only pure codec/policy tests. No QNX or vehicle operations."""
import ctypes as C
from pathlib import Path
import struct
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent


class Reply(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory(prefix='nbt-lookup-host-')
        so = Path(cls.temp.name) / 'reply.so'
        subprocess.run(['cc', '-std=gnu99', '-O2', '-Wall', '-Wextra', '-Werror',
                        '-fPIC', '-shared', str(ROOT / 'redirect_reply.c'),
                        '-o', str(so)], check=True)
        cls.lib = C.CDLL(str(so))
        cls.build = cls.lib.nbt_lookup_reply
        cls.build.argtypes = [C.c_uint32, C.c_void_p, C.c_size_t,
                              C.POINTER(C.c_size_t)]
        cls.build.restype = C.c_int
        cls.policy = cls.lib.nbt_lookup_policy
        cls.policy.argtypes = [C.c_uint, C.c_uint32, C.c_uint, C.c_uint,
                               C.c_uint, C.c_void_p, C.c_size_t]
        cls.policy.restype = C.c_int

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def fixture(self):
        return C.create_string_buffer(b'X' * 200, 200), C.c_size_t(999)

    def test_full_reply_matches_independent_wire_oracle(self):
        for pid in (1, 278582, 2147483647):
            with self.subTest(pid=pid):
                out, count = self.fixture()
                path = ('/ramdisk/mm/.nbt-lookup-redirect.%d/dummy-body.bin'
                        % pid).encode() + b'\0'
                expected = struct.pack('<IIBBHIHH', 0, 0, 0, 0, 0, 0, 0,
                                       len(path)) + path
                self.assertEqual(self.build(pid, out, len(expected),
                                             C.byref(count)), 0)
                self.assertEqual(count.value, len(expected))
                self.assertEqual(out.raw[:count.value], expected)
                self.assertEqual(out.raw[count.value:], b'X' * (200-count.value))

    def test_invalid_pid_preserves_output_and_length(self):
        for pid in (0, 2147483648, 4294967295):
            out, count = self.fixture()
            self.assertEqual(self.build(pid, out, 200, C.byref(count)), 2)
            self.assertEqual(out.raw, b'X' * 200)
            self.assertEqual(count.value, 999)

    def test_every_short_capacity_refuses_without_partial_reply(self):
        size = 20 + len(b'/ramdisk/mm/.nbt-lookup-redirect.1/dummy-body.bin\0')
        for cap in range(size):
            out, count = self.fixture()
            self.assertEqual(self.build(1, out, cap, C.byref(count)), 3)
            self.assertEqual(out.raw, b'X' * 200)
            self.assertEqual(count.value, 999)

    def test_null_outputs_refused(self):
        out, count = self.fixture()
        self.assertEqual(self.build(1, None, 200, C.byref(count)), 1)
        self.assertEqual(count.value, 999)
        self.assertEqual(self.build(1, out, 200, None), 1)
        self.assertEqual(out.raw, b'X' * 200)

    def test_only_reviewed_readonly_connect_forms_allowed(self):
        for subtype in (0, 1, 2):
            for flag in (0, 1):
                self.assertEqual(self.policy(subtype, flag, 0, 0, 0, b'\0', 1), 0)
        for subtype in (3, 4, 5, 6, 7, 8, 9, 65535, 4294967295):
            self.assertEqual(self.policy(subtype, 1, 0, 0, 0, b'\0', 1), 4)

    def test_every_unreviewed_flag_bit_refused(self):
        for bit in range(1, 32):
            for flag in (1 << bit, (1 << bit) | 1):
                self.assertEqual(self.policy(2, flag, 0, 0, 0, b'\0', 1), 5)

    def test_suffix_traversal_and_nonempty_path_refused(self):
        for path in (b'x\0', b'../x\0', b'/x\0', b'\0x', b''):
            self.assertEqual(self.policy(2, 1, 0, 0, 0, path, len(path)), 7)
        self.assertEqual(self.policy(2, 1, 0, 0, 0, b'x', 1), 7)
        self.assertEqual(self.policy(2, 1, 0, 0, 0, None, 1), 7)

    def test_extra_fields_and_all_eflag_values_refused(self):
        for field in range(3):
            for value in (1, 2, 4, 255, 65535):
                extras = [0, 0, 0]
                extras[field] = value
                self.assertEqual(self.policy(2, 1, *extras, b'\0', 1), 6)

    def test_declared_empty_path_size_is_required(self):
        for size in (0, 2, 65535, 2**32):
            self.assertEqual(self.policy(2, 1, 0, 0, 0, b'\0', size), 7)


if __name__ == '__main__':
    unittest.main()
