"""Synthetic copied-buffer tests. No DSI library or target process is used."""
import ctypes as C
import hashlib
import os
from pathlib import Path
import random
import shlex
import struct
import subprocess
import tempfile
import unittest

ROOT=Path(__file__).resolve().parent
CC=shlex.split(os.environ.get('HOST_CC','cc'))
PAYLOAD=bytes.fromhex('f06371010f0b120004410c0a70')
class Event(C.Structure):
    _fields_=[('opaque_word0',C.c_uint32),('type',C.c_uint32),('id',C.c_uint32),('cookie',C.c_uint32)]
class Message(C.Structure):
    _fields_=[('event',Event),('transport',C.c_uint32),('kind',C.c_uint32),('flags',C.c_uint32),
        ('message_client_word',C.c_uint32),('length',C.c_uint32),('target',C.c_uint16),
        ('source',C.c_uint16),('key',C.c_uint16),('function',C.c_uint16),('fblock',C.c_uint8),
        ('instance',C.c_uint8),('operation',C.c_uint8),('reserved',C.c_uint8),('payload',C.c_ubyte*13)]
class Route(C.Structure):
    _fields_=[('target',C.c_uint16),('source',C.c_uint16),('key',C.c_uint16),('function',C.c_uint16),
              ('operation',C.c_uint8),('reserved',C.c_uint8*3)]
class Cursor(C.Structure):
    _fields_=[('bytes',C.c_void_p),('size',C.c_size_t),('position',C.c_size_t),('failed',C.c_int)]

def fixture(payload=PAYLOAD,**kw):
    values={'opaque_word0':0xdeadbeef,'type':0x200,'id':0x80000001,'cookie':99,
        'transport':0,'kind':2,'flags':0,'target':0x0101,'source':0x0301,
        'fblock':6,'instance':0xf0,'function':0x50,'operation':12,
        'message_client_word':0x1234,'padding':b'\xa1\xb2\xc3'}
    values.update(kw)
    h=struct.pack('<IIII',*(values[n] for n in ('opaque_word0','type','id','cookie')))
    b=struct.pack('<IIIHHBBHB',*(values[n] for n in ('transport','kind','flags','target','source',
        'fblock','instance','function','operation')))+values['padding']+struct.pack('<II',
            values['message_client_word'],len(payload))+payload
    return h,b,values

def build(path):
    subprocess.run(CC+['-std=c99','-O2','-Wall','-Wextra','-Werror','-fPIC','-shared',
        str(ROOT/'dsi_message.c'),'-o',str(path)],check=True,capture_output=True,timeout=20)
def load(path):
    lib=C.CDLL(str(path))  # Only our freshly compiled Linux fixture.
    lib.dm_decode_message.argtypes=[C.c_void_p,C.c_size_t,C.c_void_p,C.c_size_t,C.POINTER(Message)]
    lib.dm_decode_message.restype=C.c_int
    lib.dm_event_copy.argtypes=[C.c_void_p,C.c_size_t,C.POINTER(Event)]
    lib.dm_event_copy.restype=C.c_int
    lib.dm_route_issues.argtypes=[C.POINTER(Message),C.POINTER(Route)]
    lib.dm_route_issues.restype=C.c_uint
    lib.dm_read.argtypes=[C.POINTER(Cursor),C.c_void_p,C.c_size_t,C.c_uint]
    lib.dm_read.restype=C.c_int
    return lib
def decode(lib,h,b):
    out=Message(); C.memset(C.byref(out),0xa5,C.sizeof(out))
    rc=lib.dm_decode_message(C.create_string_buffer(h),len(h),C.create_string_buffer(b),len(b),C.byref(out))
    return rc,out
