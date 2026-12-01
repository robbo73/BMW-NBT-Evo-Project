"""Namespace-free Linux tests; packets and DSI lifecycle events are synthetic."""
import hashlib
import json
import os
from pathlib import Path
import shlex
import select
import signal
import struct
import subprocess
import sys
import tempfile
import time
import unittest

ROOT=Path(__file__).resolve().parent
CC=shlex.split(os.environ.get('HOST_CC','cc'))

def build(destination):
    subprocess.run(CC+['-std=c99','-O2','-Wall','-Wextra','-Werror','-pthread',
        str(ROOT/'worker_host.c'),str(ROOT/'host_fixture.c'),str(ROOT/'rpm_policy.c'),
        '-lrt','-o',str(destination)],check=True,capture_output=True)

class Worker(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp=tempfile.TemporaryDirectory(prefix='nbt-worker-host-tests-')
        cls.exe=Path(cls.temp.name)/'host_fixture'
        build(cls.exe)
    @classmethod
    def tearDownClass(cls): cls.temp.cleanup()

    def unit(self,name):
        result=subprocess.run([str(self.exe),'--unit',name],capture_output=True,timeout=3)
        self.assertEqual(result.returncode,0,result.stderr.decode())
        self.assertEqual(result.stdout,b''); self.assertEqual(result.stderr,b'')
    def scenario(self,name):
        result=subprocess.run([str(self.exe),'--scenario',name],capture_output=True,timeout=3)
        self.assertEqual(result.stderr,b'')
        row=json.loads(result.stdout)
        self.assertEqual(row['kind'],'host_worker_fixture')
        self.assertTrue(row['synthetic_packet'])
        self.assertFalse(row['native_execution']); self.assertFalse(row['live_RPM_verified'])
        return result,row
    def refuse(self,name):
        result,row=self.scenario(name)
        self.assertNotEqual(result.returncode,0)
        self.assertFalse(row['fixture_complete']); self.assertIsNone(row['rpm'])
        return row

    def test_callback_stack_data_is_copied(self): self.unit('copy')
    def test_queue_fifo_capacity_and_wrap(self): self.unit('fifo')
    def test_queue_full_latches_failure_and_preserves_output(self): self.unit('full')
    def test_contended_callback_never_blocks_on_mutex(self): self.unit('contention')
    def test_invalid_event_latches_permanent_failure(self): self.unit('invalid')
    def test_callback_after_stop_cannot_enqueue(self): self.unit('stop')
    def test_destroy_requires_stop_and_join_contract(self): self.unit('destroy')
    def test_concurrent_callbacks_copy_consistently_or_fail_closed(self):
        for _ in range(10): self.unit('concurrent')
    def test_ownership_EINTR_EIO_reap_and_ECHILD(self): self.unit('ownership')
    def test_clock_failure_is_permanent_and_output_unchanged(self): self.unit('clock')

    def test_real_join_cleanup_and_exact_record_gate_good_fixture(self):
        result,row=self.scenario('good')
        self.assertEqual(result.returncode,0)
        self.assertTrue(row['fixture_complete']); self.assertEqual(row['rpm'],668.0)
        self.assertTrue(row['child_collected']); self.assertFalse(row['owned_child_kill'])
    def test_queue_failure_cannot_become_model_success(self):
        for name in ('queue-full','queue-contention','late-callback'):
            with self.subTest(name=name): self.refuse(name)
    def test_exact_bytes_reject_short_extra_and_NUL_records(self):
        for name in ('short','extra','nul'):
            with self.subTest(name=name): self.refuse(name)
    def test_child_exit_signal_and_absent_record_cannot_pass(self):
        for name in ('child-error','child-signal','no-record'):
            with self.subTest(name=name): self.refuse(name)
    def test_flood_is_bounded_and_owned_child_collected(self):
        row=self.refuse('flood')
        self.assertTrue(row['overflow']); self.assertTrue(row['child_collected'])
    def test_stuck_child_is_killed_only_while_owned_and_collected(self):
        start=time.monotonic(); row=self.refuse('stuck')
        self.assertTrue(row['owned_child_kill']); self.assertTrue(row['child_collected'])
        self.assertLess(time.monotonic()-start,2)
    def test_mid_clock_failure_and_backwards_clock_contain_child(self):
        for name in ('clock-mid','clock-back'):
            with self.subTest(name=name):
                start=time.monotonic()
                result=subprocess.run([str(self.exe),'--scenario',name],capture_output=True,timeout=3)
                self.assertEqual(result.returncode,3)
                self.assertEqual(result.stdout,b''); self.assertEqual(result.stderr,b'')
                self.assertLess(time.monotonic()-start,2)
    def test_startup_clock_failure_refuses_before_fork(self):
        result=subprocess.run([str(self.exe),'--scenario','clock-start'],capture_output=True,timeout=2)
        self.assertEqual(result.returncode,2); self.assertEqual(result.stdout,b'')
        self.assertEqual(result.stderr,b'')
    def test_blocked_output_is_bounded_and_never_status_zero(self):
        start=time.monotonic()
        proc=subprocess.Popen([str(self.exe),'--scenario','blocked-output'],stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        try:
            self.assertEqual(proc.wait(timeout=3),3)
            out,err=proc.communicate(timeout=1)
            self.assertGreater(len(out),0); self.assertEqual(err,b'')
            self.assertLess(time.monotonic()-start,2.5)
        finally:
            if proc.poll() is None: proc.kill(); proc.wait()
    def test_kernel_guard_bounds_blocked_output_even_with_frozen_clock(self):
        start=time.monotonic()
        proc=subprocess.Popen([str(self.exe),'--scenario','frozen-output'],stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        try:
            self.assertEqual(proc.wait(timeout=3),-signal.SIGKILL)
            _,err=proc.communicate(timeout=1); self.assertEqual(err,b'')
            self.assertLess(time.monotonic()-start,2.5)
        finally:
            if proc.poll() is None: proc.kill(); proc.wait()

    def observed_child(self):
        read_fd,write_fd=os.pipe()
        proc=subprocess.Popen([str(self.exe),'--scenario','stuck','--observe-fd',str(write_fd)],
                              stdout=subprocess.PIPE,stderr=subprocess.PIPE,pass_fds=(write_fd,))
        os.close(write_fd)
        self.addCleanup(os.close,read_fd)
        self.assertTrue(select.select([read_fd],[],[],1)[0],'No armed-child observation')
        packet=os.read(read_fd,4)
        self.assertEqual(len(packet),4)
        self.assertGreater(struct.unpack('=i',packet)[0],0)
        return proc,read_fd
    def test_external_termination_aborts_and_collects_owned_child(self):
        proc,read_fd=self.observed_child()
        try:
            proc.send_signal(signal.SIGTERM)
            out,err=proc.communicate(timeout=3)
            self.assertNotEqual(proc.returncode,0); self.assertEqual(err,b'')
            row=json.loads(out)
            self.assertFalse(row['fixture_complete']); self.assertTrue(row['child_collected'])
            self.assertEqual(os.read(read_fd,1),b'')
        finally:
            if proc.poll() is None: proc.kill(); proc.wait()
    def test_parent_death_child_self_timer_stops_it_without_PID_signal(self):
        proc,read_fd=self.observed_child()
        proc.kill(); proc.communicate(timeout=2)
        self.assertEqual(proc.returncode,-signal.SIGKILL)
        self.assertTrue(select.select([read_fd],[],[],2)[0],'Orphan self-stop did not close lifetime pipe')
        self.assertEqual(os.read(read_fd,1),b'')
        # This proves stop/descriptor closure, not reaping by the host's init.
    def test_default_help_and_bad_arguments_are_inert(self):
        for args,code in [([],0),(['--help'],0),(['--scenario','not-a-case'],2),(['--trial'],2)]:
            with self.subTest(args=args):
                result=subprocess.run([str(self.exe)]+args,capture_output=True,timeout=1)
                self.assertEqual(result.returncode,code); self.assertEqual(result.stderr,b'')
    def test_target_build_is_refused(self):
        for macro in ('__QNX__','__QNXNTO__'):
            result=subprocess.run(CC+['-std=c99','-D_POSIX_C_SOURCE=200809L','-D'+macro,
                '-fsyntax-only',str(ROOT/'worker_host.c')],capture_output=True,timeout=10)
            self.assertNotEqual(result.returncode,0)
            self.assertIn(b'Host-only queue/containment preparation',result.stderr)
    def test_fixed_protocol_sources_remain_pinned(self):
        pins={'rpm_policy.c':'0f9cac0253400e7cb58d742914e6ad58396a437f533230d3f827810a9b8834ff',
              'rpm_policy.h':'fb3997ee9c17b44ee75d3b490cd2b3eaefa40ed1a769a83e69bcb009058ddcbc'}
        for name,digest in pins.items(): self.assertEqual(hashlib.sha256((ROOT/name).read_bytes()).hexdigest(),digest)
    def test_fixture_imports_no_loader_network_or_DSI(self):
        result=subprocess.run(['nm','-u',str(self.exe)],capture_output=True,check=True,timeout=5)
        symbols=[line.split()[-1].split('@')[0] for line in result.stdout.decode().splitlines() if line.split()]
        for name in ('socket','connect','send','recv','dlopen','dlsym','DSIInit','DSIClientInit'):
            self.assertNotIn(name,symbols)

if __name__=='__main__': unittest.main()
