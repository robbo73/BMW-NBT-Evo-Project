"""Host C policy and deterministic model only; no DSI library/network/target."""
import ctypes as C
import json
import os
from pathlib import Path
import random
import shlex
import subprocess
import tempfile
import unittest

HERE=Path(__file__).resolve().parent
class Profile(C.Structure):
    _fields_=[('session',C.c_uint32),('key',C.c_uint16),('function',C.c_uint16),('device',C.c_uint16),
              ('operation',C.c_uint8),('source',C.c_uint8),('destination',C.c_uint8),('reserved',C.c_uint8)]
class Value(C.Structure):
    _fields_=[('rpm_quarters',C.c_uint16),('nrc',C.c_uint8),('reserved',C.c_uint8)]
class Trial(C.Structure):
    _fields_=[(n,C.c_uint64) for n in ('started','last','phase_started','sent','quiet_since')]+[
        ('profile',Profile),('phase',C.c_int),('reason',C.c_int)]+[
        (n,C.c_uint) for n in ('sends','candidate','stop_done','cleanup_done')]+[('rpm_quarters',C.c_uint16)]

P=lambda: Profile(7,0x06f0,0x0050,0x1234,12,0xf0,0x63,0)
GOOD=bytes.fromhex('f0 63 71 01 0f 0b 12 00 04 41 0c 0a 70')
OUT_PENDING=bytes.fromhex('f0 63 7f 31 78')
def inner_nrc(nrc=0x78):return bytes.fromhex('f0 63 71 01 0f 0b 12 00 03 7f 01')+bytes([nrc])

# Phases, events/actions are fixture API values from the public model header.
CLOSED,SERVER,CLIENT,TARGET,SEND,REPLY,STOPPING,CLEANING,ABANDONED=range(9)
TICK,SUP,CUP,TUP,SENT,SENDFAIL,PACKET,DISCONNECT,STOP_OK,STOPFAIL,CLEAN_OK,CLEANFAIL,CANCEL=range(13)


def setUpModule():
    global TEMP,LIB,RUNNER,CC
    TEMP=tempfile.TemporaryDirectory(prefix='nbt-most-rpm-host-')
    CC=shlex.split(os.environ.get('HOST_CC','cc'))
    lib=Path(TEMP.name)/'policy.so';RUNNER=Path(TEMP.name)/'host_replay'
    probe=Path(TEMP.name)/'layout.c'
    probe.write_text('#include "rpm_policy.h"\nsize_t test_trial_size(void){return sizeof(struct mr_trial);}\n')
    flags=['-std=c99','-O2','-Wall','-Wextra','-Werror','-I'+str(HERE)]
    subprocess.run(CC+flags+['-fPIC','-shared',str(HERE/'rpm_policy.c'),str(probe),'-o',str(lib)],check=True)
    subprocess.run(CC+flags+[str(HERE/'rpm_policy.c'),str(HERE/'host_replay.c'),'-o',str(RUNNER)],check=True)
    LIB=C.CDLL(str(lib))  # Only our just-compiled Linux fixture, never a BMW/QNX library.
    LIB.test_trial_size.restype=C.c_size_t
    assert LIB.test_trial_size()==C.sizeof(Trial)
    LIB.mr_build_request.argtypes=[C.c_void_p,C.c_size_t,C.POINTER(C.c_size_t)]
    LIB.mr_build_request.restype=C.c_int
    LIB.mr_classify.argtypes=[C.POINTER(Profile),C.POINTER(Profile),C.c_void_p,C.c_size_t,C.POINTER(Value)]
    LIB.mr_classify.restype=C.c_int
    LIB.mr_start.argtypes=[C.POINTER(Trial),C.POINTER(Profile),C.c_uint64,C.c_int];LIB.mr_start.restype=C.c_uint
    LIB.mr_step.argtypes=[C.POINTER(Trial),C.c_uint64,C.c_int,C.c_int,C.POINTER(Profile),C.c_void_p,C.c_size_t];LIB.mr_step.restype=C.c_uint
    LIB.mr_model_complete.argtypes=[C.POINTER(Trial)];LIB.mr_model_complete.restype=C.c_int

def tearDownModule():TEMP.cleanup()