def default_route(): return Route(0x0101,0x0301,0x06f0,0x50,12,(C.c_uint8*3)(0,0,0))
def fixtures(lib):
    rows=[]
    for name,kw in [('aligned',{}),('different-cookie',{'cookie':0x76543210}),
                    ('transmit-echo',{'kind':1}),('status-flags',{'flags':4})]:
        h,b,_=fixture(**kw); rc,m=decode(lib,h,b)
        if rc!=1: raise ValueError('Synthetic fixture did not decode')
        route=default_route()
        rows.append({'kind':'synthetic_DSI_field_mapping','case':name,'callback_header_hex':h.hex(),
            'body_hex':b.hex(),'decoded_cookie':m.event.cookie,
            'message_client_word':m.message_client_word,'fixture_request_cookie':77,
            'routing_issues':lib.dm_route_issues(C.byref(m),C.byref(route)),
            'payload_hex':bytes(m.payload[:m.length]).hex(),
            'request_cookie_echo_verified':False,'producer_freshness_verified':False,
            'old_live_model_bridge_available':False,'native_execution':False,'live_RPM_verified':False})
    return rows

class Mapping(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp=tempfile.TemporaryDirectory(prefix='nbt-dsi-map-test-')
        cls.path=Path(cls.temp.name)/'mapping.so'; build(cls.path); cls.lib=load(cls.path)
    @classmethod
    def tearDownClass(cls): cls.temp.cleanup()
    def unpack(self,**kw):
        h,b,v=fixture(**kw); rc,m=decode(self.lib,h,b); self.assertEqual(rc,1); return m,v
    def test_cursor_aligns_before_four_byte_read(self):
        raw=C.create_string_buffer(bytes(range(16))); cur=Cursor(C.addressof(raw),16,0,0)
        out=(C.c_ubyte*4)()
        self.assertEqual(self.lib.dm_read(C.byref(cur),out,1,1),1)
        self.assertEqual(self.lib.dm_read(C.byref(cur),out,4,4),4)
        self.assertEqual(bytes(out),bytes([4,5,6,7])); self.assertEqual(cur.position,8)
    def test_cursor_returns_bytes_instead_of_upstream_fake_zero(self):
        raw=C.create_string_buffer(b'abcdef'); cur=Cursor(C.addressof(raw),6,0,0); out=(C.c_ubyte*6)()
        self.assertEqual(self.lib.dm_read(C.byref(cur),out,6,1),6)
        self.assertEqual(bytes(out),b'abcdef')
    def test_cursor_failure_is_sticky_and_preserves_destination(self):
        raw=C.create_string_buffer(b'abcd'); cur=Cursor(C.addressof(raw),4,3,0)
        out=(C.c_ubyte*4)(0xa5,0xa5,0xa5,0xa5)
        self.assertEqual(self.lib.dm_read(C.byref(cur),out,4,4),-1)
        self.assertTrue(cur.failed); self.assertEqual(bytes(out),b'\xa5'*4)
        cur.position=0
        self.assertEqual(self.lib.dm_read(C.byref(cur),out,1,1),-1)
    def test_invalid_cursor_counts_alignment_and_positions_refuse(self):
        raw=C.create_string_buffer(b'x'*45); out=(C.c_ubyte*64)()
        for size,pos,count,align in [(46,0,1,1),(45,46,1,1),(45,0,0,1),(45,0,46,1),
                (45,0,C.c_size_t(-1).value,1),(45,0,1,0),(45,0,1,3),(45,0,1,8)]:
            cur=Cursor(C.addressof(raw),size,pos,0)
            self.assertEqual(self.lib.dm_read(C.byref(cur),out,count,align),-1)
    def test_header_is_exact_copy_and_word_zero_remains_opaque(self):
        h,_,_=fixture(); out=Event()
        self.assertEqual(self.lib.dm_event_copy(C.create_string_buffer(h),16,C.byref(out)),1)
        self.assertEqual((out.opaque_word0,out.type,out.id,out.cookie),(0xdeadbeef,0x200,0x80000001,99))
        for n in list(range(16))+[17,100,C.c_size_t(-1).value]:
            C.memset(C.byref(out),0xa5,C.sizeof(out)); before=bytes(out)
            self.assertEqual(self.lib.dm_event_copy(C.create_string_buffer(h),n,C.byref(out)),-1)
            self.assertEqual(bytes(out),before)
    def test_aligned_record_retains_every_field(self):
        m,v=self.unpack()
        self.assertEqual((m.transport,m.kind,m.flags,m.target,m.source,m.key,m.function,m.operation),
                         (0,2,0,0x0101,0x0301,0x06f0,0x50,12))
        self.assertEqual(m.message_client_word,v['message_client_word'])
        self.assertEqual(m.length,13); self.assertEqual(bytes(m.payload),PAYLOAD)
    def test_misaligned_host_addresses_use_byte_reads(self):
        h,b,_=fixture(); hb=C.create_string_buffer(b'X'+h); bb=C.create_string_buffer(b'Y'+b); out=Message()
        self.assertEqual(self.lib.dm_decode_message(C.byref(hb,1),16,C.byref(bb,1),len(b),C.byref(out)),1)
        self.assertEqual(bytes(out.payload),PAYLOAD)
    def test_padding_is_opaque_not_authorization(self):
        for pad in (b'\0'*3,b'\xff'*3,b'\x12\x34\x56'):
            m,_=self.unpack(padding=pad); self.assertEqual(m.message_client_word,0x1234)
            self.assertEqual(bytes(m.payload),PAYLOAD)
    def test_upstream_packed_fixture_is_not_native_aligned_evidence(self):
        h,b,_=fixture(); packed=b[:21]+b[24:]
        rc,m=decode(self.lib,h,packed)
        self.assertEqual(rc,-1); self.assertEqual(bytes(m),b'\xa5'*C.sizeof(m))
    def test_all_positive_record_truncations_and_appendages_refuse(self):
        h,b,_=fixture()
        for n in range(len(b)):
            rc,m=decode(self.lib,h,b[:n]); self.assertEqual(rc,-1)
            self.assertEqual(bytes(m),b'\xa5'*C.sizeof(m))
        for suffix in (b'\0',b'extra',b'x'*100): self.assertEqual(decode(self.lib,h,b+suffix)[0],-1)
    def test_declared_size_must_match_exact_bounded_remainder(self):
        h,b,_=fixture()
        for length in list(range(100))+[0xffffffff]:
            rc,_=decode(self.lib,h,b[:28]+struct.pack('<I',length)+b[32:])
            self.assertEqual(rc,1 if length==13 else -1)
    def test_null_and_huge_inputs_refuse_without_output_change(self):
        h,b,_=fixture(); hb=C.create_string_buffer(h); bb=C.create_string_buffer(b); out=Message()
        for hp,hn,bp,bn in [(None,16,bb,len(b)),(hb,16,None,len(b)),
                (hb,16,bb,C.c_size_t(-1).value),(hb,C.c_size_t(-1).value,bb,len(b))]:
            C.memset(C.byref(out),0xa5,C.sizeof(out)); before=bytes(out)
            self.assertEqual(self.lib.dm_decode_message(hp,hn,bp,bn,C.byref(out)),-1)
            self.assertEqual(bytes(out),before)
        self.assertEqual(self.lib.dm_decode_message(hb,16,bb,len(b),None),-1)
    def test_result_owns_copy_after_input_invalidation(self):
        h,b,_=fixture(); hb=C.create_string_buffer(h); bb=C.create_string_buffer(b); out=Message()
        self.assertEqual(self.lib.dm_decode_message(hb,16,bb,len(b),C.byref(out)),1)
        C.memset(hb,0xee,len(h)); C.memset(bb,0xee,len(b))
        self.assertEqual(out.event.cookie,99); self.assertEqual(bytes(out.payload),PAYLOAD)
    def test_routing_fields_are_checked_separately(self):
        route=default_route()
        for field,value,bit in [('transport',1,1),('kind',1,2),('flags',4,4),('target',0x7777,8),
                ('source',0x7777,16),('fblock',7,32),('instance',1,32),('function',0x51,64),('operation',0,128)]:
            m,_=self.unpack(**{field:value})
            self.assertEqual(self.lib.dm_route_issues(C.byref(m),C.byref(route)),bit)
    def test_cookie_and_client_word_are_not_fabricated_request_correlation(self):
        route=default_route()
        for cookie in (0,77,99,0xffffffff):
            m,_=self.unpack(cookie=cookie,message_client_word=0x1234)
            self.assertEqual(m.event.cookie,cookie); self.assertEqual(m.message_client_word,0x1234)
            self.assertEqual(self.lib.dm_route_issues(C.byref(m),C.byref(route)),0)
        for row in fixtures(self.lib):
            self.assertFalse(row['request_cookie_echo_verified'])
            self.assertFalse(row['old_live_model_bridge_available']); self.assertFalse(row['live_RPM_verified'])
    def test_rejected_unknown_and_nonmessage_events_preserve_result(self):
        for typ,want in [(0x201,2),(0x204,2),(0x205,2),(0,0),(0xffffffff,0)]:
            h,b,_=fixture(type=typ); rc,m=decode(self.lib,h,b)
            self.assertEqual(rc,want); self.assertEqual(bytes(m),b'\xa5'*C.sizeof(m))
        for id in (0,0x80000000,0x80000003,0xc0000001):
            h,b,_=fixture(id=id); self.assertEqual(decode(self.lib,h,b)[0],0)
    def test_unknown_kind_ignored_and_zero_payload_not_a_measurement(self):
        for kind in (0,3,0xffffffff):
            h,b,_=fixture(kind=kind); self.assertEqual(decode(self.lib,h,b)[0],0)
        m,_=self.unpack(payload=b''); self.assertEqual(m.length,0)
        self.assertEqual(bytes(m.payload),b'\0'*13)
    def test_seeded_fields_and_binary_payload_roundtrip(self):
        rng=random.Random(0x650)
        for _ in range(500):
            payload=bytes(rng.randrange(256) for _ in range(rng.randrange(14)))
            values={n:rng.randrange(2**32) for n in ('opaque_word0','cookie','transport','flags','message_client_word')}
            values.update({n:rng.randrange(65536) for n in ('target','source','function')})
            values.update({n:rng.randrange(256) for n in ('fblock','instance','operation')})
            h,b,v=fixture(payload=payload,**values); rc,m=decode(self.lib,h,b)
            self.assertEqual(rc,1); self.assertEqual(bytes(m.payload[:m.length]),payload)
            self.assertEqual(m.event.cookie,v['cookie']); self.assertEqual(m.message_client_word,v['message_client_word'])
            self.assertEqual(m.key,(v['fblock']<<8)|v['instance'])
    def test_decoder_does_not_modify_inputs(self):
        h,b,_=fixture(); hb=C.create_string_buffer(h); bb=C.create_string_buffer(b); out=Message()
        before=(bytes(hb),bytes(bb)); self.lib.dm_decode_message(hb,16,bb,len(b),C.byref(out))
        self.assertEqual((bytes(hb),bytes(bb)),before)
    def test_bad_route_cannot_claim_fixture_match(self):
        m,_=self.unpack(); r=default_route(); r.source=r.target
        self.assertEqual(self.lib.dm_route_issues(C.byref(m),C.byref(r)),256)
        self.assertEqual(self.lib.dm_route_issues(None,C.byref(r)),256)
        self.assertEqual(self.lib.dm_route_issues(C.byref(m),None),256)
    def test_target_compilation_refused_and_no_transport_imports(self):
        for macro in ('__QNX__','__QNXNTO__'):
            p=subprocess.run(CC+['-std=c99','-D'+macro,'-fsyntax-only',str(ROOT/'dsi_message.c')],capture_output=True,timeout=10)
            self.assertNotEqual(p.returncode,0); self.assertIn(b'Host-only copied-message decoder',p.stderr)
        p=subprocess.run(['nm','-u',str(self.path)],capture_output=True,check=True,timeout=5)
        names=[line.split()[-1].split('@')[0] for line in p.stdout.decode().splitlines() if line.split()]
        for name in ('socket','connect','send','recv','fork','pthread_create','dlopen','dlsym','DSIRead'):
            self.assertNotIn(name,names)

if __name__=='__main__': unittest.main()
