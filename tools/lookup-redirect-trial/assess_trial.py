"""Pure gate for a complete revision-2 native normal-expiry capture.

The future capture controller must supply actual program/transport statuses
and both output streams. This module executes nothing and reads no files.
"""
import re


def assess_normal(stdout, *, program_exit, transport_exit, stderr):
    report = {
        'decision': 'REJECT', 'reasons': [],
        'scope': 'native lookup-dummy-2 normal expiry only',
        'native_RPM_or_HMI_verified': False,
    }

    def reject(reason):
        report['reasons'].append(reason)
        return report

    if type(program_exit) is not int or type(transport_exit) is not int:
        return reject('Actual integer program and transport exit statuses are required')
    if program_exit != 0 or transport_exit != 0:
        return reject('Program and transport must both exit 0')
    if type(stdout) is not bytes or type(stderr) is not bytes or stderr:
        return reject('Separate byte streams and empty stderr are required')
    if not 1 <= len(stdout) <= 16384 or not stdout.endswith(b'\n'):
        return reject('Incomplete or oversized stdout')
    if any(c > 126 or (c < 32 and c != 10) for c in stdout):
        return reject('Stdout must be plain ASCII lines without hidden control bytes')
    lines = stdout.decode('ascii').splitlines()
    if len(lines) != 10 or any(len(line) > 511 for line in lines):
        return reject('Complete ordered ten-record capture is required')
    pid = r'[1-9][0-9]{0,9}'
    patterns = [
        r'BEGIN kind=native mode=normal-expiry pid=(?P<parent>'+pid+r')',
        r'READY provider=(?P<provider>'+pid+r') endpoint=/dev/nbt_lookup_redirect\.(?P=provider) '
        r'backing=/ramdisk/mm/\.nbt-lookup-redirect\.(?P=provider)/dummy-body\.bin',
        r'HELD raw_offset=100 stdio=unbuffered identity=backing',
        r'HELPER exit=(?P<helper_exit>[0-9]+) accepted=(?P<accepted>[0-9]+) '
        r'refused=(?P<refused>[0-9]+) last_policy=(?P<policy>[0-9]+) '
        r'subtype=(?P<subtype>[0-9]+) flags=(?P<flags>[0-9]+) '
        r'msglen=(?P<msglen>[0-9]+) backing=preserved',
        r'REAPED provider=(?P<reaped>'+pid+r') expected=exit0',
        r'NEW_OPEN refused errno=2',
        r'RAW_AFTER bytes=586 seek=0 close=0',
        r'STDIO_AFTER bytes=586 tell=586 close=0 unbuffered=yes',
        r'CLEANED backing=exact-owned-file directory=exact-owned-directory',
        r'RESULT candidate=complete revision=lookup-dummy-2 kind=native '
        r'mode=normal-expiry elapsed_ms=(?P<elapsed>[0-9]+)',
    ]
    fields = {}
    for number, (line, pattern) in enumerate(zip(lines, patterns), 1):
        match = re.fullmatch(pattern, line)
        if not match:
            return reject('Unexpected, missing or reordered record %d' % number)
        fields.update({k: int(v) for k, v in match.groupdict().items()})
    if not all(1 < fields[k] <= 2147483647 for k in ('parent', 'provider', 'reaped')):
        return reject('PID outside reviewed bounds')
    if fields['parent'] == fields['provider'] or fields['provider'] != fields['reaped']:
        return reject('Provider ownership/path/reap identity disagrees')
    if (fields['helper_exit'] != 0 or fields['refused'] != 0 or fields['policy'] != 0
            or fields['subtype'] != 2 or fields['flags'] != 1
            or not 1 <= fields['accepted'] <= 32
            or not 41 <= fields['msglen'] <= 2147483647):
        return reject('Helper result is outside the reviewed readonly-open profile')
    if not 10000 <= fields['elapsed'] < 25000:
        return reject('Native normal-expiry elapsed time outside reviewed bounds')
    report.update({
        'decision': 'ACCEPT', 'parent_pid': fields['parent'],
        'provider_pid': fields['provider'], 'elapsed_ms': fields['elapsed'],
        'accepted_lookups': fields['accepted'],
        'exactly_two_lookups_observed': fields['accepted'] == 2,
        'lookup_count_is_not_descriptor_identity_proof': True,
    })
    return report
