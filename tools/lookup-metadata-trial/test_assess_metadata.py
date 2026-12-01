"""Every record here is synthetic; these tests establish no vehicle result."""
import struct
import unittest
from assess_metadata import assess_normal

FRAME=struct.pack('<HHIHHIIIIHHHHBBH',0x100,1,0,2048,16,0x11223344,0x55667788,0x880,0,0x40,0,0,1,0,0,8)+b'\0'+b'padding'+struct.pack('<HHI',0x104,8,0)
SYNTHETIC=('''BEGIN kind=native mode=normal-expiry pid=123
READY provider=456 endpoint=/dev/nbt_lookup_metadata.456 backing=/ramdisk/mm/.nbt-lookup-metadata.456/dummy-body.bin
STAT_BEFORE bytes=586 mode=0444 identity=backing
HELD raw_offset=100 stdio=unbuffered identity=backing
STAT_FRAME policy=0 msglen=56 capacity=2056 offset=0 captured=56 clipped=0 hex='''+FRAME.hex()+'''
HELPER exit=0 accepted=3 opens=2 stats=1 refused=0 last_policy=0 subtype=2 flags=1 msglen=41 backing=preserved
REAPED provider=456 expected=exit0
NEW_OPEN refused errno=2
STAT_AFTER refused errno=2
RAW_AFTER bytes=586 seek=0 close=0
STDIO_AFTER bytes=586 tell=586 close=0 unbuffered=yes
CLEANED backing=exact-owned-file directory=exact-owned-directory
RESULT candidate=complete revision=lookup-metadata-2 kind=native mode=normal-expiry elapsed_ms=10100
''').encode()


