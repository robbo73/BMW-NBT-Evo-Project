"""Real callback/policy/wrapper bodies, host fixture types; no QNX ABI/IPC model."""
import ctypes as C
import errno
import fcntl
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parent
REPLY=ROOT.parent/'lookup-reply-prototype'
FRAME=ROOT.parent/'lookup-stat-frame'
POLICY=ROOT.parent/'lookup-stat-prototype'
HEADER=struct.pack('<HHIHHIIIIHHHHBBH',0x100,1,0,2048,16,0x11223344,0x55667788,0x880,0,0x40,0,0,1,0,0,8)
STAT=HEADER+b'\0'+b'padding'+struct.pack('<HHI',0x104,8,0)
OPEN=struct.pack('<HHIHHIIIIHHHHBBH',0x100,2,0,2048,16,0,0,1,0,0x40,1,0,1,0,0,0)+b'\0'


class Callbacks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp=tempfile.TemporaryDirectory(prefix='nbt-metadata-callbacks-')
        # Copy the unchanged SDK wrapper body exactly, using fixture types.
        # Its 27 real SDK layout assertions remain in the target compilation;
        # host fixture types intentionally cannot satisfy the ARM ABI checks.
        sdk_source=(FRAME/'sdk_contract.c').read_text()
        marker='int nbt_stat_sdk_frame('
        body=marker+sdk_source.split(marker,1)[1]
        wrapper=Path(cls.temp.name)/'host_wrapper.c'
        wrapper.write_text('#include "stat_frame.h"\n#include "qnx_stub.h"\n'+body)
        cls.library=Path(cls.temp.name)/'callbacks.so'
        subprocess.run(['cc','-std=gnu99','-O2','-Wall','-Wextra','-Werror','-fPIC','-shared',
            '-I'+str(ROOT/'test_support/include'),'-I'+str(ROOT),'-I'+str(REPLY),
            '-I'+str(FRAME),'-I'+str(POLICY),str(ROOT/'test_support/callback_probe.c'),
            str(REPLY/'sdk_contract.c'),str(REPLY/'redirect_reply.c'),str(ROOT/'metadata_reply.c'),
            str(FRAME/'stat_frame.c'),str(POLICY/'stat_policy.c'),str(wrapper),
            '-o',str(cls.library)],check=True)
        cls.lib=C.CDLL(str(cls.library))
        cls.fn=cls.lib.probe_callback
        cls.fn.argtypes=[C.c_char_p,C.c_void_p,C.c_uint,C.c_int,C.c_void_p,C.c_void_p,C.POINTER(C.c_longlong)]
        cls.fn.restype=C.c_int
        cls.file=Path(cls.temp.name)/'backing'

    @classmethod
    def tearDownClass(cls):cls.temp.cleanup()

    def setUp(self):
        if self.file.exists():self.file.chmod(0o600)
        self.file.write_bytes(bytes((i*37+11)%256 for i in range(586)))
        self.file.chmod(0o444)

    def probe(self,raw=STAT,variant=0):
        packet=C.create_string_buffer(160);snapshot=C.create_string_buffer(128)
        values=(C.c_longlong*16)();message=C.create_string_buffer(raw)
        saved=os.dup(1)
        try:
            with tempfile.TemporaryFile() as log:
                os.dup2(log.fileno(),1)
                try:rc=self.fn(str(self.file).encode(),message,len(raw),variant,packet,snapshot,values)
                finally:os.dup2(saved,1)
                log.seek(0);self.assertEqual(log.read(),b'','Callback must never write stdout')
        finally:os.close(saved)
        return rc,list(values),packet.raw,snapshot.raw

    def test_stat_returns_exact_reply_status_identity_and_snapshot(self):
        rc,v,packet,snapshot=self.probe()
        path=b'/ramdisk/mm/.nbt-lookup-metadata.123/dummy-body.bin\0'
        expected=struct.pack('<IIBBHIHH',0,0,0,0,0,0,0,len(path))+path
        self.assertEqual(rc,-1)
        self.assertEqual(v[:8],[1,0,0x80010000,len(expected),1,0,1,1])
        self.assertEqual(v[8:13],[0,56,2048,56,0])
        self.assertEqual(packet[:len(expected)],expected)
        self.assertEqual(snapshot[:56],STAT)

    def test_observed_native_frame_2056_capacity_returns_link_reply(self):
        observed = bytes.fromhex('0001010000000000b8090f000000000000000000800800000000000040000000000001000000080000000000000000000401080000000000')
        rc,v,packet,snapshot=self.probe(observed,variant=13)
        self.assertEqual(rc,-1)
        self.assertEqual(v[:3],[1,0,0x80010000])
        self.assertEqual(v[5:13],[0,1,1,0,56,2056,56,0])
        self.assertEqual(snapshot[:56],observed)
        self.assertEqual(packet[:20],self.probe()[2][:20])

    def test_2057_context_capacity_refuses_without_reply(self):
        rc,v,_,_=self.probe(variant=14)
        self.assertEqual(rc,errno.EACCES)
        self.assertEqual(v[:5],[0,1,17,0,0])
        self.assertEqual(v[8:13],[7,56,2057,56,0])

    def test_ordinary_open_profile_is_separate_and_has_no_stat_snapshot(self):
        rc,v,_,_=self.probe(OPEN)
        self.assertEqual(rc,-1)
        self.assertEqual(v[:3],[1,0,0x80010000])
        self.assertEqual(v[5:8],[1,0,0])
        self.assertEqual(self.probe(OPEN+b'x')[0],errno.EACCES)

    def test_every_stat_truncation_or_added_operation_refuses(self):
        for n in range(56):
            self.assertEqual(self.probe(STAT[:n])[0],errno.EACCES)
        self.assertEqual(self.probe(STAT+struct.pack('<HHI',0x10a,8,0))[0],errno.EACCES)

    def test_subtype_and_mutating_operation_refuse_without_reply(self):
        for offset,value in ((2,0),(2,2),(48,0x10a),(48,0x10b),(50,0x8008)):
            raw=bytearray(STAT);struct.pack_into('<H',raw,offset,value)
            rc,v,_,_=self.probe(bytes(raw))
            self.assertEqual(rc,errno.EACCES)
            self.assertEqual(v[:3],[0,1,17])
            self.assertEqual(v[3:5],[0,0])

    def test_malformed_stat_is_captured_after_bounded_copy(self):
        raw=STAT+b'x'*200
        rc,v,_,snapshot=self.probe(raw)
        self.assertEqual(rc,errno.EACCES)
        self.assertEqual(v[9:13],[len(raw),2048,128,1])
        self.assertEqual(snapshot,raw[:128])

    def test_invalid_context_is_counted_without_reading_or_reply(self):
        for variant in (4,5,6,12):
            rc,v,_,_=self.probe(variant=variant)
            self.assertEqual(rc,errno.EINVAL)
            self.assertEqual(v[:5],[0,1,17,0,0])
            self.assertEqual(v[7],0)

    def test_copied_capacity_guards_refuse(self):
        for variant in (7,8,9):
            rc,v,_,_=self.probe(variant=variant)
            self.assertEqual(rc,errno.EACCES)
            self.assertEqual(v[:5],[0,1,17,0,0])
        self.assertEqual(self.probe(variant=9)[1][11:13],[40,1])

    def test_unconfigured_srcmsglen_never_changes_stat_verdict(self):
        for variant in (1,2,3):
            self.assertEqual(self.probe(variant=variant)[0],-1)

    def test_request_limit_and_backing_identity_or_mode_refuse(self):
        for variant in (10,11):
            self.assertEqual(self.probe(variant=variant)[0],errno.EACCES)
        self.file.chmod(0o600)
        self.assertEqual(self.probe()[0],errno.EACCES)

    def test_wrong_backing_size_refuses(self):
        self.file.chmod(0o600);self.file.write_bytes(b'x');self.file.chmod(0o444)
        self.assertEqual(self.probe()[0],errno.EACCES)

    def test_callback_returns_with_completely_full_stdout(self):
        code='''
import ctypes as C,signal,sys,os
signal.alarm(2)
lib=C.CDLL(sys.argv[1]);f=lib.probe_callback
f.argtypes=[C.c_char_p,C.c_void_p,C.c_uint,C.c_int,C.c_void_p,C.c_void_p,C.POINTER(C.c_longlong)]
msg=C.create_string_buffer(bytes.fromhex(sys.argv[3]));out=C.create_string_buffer(160)
snap=C.create_string_buffer(128);v=(C.c_longlong*16)()
rc=f(sys.argv[2].encode(),msg,56,0,out,snap,v)
os.write(2,str(rc).encode())
'''
        rfd,wfd=os.pipe();flags=fcntl.fcntl(wfd,fcntl.F_GETFL)
        fcntl.fcntl(wfd,fcntl.F_SETFL,flags|os.O_NONBLOCK)
        for chunk in (b'x'*4096,b'x'):
            try:
                while True:os.write(wfd,chunk)
            except BlockingIOError:pass
        fcntl.fcntl(wfd,fcntl.F_SETFL,flags)
        try:
            result=subprocess.run([sys.executable,'-B','-c',code,str(self.library),str(self.file),STAT.hex()],
                                  stdout=wfd,stderr=subprocess.PIPE,timeout=4)
        finally:os.close(wfd);os.close(rfd)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertEqual(result.stderr,b'-1')


if __name__=='__main__':unittest.main()
