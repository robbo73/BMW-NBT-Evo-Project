"""Actual callback/SDK sources with fixture types; no QNX IPC or ABI emulation."""
import ctypes as C
import errno
import os
from pathlib import Path
import struct
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent
PROTOTYPE = ROOT.parent / 'lookup-reply-prototype'


class Callbacks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory(prefix='nbt-lookup-callbacks-')
        lib = Path(cls.temp.name) / 'callbacks.so'
        subprocess.run(['cc', '-std=gnu99', '-O2', '-Wall', '-Wextra', '-Werror',
                        '-fPIC', '-shared', '-I', str(ROOT / 'test_support/include'),
                        '-I', str(PROTOTYPE), str(ROOT / 'test_support/callback_probe.c'),
                        str(PROTOTYPE / 'sdk_contract.c'), str(PROTOTYPE / 'redirect_reply.c'),
                        '-o', str(lib)], check=True)
        cls.lib = C.CDLL(str(lib))
        cls.call = cls.lib.probe_callback
        cls.call.argtypes = [C.c_char_p, C.c_int, C.c_void_p, C.POINTER(C.c_longlong)]
        cls.call.restype = C.c_int
        cls.file = Path(cls.temp.name) / 'backing'

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def setUp(self):
        if self.file.exists():
            self.file.chmod(0o600)
        self.file.write_bytes(bytes((i*37+11) % 256 for i in range(586)))
        self.file.chmod(0o444)

    def probe(self, variant):
        out = C.create_string_buffer(160)
        values = (C.c_longlong * 5)()
        saved = os.dup(1)
        try:
            with tempfile.TemporaryFile() as log:
                os.dup2(log.fileno(), 1)
                try:
                    rc = self.call(str(self.file).encode(), variant, out, values)
                finally:
                    os.dup2(saved, 1)
                log.seek(0)
                self.last_log = log.read().decode()
        finally:
            os.close(saved)
        return rc, list(values), out.raw

    def test_valid_callback_returns_exact_header_status_and_iov(self):
        rc, values, data = self.probe(0)
        path = b'/ramdisk/mm/.nbt-lookup-redirect.123/dummy-body.bin\0'
        packet = struct.pack('<IIBBHIHH', 0, 0, 0, 0, 0, 0, 0, len(path)) + path
        self.assertEqual(rc, -1)
        self.assertEqual(values, [1, 0, 0x80010000, len(packet), 1])
        self.assertEqual(data[:len(packet)], packet)
        self.assertIn('LOOKUP redirect subtype=2 flags=1 msglen=41 srcmsglen=41', self.last_log)

    def test_each_received_byte_bound_is_enforced(self):
        for variant in (1, 2, 3, 17):
            rc, values, _ = self.probe(variant)
            self.assertEqual(rc, errno.EACCES)
            self.assertEqual(values[:3], [0, 1, 17])
            self.assertIn('LOOKUP refused', self.last_log)

    def test_bad_context_does_not_change_reply_or_counters(self):
        for variant in (4, 5, 6, 7):
            rc, values, _ = self.probe(variant)
            self.assertEqual(rc, errno.EINVAL)
            self.assertEqual(values, [0, 0, 17, 0, 0])

    def test_actual_sdk_extractor_and_policy_refuse_malformed_requests(self):
        for variant in range(8, 15):
            rc, values, _ = self.probe(variant)
            self.assertEqual(rc, errno.EACCES)
            self.assertEqual(values[:3], [0, 1, 17])

    def test_request_limit_cannot_create_a_reply(self):
        rc, values, _ = self.probe(15)
        self.assertEqual(rc, errno.EACCES)
        self.assertEqual(values, [32, 1, 17, 0, 0])

    def test_changed_file_identity_or_mode_refuses_redirect(self):
        self.assertEqual(self.probe(16)[0], errno.EACCES)
        self.file.chmod(0o600)
        self.assertEqual(self.probe(0)[0], errno.EACCES)

    def test_wrong_file_length_refuses_redirect(self):
        self.file.chmod(0o600)
        self.file.write_bytes(b'x')
        self.file.chmod(0o444)
        self.assertEqual(self.probe(0)[0], errno.EACCES)

    def test_reviewed_combined_request_forms_use_same_guarded_reply(self):
        for variant in (18, 19):
            rc, values, _ = self.probe(variant)
            self.assertEqual(rc, -1)
            self.assertEqual(values[:3], [1, 0, 0x80010000])


if __name__ == '__main__':
    unittest.main()