def step(t,at,event,packet=None,profile=None,clock=True):
    buf=C.create_string_buffer(packet) if packet is not None else None
    if packet is not None and profile is None:profile=P()
    return LIB.mr_step(C.byref(t),at,int(clock),event,C.byref(profile) if profile is not None else None,buf,len(packet) if packet is not None else 0)

def ready(start=100):
    t=Trial();p=P();assert LIB.mr_start(C.byref(t),C.byref(p),start,1)==1
    for delta,event in ((100,SUP),(200,CUP),(300,TUP),(400,SENT)):step(t,start+delta,event)
    return t

def close(t,at):
    step(t,at,STOP_OK);step(t,at+100,CLEAN_OK)

class Protocol(unittest.TestCase):
    def classify(self,raw=GOOD,profile=None,length=None):
        expected=P();observed=profile or P();buf=C.create_string_buffer(raw) if raw is not None else None
        out=Value(43210,0xaa,0xbb);before=bytes(out)
        rc=LIB.mr_classify(C.byref(expected),C.byref(observed),buf,len(raw) if length is None and raw is not None else (length or 0),C.byref(out))
        if rc in (0,5):self.assertEqual(bytes(out),before)
        return rc,out

    def test_request_is_exact_fixed_DME_RPM_tunnel(self):
        out=C.create_string_buffer(32);n=C.c_size_t(99)
        self.assertEqual(LIB.mr_build_request(out,32,C.byref(n)),1)
        self.assertEqual(n.value,11)
        self.assertEqual(out.raw[:n.value],bytes.fromhex('63 f0 31 01 0f 0b 12 00 02 01 0c'))

    def test_request_failure_preserves_outputs(self):
        for cap in range(11):
            out=C.create_string_buffer(b'x'*32);n=C.c_size_t(99)
            self.assertEqual(LIB.mr_build_request(out,cap,C.byref(n)),0)
            self.assertEqual(out.raw,b'x'*32+b'\0');self.assertEqual(n.value,99)
        n=C.c_size_t(77);self.assertEqual(LIB.mr_build_request(None,11,C.byref(n)),0)
        out=C.create_string_buffer(11);self.assertEqual(LIB.mr_build_request(out,11,None),0)

    def test_positive_zero_quarters_and_upper_policy_boundary(self):
        for raw in (0,1,2672,36000):
            rc,value=self.classify(GOOD[:11]+raw.to_bytes(2,'big'))
            self.assertEqual(rc,1);self.assertEqual(value.rpm_quarters,raw)
        for raw in (36001,65535):self.assertEqual(self.classify(GOOD[:11]+raw.to_bytes(2,'big'))[0],5)

    def test_every_truncation_append_and_oversized_count_rejects(self):
        for length in range(len(GOOD)):self.assertNotEqual(self.classify(GOOD[:length])[0],1)
        for extra in (b'x',b'\0'*8,b'\x41\x0c\0\0'):self.assertEqual(self.classify(GOOD+extra)[0],5)
        for n in (14,65535,C.c_size_t(-1).value):self.assertEqual(self.classify(length=n)[0],5)

    def test_ECU_routine_PID_and_declared_length_cannot_be_substituted(self):
        for offset in range(2,11):
            bad=bytearray(GOOD);bad[offset]^=1
            self.assertEqual(self.classify(bytes(bad))[0],5)
        bad=GOOD[:7]+b'\xff\xff'+GOOD[9:]
        self.assertEqual(self.classify(bad)[0],5)

    def test_unrelated_context_or_addresses_ignored_without_output(self):
        for field in ('session','key','function','device','operation','source','destination','reserved'):
            p=P();setattr(p,field,getattr(p,field)^1)
            self.assertEqual(self.classify(profile=p)[0],0)
        for offset in (0,1):
            bad=bytearray(GOOD);bad[offset]^=1
            self.assertEqual(self.classify(bytes(bad))[0],0)

    def test_pending_and_refusal_are_not_zero_RPM(self):
        for packet in (OUT_PENDING,inner_nrc()):self.assertEqual(self.classify(packet)[0],2)
        self.assertEqual(self.classify(bytes.fromhex('f0 63 7f 31 11'))[0],3)
        self.assertEqual(self.classify(inner_nrc(0x22))[0],4)
        for p in (OUT_PENDING+b'\0',OUT_PENDING[:4],OUT_PENDING[:4]+b'\0',inner_nrc(0)):
            self.assertEqual(self.classify(p)[0],5)

    def test_null_inputs_and_invalid_expected_profile_refuse(self):
        p=P();out=Value();buf=C.create_string_buffer(GOOD)
        self.assertEqual(LIB.mr_classify(None,C.byref(p),buf,13,C.byref(out)),5)
        self.assertEqual(LIB.mr_classify(C.byref(p),None,buf,13,C.byref(out)),5)
        self.assertEqual(LIB.mr_classify(C.byref(p),C.byref(p),buf,13,None),5)
        self.assertEqual(self.classify(None)[0],5)
        p.session=0
        self.assertEqual(LIB.mr_classify(C.byref(p),C.byref(p),buf,13,C.byref(out)),5)

    def test_unaligned_bytes_are_read_without_native_struct_cast(self):
        p=P();out=Value();buf=C.create_string_buffer(b'x'+GOOD)
        self.assertEqual(LIB.mr_classify(C.byref(p),C.byref(p),C.byref(buf,1),13,C.byref(out)),1)
        self.assertEqual(out.rpm_quarters,2672)

    def test_seeded_packets_do_not_invent_values(self):
        rng=random.Random(12012026)
        for i in range(1500):
            p=bytes(rng.randrange(256) for _ in range(rng.randrange(25)))
            if i%20==0:p=GOOD[:11]+rng.randrange(65536).to_bytes(2,'big')
            expected=len(p)==13 and p[:11]==GOOD[:11] and int.from_bytes(p[11:],'big')<=36000
            self.assertEqual(self.classify(p)[0]==1,expected)

