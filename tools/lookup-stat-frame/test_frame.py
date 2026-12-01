"""Synthetic complete messages only. No QNX dispatch emulation or network."""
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
PROTOTYPE = HERE.parent/'lookup-stat-prototype'
# Independent wire-format fixture using captured SDK field order and libc values.
HEADER = struct.pack('<HHIHHIIIIHHHHBBH', 0x100, 1, 0, 2048, 16,
                     0x11223344, 0x55667788, 0x880, 0, 0x40, 0, 0, 1, 0, 0, 8)
GOLDEN = HEADER+b'\0'+bytes(range(0xa1,0xa8))+struct.pack('<HHI',0x104,8,0)
assert len(HEADER)==40 and len(GOLDEN)==56


class Frame(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory(prefix='nbt-stat-frame-host-')
        library = Path(cls.temp.name)/'frame.so'
        subprocess.run(shlex.split(os.environ.get('HOST_CC','cc'))+[
            '-std=c99','-O2','-Wall','-Wextra','-Werror','-fPIC','-shared',
            '-I'+str(PROTOTYPE), str(HERE/'stat_frame.c'),
            str(PROTOTYPE/'stat_policy.c'),'-o',str(library)],check=True)
        cls.lib = C.CDLL(str(library))
        cls.fn = cls.lib.nbt_stat_frame_policy
        cls.fn.argtypes = [C.c_void_p,C.c_size_t,C.c_size_t]
        cls.fn.restype = C.c_int
        cls.context = cls.lib.nbt_stat_frame_context
        cls.context.argtypes = [C.c_void_p,C.c_void_p,C.c_int,C.c_int,C.c_size_t]
        cls.context.restype = C.c_int

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def call(self, raw=GOLDEN, received=None, capacity=2048):
        if received is None:
            received = len(raw) if raw is not None else 0
        memory = None
        if raw is not None:
            memory = C.create_string_buffer(max(len(raw),min(capacity,4096),1))
            C.memmove(memory,raw,len(raw))
        before = memory.raw if memory is not None else None
        rc = self.fn(memory,received,capacity)
        self.assertEqual(before,memory.raw if memory is not None else None)
        return rc

    @staticmethod
    def change(offset, value, fmt):
        packet = bytearray(GOLDEN)
        struct.pack_into(fmt,packet,offset,value)
        return bytes(packet)

    def test_independent_complete_profile_accepts(self):
        self.assertEqual(self.call(),0)

    def test_observed_native_frame_at_2056_capacity_accepts(self):
        # Exact first request in the rejected 1 December vehicle capture.
        observed = bytes.fromhex('0001010000000000b8090f000000000000000000800800000000000040000000000001000000080000000000000000000401080000000000')
        self.assertEqual(len(observed), 56)
        self.assertEqual(self.call(observed, capacity=2056), 0)
        self.assertEqual(self.call(observed, capacity=2057), 7)
        for size in range(56):
            self.assertEqual(self.call(observed[:size], capacity=2056), 7)
        for extra in (b'x', struct.pack('<HHI', 0x10a, 8, 0)):
            self.assertEqual(self.call(observed+extra, capacity=2056), 7)

    def test_2056_capacity_does_not_bypass_operation_or_context_policy(self):
        for offset, value in ((2, 2), (48, 0x10a), (50, 0x8008)):
            self.assertNotEqual(self.call(self.change(offset, value, '<H'), capacity=2056), 0)
        memory = C.create_string_buffer(GOLDEN, 2056)
        self.assertEqual(self.context(memory, memory, 0, 56, 2056), 0)
        self.assertEqual(self.context(memory, memory, 1, 56, 2056), 9)
        self.assertEqual(self.context(memory, memory, 0, 56, 56), 7)

    def test_every_truncation_and_added_length_refuses(self):
        for length in range(56):
            self.assertNotEqual(self.call(GOLDEN[:length]),0)
        for length in (1,2,7,8,16,512,2048):
            self.assertNotEqual(self.call(GOLDEN+b'x'*length),0)

    def test_full_or_undersized_receive_buffer_refuses(self):
        for capacity in (0,1,40,48,55,56):
            self.assertEqual(self.call(capacity=capacity),7)
        for capacity in (57,64,1024,2048,2049,2055,2056):
            self.assertEqual(self.call(capacity=capacity),0)

    def test_huge_counts_and_capacities_refuse_before_parsing(self):
        for received in (0,1,55,57,2048,0xffffffff,C.c_size_t(-1).value):
            self.assertEqual(self.call(received=received),7)
        for capacity in (2057,4096,0xffffffff,C.c_size_t(-1).value):
            self.assertEqual(self.call(capacity=capacity),7)

    def test_null_message_refuses(self):
        self.assertEqual(self.call(None,received=56),7)

    def test_fixed_header_fields_refuse_other_values(self):
        fields = [(0,'<H',[0,0x101,0xffff]), (4,'<I',[1,0xffffffff]),
                  (24,'<I',[1,0x8000,0xffffffff]), (28,'<H',[0,1,0xffff]),
                  (30,'<H',[1,2,3,0xffff]), (32,'<H',[1,0xffff])]
        for offset,fmt,values in fields:
            for value in values:
                self.assertEqual(self.call(self.change(offset,value,fmt)),8)

    def test_subtype_flags_and_extra_fields_use_exact_policy(self):
        for subtype in (0,2,3,6,0xffff):
            self.assertEqual(self.call(self.change(2,subtype,'<H')),2)
        for flags in (0,1,3,0x80,0x800,0x881,0xffffffff):
            self.assertEqual(self.call(self.change(20,flags,'<I')),3)
        for offset,fmt,values in ((36,'B',[1,2,255]), (37,'B',[1,255]), (38,'<H',[0,7,9,65535])):
            for value in values:
                self.assertEqual(self.call(self.change(offset,value,fmt)),4)

    def test_path_length_is_not_used_as_unbounded_offset(self):
        for length in (0,2,7,8,16,40,48,56,2048,65535):
            self.assertEqual(self.call(self.change(34,length,'<H')),5)

    def test_suffix_and_non_nul_path_refuse(self):
        for value in range(1,256):
            self.assertEqual(self.call(self.change(40,value,'B')),5)

    def test_padding_is_opaque_and_cannot_reposition_the_tail(self):
        for padding in (b'\0'*7,b'\xff'*7,b'\x0a\x01\x08\x00\x00\x00\x00'):
            self.assertEqual(self.call(GOLDEN[:41]+padding+GOLDEN[48:]),0)
        shifted = GOLDEN[:41]+GOLDEN[48:]+b'\0'*7
        self.assertNotEqual(self.call(shifted),0)

    def test_all_operation_byte_mutations_refuse(self):
        for offset in range(48,56):
            for value in range(256):
                if value != GOLDEN[offset]:
                    self.assertEqual(self.call(self.change(offset,value,'B')),6)

    def test_chained_or_appended_mutation_cannot_pass(self):
        self.assertNotEqual(self.call(self.change(50,0x8008,'<H')),0)
        for operation in (0x10a,0x10b,0x106):
            self.assertNotEqual(self.call(self.change(48,operation,'<H')),0)
            self.assertNotEqual(self.call(GOLDEN+struct.pack('<HHI',operation,8,0)),0)

    def test_transport_words_remain_opaque_not_authorization(self):
        packet = bytearray(GOLDEN)
        for offset in range(8,20):
            packet[offset] ^= 0xff
        self.assertEqual(self.call(bytes(packet)),0)

    def test_misaligned_complete_message_uses_byte_accesses(self):
        memory = C.create_string_buffer(b'x'+GOLDEN+b'\0')
        self.assertEqual(self.fn(C.byref(memory,1),56,57),0)

    def test_context_identity_offset_and_negative_count_refuse(self):
        memory = C.create_string_buffer(GOLDEN,2048)
        other = C.create_string_buffer(GOLDEN,2048)
        for message,context in ((None,memory),(memory,None),(memory,other)):
            self.assertEqual(self.context(message,context,0,56,2048),9)
        for offset in (-1,1,40,0x7fffffff):
            self.assertEqual(self.context(memory,memory,offset,56,2048),9)
        self.assertEqual(self.context(memory,memory,0,-1,2048),9)

    def test_context_passes_only_valid_frame(self):
        memory = C.create_string_buffer(GOLDEN,2048)
        self.assertEqual(self.context(memory,memory,0,56,2048),0)
        self.assertEqual(self.context(memory,memory,0,56,56),7)
        self.assertEqual(self.context(memory,memory,0,55,2048),7)
        self.assertEqual(memory.raw[:56],GOLDEN)

    def test_seeded_random_frame_mutations_match_independent_oracle(self):
        rng = random.Random(5620261130)
        for _ in range(1500):
            packet = bytearray(GOLDEN)
            offsets = rng.sample(range(56),rng.randrange(1,6))
            for offset in offsets:
                packet[offset] ^= rng.randrange(1,256)
            permitted = set(range(8,20)) | set(range(41,48))
            expected = all(offset in permitted for offset in offsets)
            self.assertEqual(self.call(bytes(packet))==0,expected)


if __name__=='__main__':
    unittest.main(verbosity=2)
