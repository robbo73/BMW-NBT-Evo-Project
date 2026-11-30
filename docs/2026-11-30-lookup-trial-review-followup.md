# Lookup trial review: revision-2 corrections — 30 November 2026

The owner supplied Claude's read-only review of commit 2f207cd. Its three
primary findings are addressed in source before any vehicle run. The old
19,047-byte executable remains a historical reviewed build, not the version
to use for a future trial. No BMW execution occurred during this follow-up.

## Sender length: independently confirmed channel flags

The review cites the QNX _msg_info rule that srcmsglen is valid only with
_NTO_CHF_SENDER_LEN. Offline disassembly of the exact captured car libc
independently confirms the dispatch path creates channels without that bit:

- dispatch_create at 0x3086c supplies chid=-1 and flags=0 to
  dispatch_create_channel, resolved through its imported call stub.
- The new-channel branch in _dispatch_attach tests the unset channel at
  0x3066c–0x30674, loads flags 0x0a or 0x4a at 0x30688/0x3068c, and calls
  ChannelCreate through the verified stub at 0x30690.
- The captured SDK defines SENDER_LEN as 0x20. Neither flag value includes
  it. Eight instruction checks and two call relocations verify this trace.

The revised callback does not read srcmsglen, including for diagnostics.
It bounds parsing by valid received msglen and allocated message capacity.
Tests vary srcmsglen through zero, short, negative and very large values
while a valid readonly request continues to produce the same bounded reply.
Truncated msglen/capacity still refuses. Invalid contexts are counted as
refusals without changing the reply status or IOV.

## Forwarding scope and callback I/O

The pure policy now accepts only _IO_CONNECT_OPEN with exactly _IO_FLAG_RD.
COMBINE and COMBINE_CLOSE are rejected even with readonly-looking flags:
their attached I/O message might request chmod or another metadata change.
The tests include a combined request with trailing I/O bytes. Future metadata
support requires a separate reviewed operation parser; it is not inferred
from an open redirect.

The connect callback performs no stdout I/O. It updates counters and returns
the reply; summary output occurs after detachment. A regression exercises
both accepted and refused callbacks while stdout is completely full. SIGTERM
now requests graceful helper shutdown so an abort can detach and preserve
diagnostics. The helper's independent terminating SIGALRM remains unchanged.
QNX unblock/signal behavior still requires native observation; no new hard
runtime guarantee follows from the host test.

## Completion evidence and counts

The executable emits RESULT candidate=complete with revision lookup-dummy-2,
then retains its post-write clock/deadline check. It no longer prints PASS.
A clock failure after that write produces a nonzero result and STOP; signal
termination may leave a candidate line but cannot satisfy the external gate.

The pure assess_trial.py gate requires the complete ordered ten-record
native normal-expiry profile, empty stderr, and actual integer program and
transport exit statuses of zero. It rejects missing/duplicate/reordered or
truncated records, hidden bytes, contradictory completion, wrong identities,
bad helper fields and wrong timing/mode/revision. It executes nothing and
reads no files. A future transport/capture controller must supply the actual
statuses and perform package/RAM hash verification; manual status assertions
or candidate text alone are not accepted vehicle evidence.

Helper lookup counts are reported explicitly, including whether exactly two
were observed. No exactly-two condition is invented before observing QNX
library behavior. The tested claim is that both held descriptors match the
backing file and survive helper exit; the C client checks those identities
independently. The gate is for normal expiry only. Forced-death counts and
capture need a separate profile and are not accepted by this gate.

## Verification and remaining action

All 44 included host checks pass: nine reply/policy, ten callbacks, fifteen
control/fault tests and ten gate tests. Gate fixtures are explicitly
synthetic; callback types and Linux symlink stand-ins are not QNX IPC/ABI
emulation. Ownership, retained backing data and unbuffered stdio checks
remain intact. The source-only revision-2 preparation requires a fresh owner
QNX build and ELF/import review; no target execution/capture package is
supplied. Milestone-7, hidden stages, real XML, HMI and CDS/RPM are unchanged.

The derived [audit](evidence/2026-11-30-lookup-trial-r2-review.json) records
the pasted-review hash, independent channel trace, source/test pins and
preparation artifact. Original libc and disassembly remain outside Git.

## Owner build follow-up

The [revision-2 Ubuntu build review](2026-11-30-lookup-trial-r2-ubuntu-results.md)
now verifies all 44 owner host tests, frozen source/output pins, the revised
ARM callback/policy and libc-only import coverage. The fresh build
requirement above is complete; no repeat build is needed. Native redirect
and held-file survival remain untested, and no vehicle capture package has
yet been supplied.
