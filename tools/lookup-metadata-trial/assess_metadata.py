"""Pure gate for complete lookup-metadata-2 native normal-expiry captures."""
import re
import struct


def assess_normal(stdout, *, program_exit, transport_exit, stderr):
    report={'decision':'REJECT','reasons':[],
            'scope':'native lookup-metadata-2 normal expiry only',
            'live_RPM_or_HMI_verified':False}
    def reject(reason):
        report['reasons'].append(reason)
        return report
    if type(program_exit) is not int or type(transport_exit) is not int:
        return reject('Actual integer program and transport statuses required')
    if program_exit != 0 or transport_exit != 0:
        return reject('Program and transport must both exit 0')
    if type(stdout) is not bytes or type(stderr) is not bytes or stderr:
        return reject('Separate byte streams and empty stderr required')
    if not 1<=len(stdout)<=16384 or not stdout.endswith(b'\n'):
        return reject('Incomplete or oversized stdout')
    if any(c>126 or (c<32 and c!=10) for c in stdout):
        return reject('Plain ASCII records without hidden bytes required')
    lines=stdout.decode('ascii').splitlines()
    if len(lines)!=13 or any(len(line)>511 for line in lines):
        return reject('Complete ordered thirteen-record profile required')
    pid=r'[1-9][0-9]{0,9}'
    patterns=[
        r'BEGIN kind=native mode=normal-expiry pid=(?P<parent>'+pid+r')',
        r'READY provider=(?P<provider>'+pid+r') endpoint=/dev/nbt_lookup_metadata\.(?P=provider) '
        r'backing=/ramdisk/mm/\.nbt-lookup-metadata\.(?P=provider)/dummy-body\.bin',
        r'STAT_BEFORE bytes=586 mode=0444 identity=backing',
        r'HELD raw_offset=100 stdio=unbuffered identity=backing',
        r'STAT_FRAME policy=0 msglen=56 capacity=(?P<capacity>[0-9]+) offset=0 captured=56 clipped=0 hex=(?P<hex>[0-9a-f]{112})',
        r'HELPER exit=0 accepted=(?P<accepted>[0-9]+) opens=(?P<opens>[0-9]+) stats=(?P<stats>[0-9]+) '
        r'refused=0 last_policy=0 subtype=2 flags=1 msglen=41 backing=preserved',
        r'REAPED provider=(?P<reaped>'+pid+r') expected=exit0',
        r'NEW_OPEN refused errno=2',
        r'STAT_AFTER refused errno=2',
        r'RAW_AFTER bytes=586 seek=0 close=0',
        r'STDIO_AFTER bytes=586 tell=586 close=0 unbuffered=yes',
        r'CLEANED backing=exact-owned-file directory=exact-owned-directory',
        r'RESULT candidate=complete revision=lookup-metadata-2 kind=native mode=normal-expiry elapsed_ms=(?P<elapsed>[0-9]+)',
    ]
    fields={}
    for number,(line,pattern) in enumerate(zip(lines,patterns),1):
        match=re.fullmatch(pattern,line)
        if not match:return reject('Unexpected, missing or reordered record %d'%number)
        fields.update(match.groupdict())
    numbers={key:int(value) for key,value in fields.items() if key!='hex'}
    if not all(1<numbers[k]<=2147483647 for k in ('parent','provider','reaped')):
        return reject('PID outside reviewed bounds')
    if numbers['parent']==numbers['provider'] or numbers['provider']!=numbers['reaped']:
        return reject('Ownership/path/reap identities disagree')
    if not 56<numbers['capacity']<=2056:
        return reject('Snapshot receive capacity cannot establish the complete frame')
    if (not 1<=numbers['opens']<=31 or not 1<=numbers['stats']<=31
            or numbers['accepted']!=numbers['opens']+numbers['stats'] or numbers['accepted']>32):
        return reject('Helper counts do not match bounded open/metadata controls')
    if not 10000<=numbers['elapsed']<25000:
        return reject('Elapsed time outside native normal-expiry bounds')
    frame=bytes.fromhex(fields['hex'])
    # Independent SDK-format decode; routing/reply words and padding are opaque.
    expected={0:('<H',0x100),2:('<H',1),4:('<I',0),20:('<I',0x880),24:('<I',0),
              28:('<H',0x40),30:('<H',0),32:('<H',0),34:('<H',1),
              36:('B',0),37:('B',0),38:('<H',8)}
    if any(struct.unpack_from(fmt,frame,offset)[0]!=value for offset,(fmt,value) in expected.items()):
        return reject('First metadata frame header differs from the reviewed stat profile')
    if frame[40]!=0 or frame[48:]!=struct.pack('<HHI',0x104,8,0):
        return reject('First metadata frame path or operation differs from the reviewed stat profile')
    report.update(decision='ACCEPT',parent_pid=numbers['parent'],provider_pid=numbers['provider'],
                  elapsed_ms=numbers['elapsed'],accepted_lookups=numbers['accepted'],
                  open_lookups=numbers['opens'],stat_lookups=numbers['stats'],
                  first_stat_frame_bytes=len(frame),first_stat_frame_header_and_tail_match=True,
                  receive_capacity=numbers['capacity'],counts_are_not_descriptor_identity_proof=True)
    return report