class Lifecycle(unittest.TestCase):
    def test_ordered_actions_and_single_send(self):
        t=Trial();p=P()
        self.assertEqual(LIB.mr_start(C.byref(t),C.byref(p),100,1),1)
        for at,event,action in ((200,SUP,2),(300,CUP,4),(400,TUP,8),(500,SENT,0)):
            self.assertEqual(step(t,at,event),action)
        self.assertEqual(t.sends,1);self.assertEqual(t.phase,REPLY)

    def test_sample_requires_stopped_loop_and_cleanup(self):
        t=ready();self.assertEqual(step(t,600,PACKET,GOOD),16)
        self.assertFalse(LIB.mr_model_complete(C.byref(t)))
        self.assertEqual(step(t,700,STOP_OK),32)
        self.assertFalse(LIB.mr_model_complete(C.byref(t)))
        step(t,800,CLEAN_OK);self.assertTrue(LIB.mr_model_complete(C.byref(t)))
        self.assertEqual(t.rpm_quarters,2672)

    def test_zero_valid_and_not_absent(self):
        t=ready();step(t,600,PACKET,GOOD[:11]+b'\0\0');close(t,700)
        self.assertTrue(LIB.mr_model_complete(C.byref(t)));self.assertEqual(t.rpm_quarters,0)

    def test_unrelated_packets_do_not_refresh_quiet_deadline(self):
        t=ready();p=P();p.session=8
        for at in (1000,1500,2000,2499):step(t,at,PACKET,GOOD,p)
        self.assertEqual(t.quiet_since,500)
        step(t,2500,TICK);self.assertEqual(t.phase,STOPPING);self.assertEqual(t.reason,6)
        close(t,2600);self.assertFalse(LIB.mr_model_complete(C.byref(t)))

    def test_pending_never_extends_five_second_request_bound(self):
        t=ready()
        for at in (2000,3500,5000):step(t,at,PACKET,OUT_PENDING)
        self.assertEqual(t.phase,REPLY)
        step(t,5500,PACKET,GOOD);self.assertEqual(t.phase,STOPPING);self.assertEqual(t.reason,6)
        close(t,5600);self.assertFalse(LIB.mr_model_complete(C.byref(t)))

    def test_timely_pending_then_value_can_finish(self):
        t=ready();step(t,1400,PACKET,OUT_PENDING);step(t,3000,PACKET,inner_nrc())
        step(t,4000,PACKET,GOOD);close(t,4100)
        self.assertTrue(LIB.mr_model_complete(C.byref(t)))

    def test_setup_phase_deadlines_precede_late_success_event(self):
        for completed,event in ((0,SUP),(1,CUP),(2,TUP),(3,SENT)):
            t=Trial();p=P();LIB.mr_start(C.byref(t),C.byref(p),100,1)
            for i,e in enumerate((SUP,CUP,TUP)[:completed]):step(t,200+i*100,e)
            late=t.phase_started+2000
            step(t,late,event);self.assertEqual(t.phase,STOPPING);self.assertEqual(t.reason,5)
            close(t,late+100);self.assertFalse(LIB.mr_model_complete(C.byref(t)))

    def test_backwards_or_failed_clock_is_permanent_failure(self):
        for clock,at in ((False,600),(True,499)):
            t=ready();self.assertEqual(step(t,at,TICK,clock=clock),64)
            self.assertEqual(t.phase,ABANDONED)
            for at,e in ((700,STOP_OK),(800,CLEAN_OK)):step(t,at,e)
            self.assertFalse(LIB.mr_model_complete(C.byref(t)))

    def test_clock_failure_during_stop_or_cleanup_cannot_accept(self):
        for during_cleanup in (False,True):
            t=ready();step(t,600,PACKET,GOOD)
            if during_cleanup:step(t,700,STOP_OK)
            step(t,800,TICK,clock=False)
            self.assertEqual(t.phase,ABANDONED);self.assertEqual(t.candidate,0)

    def test_global_deadline_includes_stop_and_cleanup_model_phases(self):
        t=Trial();p=P();LIB.mr_start(C.byref(t),C.byref(p),0,1)
        for at,e in ((1999,SUP),(3998,CUP),(5997,TUP),(7996,SENT)):step(t,at,e)
        step(t,9200,PACKET,OUT_PENDING);step(t,10600,PACKET,OUT_PENDING)
        step(t,11900,PACKET,GOOD);step(t,11950,STOP_OK)
        step(t,12000,CLEAN_OK);self.assertEqual(t.phase,ABANDONED)
        self.assertEqual(t.reason,4);self.assertFalse(LIB.mr_model_complete(C.byref(t)))

    def test_failed_send_negative_or_malformed_never_create_sample(self):
        for mode in ('send','outer','inner','bad'):
            t=ready()
            if mode=='send':
                t=Trial();p=P();LIB.mr_start(C.byref(t),C.byref(p),100,1)
                for at,e in ((200,SUP),(300,CUP),(400,TUP)):step(t,at,e)
                step(t,500,SENDFAIL)
            else:
                packet={'outer':bytes.fromhex('f0 63 7f 31 11'),'inner':inner_nrc(0x22),'bad':GOOD+b'x'}[mode]
                step(t,600,PACKET,packet)
            close(t,700);self.assertFalse(LIB.mr_model_complete(C.byref(t)))
            self.assertEqual(t.candidate,0)

    def test_duplicate_send_or_out_of_order_setup_cannot_retry(self):
        t=ready();step(t,600,SENT);self.assertEqual(t.sends,1)
        close(t,700);self.assertFalse(LIB.mr_model_complete(C.byref(t)))
        t=Trial();p=P();LIB.mr_start(C.byref(t),C.byref(p),100,1)
        step(t,200,TUP);self.assertEqual(t.sends,0)
        self.assertEqual(t.phase,STOPPING)

    def test_stop_failure_or_timeout_requires_containment_not_free(self):
        for e,at in ((STOPFAIL,700),(TICK,2600)):
            t=ready();step(t,600,PACKET,GOOD)
            self.assertEqual(step(t,at,e),64);self.assertEqual(t.phase,ABANDONED)
            self.assertEqual(t.cleanup_done,0);self.assertEqual(t.candidate,0)
            self.assertFalse(LIB.mr_model_complete(C.byref(t)))

    def test_cleanup_failure_or_timeout_cannot_accept(self):
        for e,at in ((CLEANFAIL,800),(CLEAN_OK,1700)):
            t=ready();step(t,600,PACKET,GOOD);step(t,700,STOP_OK);step(t,at,e)
            self.assertFalse(LIB.mr_model_complete(C.byref(t)));self.assertEqual(t.candidate,0)

    def test_disconnect_or_cancel_before_reply_fails(self):
        for e in (DISCONNECT,CANCEL):
            t=ready();step(t,600,e);close(t,700)
            self.assertFalse(LIB.mr_model_complete(C.byref(t)))

    def test_queued_early_or_late_callbacks_never_mutate_completed_sample(self):
        t=Trial();p=P();LIB.mr_start(C.byref(t),C.byref(p),100,1)
        step(t,200,PACKET,GOOD);self.assertEqual(t.candidate,0)
        for at,e in ((300,SUP),(400,CUP),(500,TUP),(600,SENT)):step(t,at,e)
        step(t,700,PACKET,GOOD)
        step(t,750,PACKET,GOOD[:11]+b'\0\0');close(t,800)
        self.assertTrue(LIB.mr_model_complete(C.byref(t)));self.assertEqual(t.rpm_quarters,2672)
        step(t,1000,PACKET,GOOD[:11]+b'\0\0');self.assertEqual(t.rpm_quarters,2672)

    def test_uint64_edges_use_subtraction_without_deadline_wrap(self):
        t=ready((1<<64)-1000);step(t,(1<<64)-400,PACKET,GOOD);close(t,(1<<64)-300)
        self.assertTrue(LIB.mr_model_complete(C.byref(t)))
        t=ready((1<<64)-1000);step(t,0,TICK)
        self.assertEqual(t.phase,ABANDONED)

    def test_invalid_start_never_requests_connection(self):
        for valid_profile,clock in ((False,True),(True,False)):
            t=Trial();p=P()
            if not valid_profile:p.session=0
            self.assertEqual(LIB.mr_start(C.byref(t),C.byref(p),0,int(clock)),0)
            self.assertEqual(t.phase,CLOSED);self.assertFalse(LIB.mr_model_complete(C.byref(t)))
        self.assertFalse(LIB.mr_model_complete(None))