class Assessment(unittest.TestCase):
    def check(self,raw=SYNTHETIC,program=0,transport=0,stderr=b''):
        return assess_normal(raw,program_exit=program,transport_exit=transport,stderr=stderr)

    def reject(self,raw=SYNTHETIC,**kw):
        result=self.check(raw,**kw)
        self.assertEqual(result['decision'],'REJECT')
        self.assertTrue(result['reasons'])

    def test_complete_synthetic_profile_accepts(self):
        r=self.check()
        self.assertEqual(r['decision'],'ACCEPT')
        self.assertEqual(r['first_stat_frame_bytes'],56)
        self.assertFalse(r['live_RPM_or_HMI_verified'])

    def test_observed_frame_and_capacity_need_revision_2_complete_success(self):
        observed=bytes.fromhex('0001010000000000b8090f000000000000000000800800000000000040000000000001000000080000000000000000000401080000000000')
        raw=SYNTHETIC.replace(FRAME.hex().encode(),observed.hex().encode())
        self.assertEqual(self.check(raw)['decision'],'ACCEPT')
        self.assertEqual(self.check(raw)['receive_capacity'],2056)
        self.reject(raw.replace(b'capacity=2056',b'capacity=2057'))
        self.reject(raw.replace(b'lookup-metadata-2',b'lookup-metadata-1'))

    def test_original_failed_vehicle_capture_is_never_reclassified(self):
        # Exact original body, not a successful synthetic replay.
        failed=bytes.fromhex('0001010000000000b8090f000000000000000000800800000000000040000000000001000000080000000000000000000401080000000000')
        raw=('BEGIN kind=native mode=normal-expiry pid=5406837\n'
             'READY provider=5410934 endpoint=/dev/nbt_lookup_metadata.5410934 backing=/ramdisk/mm/.nbt-lookup-metadata.5410934/dummy-body.bin\n'
             'STAT_FRAME policy=7 msglen=56 capacity=2056 offset=0 captured=56 clipped=0 hex='+failed.hex()+'\n'
             'HELPER exit=1 accepted=0 opens=0 stats=0 refused=1 last_policy=7 subtype=1 flags=2176 msglen=56 backing=preserved\n'
             'STOP phase=metadata-control errno_snapshot=13 fixtures=preserved-if-created\n').encode()
        self.reject(raw,program=1,transport=1)
        self.reject(raw,program=0,transport=0)

    def test_zero_actual_statuses_and_empty_stderr_mandatory(self):
        for value in (None,True,'0',1,137,255,-14):
            self.reject(program=value);self.reject(transport=value)
        self.reject(stderr=b'warning')

    def test_every_deletion_duplication_or_adjacent_swap_rejects(self):
        lines=SYNTHETIC.splitlines(keepends=True)
        for i in range(len(lines)):
            self.reject(b''.join(lines[:i]+lines[i+1:]))
            self.reject(b''.join(lines[:i]+[lines[i]]+lines[i:]))
            if i+1<len(lines):
                changed=list(lines);changed[i],changed[i+1]=changed[i+1],changed[i]
                self.reject(b''.join(changed))

    def test_every_truncation_rejects(self):
        for i in range(len(SYNTHETIC)):self.reject(SYNTHETIC[:i])

    def test_hidden_bytes_and_oversize_reject(self):
        for raw in (b'x'*16385,SYNTHETIC+b'\0',SYNTHETIC.replace(b'HELD',b'\xffHELD'),
                    SYNTHETIC.replace(b'HELD',b'\0HELD'),SYNTHETIC.replace(b'\n',b'\r\n')):
            self.reject(raw)

    def test_bad_identity_mode_revision_or_timing_rejects(self):
        for old,new in ((b'pid=123',b'pid=456'),(b'pid=123',b'pid=2147483648'),
                        (b'REAPED provider=456',b'REAPED provider=457'),
                        (b'kind=native',b'kind=host-standin'),(b'normal-expiry',b'forced-death'),
                        (b'lookup-metadata-2',b'lookup-dummy-2'),
                        (b'elapsed_ms=10100',b'elapsed_ms=9999'),(b'elapsed_ms=10100',b'elapsed_ms=25000')):
            self.reject(SYNTHETIC.replace(old,new))

    def test_omitted_or_clipped_frame_cannot_pass(self):
        for old,new in ((b'policy=0 msglen',b'policy=7 msglen'),(b'msglen=56',b'msglen=55'),
                        (b'capacity=2056',b'capacity=56'),(b'capacity=2056',b'capacity=2057'),
                        (b'offset=0 captured',b'offset=1 captured'),(b'captured=56',b'captured=128'),
                        (b'clipped=0',b'clipped=1')):
            self.reject(SYNTHETIC.replace(old,new))

    def test_all_meaningful_frame_byte_mutations_reject(self):
        meaningful=set(range(56))-set(range(8,20))-set(range(41,48))
        for offset in meaningful:
            changed=bytearray(FRAME);changed[offset]^=1
            self.reject(SYNTHETIC.replace(FRAME.hex().encode(),bytes(changed).hex().encode()))

    def test_opaque_padding_and_routing_fields_do_not_grant_authorization(self):
        changed=bytearray(FRAME)
        for offset in list(range(8,20))+list(range(41,48)):changed[offset]^=0xff
        raw=SYNTHETIC.replace(FRAME.hex().encode(),bytes(changed).hex().encode())
        self.assertEqual(self.check(raw)['decision'],'ACCEPT')

    def test_counts_require_both_types_and_sum_but_not_exact_cardinality(self):
        for old,new in ((b'accepted=3',b'accepted=2'),(b'opens=2',b'opens=0'),
                        (b'stats=1',b'stats=0'),(b'refused=0',b'refused=1'),
                        (b'HELPER exit=0',b'HELPER exit=1')):
            self.reject(SYNTHETIC.replace(old,new))
        raw=SYNTHETIC.replace(b'accepted=3 opens=2 stats=1',b'accepted=4 opens=2 stats=2')
        self.assertEqual(self.check(raw)['decision'],'ACCEPT')

    def test_candidate_then_stop_or_signal_rejects(self):
        self.reject(SYNTHETIC+b'STOP phase=final-clock\n')
        self.reject(program=-14)


if __name__=='__main__':unittest.main()
