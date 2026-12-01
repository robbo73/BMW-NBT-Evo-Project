# Accepted metadata normal-expiry capture — 1 December 2026

The new original capture is now verified, including its actual zero-byte
stderr file. The unchanged reviewed assessor and client both reproduce
ACCEPT. This completes the dummy metadata/held-file normal-expiry control;
no repeat of this test is needed. It does not establish HMI or live RPM.

## Original evidence and verification

Owner archive `nbt-metadata-auth-results-ebpqm8t5.tar.gz`: 1311 bytes, SHA-256
`cc15e09845528bb330fe29518534223dffa19ad295a11c7004627772992ca59d`.
It contains exactly four expected ordinary files and one directory, no links,
unsafe paths or unexpected members. The three individually supplied files
are byte-identical to their corresponding archive members.

- `ssh.stdout.raw`: 965 bytes, SHA-256
  `313fb0ccdc7ffc9756994a541e47bf6cf446e45c636a8230988f54c338720727`.
- `capture.log`: 930 bytes, exactly stdout without its final status-0 trailer.
- `ssh.stderr.raw`: zero bytes, SHA-256
  `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`.
- `result.json`: 1078 bytes; all recorded raw lengths/hashes and derived
  assessment fields agree with the supplied originals.

The owner separately confirmed the empty stderr size before providing the
archive. The archive now supplies the original empty file directly: no
stream is missing or substituted, and no stderr was stripped or ignored.
The real program and SSH statuses both report 0; the raw shell trailer and
saved transport-status agreement are consistent. The exact frozen assessor
and authentication-updated capture client are unchanged for reassessment.

Start time `2026-12-01T04:08:30.742834+00:00`, 15:08 on 1 December in Sydney.
Client `metadata-capture-auth-1`; native revision `lookup-metadata-2`.
Executable SHA-256
`28cdb11b7289749644e40be2fe165a759fecd6bef5c4602153d284e0fec8b50a`.
Parent PID 3637363, helper PID 3641460. Elapsed native time **10119 ms**.

## Verified normal-path records

All thirteen ordered success records and their numeric/identity bounds pass:

1. Metadata before expiry reports the exact 586-byte 0444 backing identity.
2. Raw and unbuffered-stdio handles pass their 100-byte control state.
3. First stat request: policy 0, 56 copied/captured bytes, context capacity
   2056, offset 0, no clipping. Independent header/path/tail decoding passes.
4. Helper exit 0, three accepted lookups (two opens, one stat), zero refusals,
   followed by reaping that same helper with expected exit 0.
5. New open and stat after helper expiry each report ENOENT (2).
6. Both held handles report successful full 586-byte access, raw seek and
   unbuffered-stdio tell/seek/read, then successful closes.
7. Exact-owned backing file and fixture directory cleanup is reported.
8. Revision-2 completion candidate and genuine capture statuses pass the gate.

The lookup counts alone do not establish descriptor identity; the reviewed
program's separate identity/data controls are part of the record sequence.
The normal-path records do not certify unlogged state or emergency paths.
The observed 2056 context capacity agrees with the [captured libc allocation
review](2026-12-01-lookup-metadata-vehicle-results.md).

## Limits and next work

This distinct run has a clean accepted capture. The earlier failed-capacity
capture and the later authentication-contaminated capture remain unchanged
as REJECT; neither was reclassified or replaced.

No further BMW command is needed for this completed control. Continue offline
review of the remaining XML/resource admission, supported scan/trigger and
recovery gates before any HMI exposure. Discovery expiry does not unload HMI
code or solve the earlier framework crashes. Directory enumeration, actual
XML parsing, native app creation, CDS callbacks, live RPM and abnormal-death
recovery remain separate unverified work. No new binary/source edit, BMW
rerun or GitHub push occurred during this verification. GitHub consolidation
remains deferred to the owner's end-of-day instruction.

[Original-file and strict reassessment audit](evidence/2026-12-01-lookup-metadata-auth-vehicle-audit.json)