class Boundary(unittest.TestCase):
    def test_default_help_and_bad_arguments_are_inert(self):
        for args in ([],['--help']):
            r=subprocess.run([str(RUNNER)]+args,capture_output=True,check=True)
            self.assertIn(b'HOST-ONLY',r.stdout);self.assertNotIn(b'"model_complete"',r.stdout)
        for args in (['--trial'],['--replay','unknown'],['--replay','success','extra']):
            r=subprocess.run([str(RUNNER)]+args,capture_output=True)
            self.assertEqual(r.returncode,2);self.assertEqual(r.stdout,b'')

    def test_replays_remain_labelled_synthetic(self):
        for case in ('success','pending','timeout','no-server','bad-clock','stop-stuck','cleanup-failed','wrong-session','refused','late-send'):
            r=subprocess.run([str(RUNNER),'--replay',case],capture_output=True,check=True)
            j=json.loads(r.stdout)
            self.assertEqual(j['kind'],'synthetic_most_rpm_model')
            self.assertFalse(j['native_execution']);self.assertFalse(j['live_RPM_verified'])
            self.assertFalse(j['producer_freshness_verified']);self.assertTrue(j['route_and_session_fixture_only'])
            self.assertEqual(j['model_complete'],case in ('success','pending'))
            self.assertEqual(j['rpm'],668.0 if j['model_complete'] else None)

    def test_QNX_compilation_is_explicitly_refused(self):
        for define in ('__QNX__','__QNXNTO__'):
            r=subprocess.run(CC+['-std=c99','-D'+define,'-I'+str(HERE),'-fsyntax-only',str(HERE/'rpm_policy.c')],capture_output=True)
            self.assertNotEqual(r.returncode,0);self.assertIn(b'Host-only model',r.stderr)

    def test_runner_has_no_network_loader_process_or_thread_imports(self):
        r=subprocess.run(['nm','-u',str(RUNNER)],capture_output=True,check=True)
        import re
        names=set(re.findall(rb'\b(?:U|w)\s+(\w+)',r.stdout))
        self.assertFalse(names & {b'dlopen',b'dlsym',b'socket',b'connect',b'send',b'sendto',b'fork',b'execve',b'system',b'kill',b'pthread_create',b'DSIInit'})

if __name__=='__main__':unittest.main(verbosity=2)
