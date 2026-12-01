"""New fixed-namespace link reply only; host shared-object test, no target I/O."""
import ctypes as C
from pathlib import Path
import struct
import subprocess
import tempfile
import unittest

ROOT=Path(__file__).resolve().parent


class Reply(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp=tempfile.TemporaryDirectory(prefix='nbt-metadata-reply-')
        lib=Path(cls.temp.name)/'reply.so'
        subprocess.run(['cc','-std=c99','-O2','-Wall','-Wextra','-Werror','-fPIC','-shared',
                        '-I'+str(ROOT.parent/'lookup-reply-prototype'),str(ROOT/'metadata_reply.c'),'-o',str(lib)],check=True)
        cls.lib=C.CDLL(str(lib));cls.fn=cls.lib.nbt_metadata_reply
        cls.fn.argtypes=[C.c_uint32,C.c_void_p,C.c_size_t,C.POINTER(C.c_size_t)]
        cls.fn.restype=C.c_int

    @classmethod
    def tearDownClass(cls):cls.temp.cleanup()

    def test_exact_header_and_new_fixed_path_at_pid_edges(self):
        for pid in (2,123,2147483647):
            out=C.create_string_buffer(160);written=C.c_size_t(999)
            self.assertEqual(self.fn(pid,out,160,C.byref(written)),0)
            path=('/ramdisk/mm/.nbt-lookup-metadata.%d/dummy-body.bin'%pid).encode()+b'\0'
            expected=struct.pack('<IIBBHIHH',0,0,0,0,0,0,0,len(path))+path
            self.assertEqual(out.raw[:written.value],expected)

    def test_invalid_pid_and_capacity_preserve_output_and_length(self):
        for pid,capacity in ((0,160),(1,160),(2147483648,160),(0xffffffff,160),(123,0),(123,20)):
            out=C.create_string_buffer(b'x'*160,160);written=C.c_size_t(999)
            self.assertNotEqual(self.fn(pid,out,capacity,C.byref(written)),0)
            self.assertEqual(out.raw,b'x'*160);self.assertEqual(written.value,999)

    def test_null_outputs_refuse(self):
        out=C.create_string_buffer(160);written=C.c_size_t(999)
        self.assertNotEqual(self.fn(123,None,160,C.byref(written)),0)
        self.assertNotEqual(self.fn(123,out,160,None),0)


if __name__=='__main__':unittest.main()
