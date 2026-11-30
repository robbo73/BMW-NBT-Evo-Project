"""All native-looking records here are synthetic; no vehicle data."""
import unittest
from assess_trial import assess_normal

SYNTHETIC = b'''BEGIN kind=native mode=normal-expiry pid=123
READY provider=456 endpoint=/dev/nbt_lookup_redirect.456 backing=/ramdisk/mm/.nbt-lookup-redirect.456/dummy-body.bin
HELD raw_offset=100 stdio=unbuffered identity=backing
HELPER exit=0 accepted=2 refused=0 last_policy=0 subtype=2 flags=1 msglen=41 backing=preserved
REAPED provider=456 expected=exit0
NEW_OPEN refused errno=2
RAW_AFTER bytes=586 seek=0 close=0
STDIO_AFTER bytes=586 tell=586 close=0 unbuffered=yes
CLEANED backing=exact-owned-file directory=exact-owned-directory
RESULT candidate=complete revision=lookup-dummy-2 kind=native mode=normal-expiry elapsed_ms=10025
'''


class Assessment(unittest.TestCase):
    def check(self, raw=SYNTHETIC, program=0, transport=0, err=b''):
        return assess_normal(raw, program_exit=program, transport_exit=transport, stderr=err)

    def reject(self, raw=SYNTHETIC, **kwargs):
        result = self.check(raw, **kwargs)
        self.assertEqual(result['decision'], 'REJECT')
        self.assertTrue(result['reasons'])

    def test_complete_synthetic_native_profile_accepts(self):
        result = self.check()
        self.assertEqual(result['decision'], 'ACCEPT')
        self.assertEqual(result['accepted_lookups'], 2)
        self.assertFalse(result['native_RPM_or_HMI_verified'])

    def test_lookup_count_is_reported_without_inventing_exact_two_proof(self):
        result = self.check(SYNTHETIC.replace(b'accepted=2', b'accepted=1'))
        self.assertEqual(result['decision'], 'ACCEPT')
        self.assertFalse(result['exactly_two_lookups_observed'])
        self.assertTrue(result['lookup_count_is_not_descriptor_identity_proof'])

    def test_both_actual_exit_statuses_are_mandatory(self):
        for bad in (None, True, '0', 1, 137, -14):
            self.reject(program=bad)
            self.reject(transport=bad)

    def test_every_record_deletion_duplication_or_adjacent_swap_refuses(self):
        lines = SYNTHETIC.splitlines(keepends=True)
        for i in range(len(lines)):
            self.reject(b''.join(lines[:i]+lines[i+1:]))
            self.reject(b''.join(lines[:i]+[lines[i]]+lines[i:]))
            if i+1 < len(lines):
                changed = list(lines)
                changed[i], changed[i+1] = changed[i+1], changed[i]
                self.reject(b''.join(changed))

    def test_every_truncation_refuses(self):
        for i in range(len(SYNTHETIC)):
            self.reject(SYNTHETIC[:i])

    def test_bad_helper_fields_and_counts_refuse(self):
        for old, new in ((b'exit=0', b'exit=1'), (b'accepted=2', b'accepted=0'),
                         (b'accepted=2', b'accepted=33'), (b'refused=0', b'refused=1'),
                         (b'last_policy=0', b'last_policy=1'), (b'subtype=2', b'subtype=1'),
                         (b'flags=1', b'flags=0'), (b'msglen=41', b'msglen=40')):
            self.reject(SYNTHETIC.replace(old, new))

    def test_identity_disagreements_refuse(self):
        for old, new in ((b'pid=123', b'pid=456'), (b'pid=123', b'pid=2147483648'),
                         (b'REAPED provider=456', b'REAPED provider=457'),
                         (b'redirect.456', b'redirect.457')):
            self.reject(SYNTHETIC.replace(old, new))

    def test_mode_kind_revision_and_elapsed_bounds_refuse(self):
        for old, new in ((b'kind=native', b'kind=host-standin'),
                         (b'normal-expiry', b'forced-death'),
                         (b'lookup-dummy-2', b'lookup-dummy-1'),
                         (b'elapsed_ms=10025', b'elapsed_ms=9999'),
                         (b'elapsed_ms=10025', b'elapsed_ms=25000')):
            self.reject(SYNTHETIC.replace(old, new))

    def test_malformed_hidden_bytes_or_stderr_refuse(self):
        for bad in (None, SYNTHETIC.decode(), b'x'*16385,
                    SYNTHETIC+b'\0', SYNTHETIC.replace(b'HELD', b'\xffHELD'),
                    SYNTHETIC.replace(b'HELD', b'\0HELD'),
                    SYNTHETIC.replace(b'\n', b'\r\n')):
            self.reject(bad)
        self.reject(err=b'error\n')

    def test_candidate_then_stop_signal_or_legacy_pass_cannot_accept(self):
        self.reject(SYNTHETIC+b'STOP phase=final-clock\n')
        self.reject(program=-14)
        self.reject(SYNTHETIC.replace(b'RESULT candidate=complete', b'PASS:'))


if __name__ == '__main__':
    unittest.main()
