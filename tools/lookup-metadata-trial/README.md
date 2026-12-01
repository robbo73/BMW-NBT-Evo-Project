# Separate dummy metadata redirect trial: Ubuntu preparation

This cross-builds one new C-only executable for offline review. It extends
the reviewed normal-expiry helper/client pattern with a stat control and
the complete stat-frame validator. The working ordinary-open source and
binary remain unchanged. No car command is supplied by this preparation.

From the frozen prep root on Ubuntu:

```sh
bash tools/lookup-metadata-trial/build_review.sh
```

The build verifies source pins, runs 12 operation-policy, 19 frame/context
and 46 integration/reply/gate tests, then uses the existing QNX Docker
toolchain to build the new ARM ELF and save preprocessing/assembly/readelf
outputs for review. It never executes the ARM result. Only this preparation
is mounted read-only, with a separate fresh output directory. It does not
mount/edit milestone-7 or replace another binary/library. Upload the printed
`~/nbt-lookup-metadata-review.*.tar.gz`; private SDK/ELF output stays out of Git.

## Revision-2 native behavior and current evidence

Default/help and invalid arguments create nothing. Only --normal-expiry is
implemented. The fixed new names are:

- RAM directory `/ramdisk/mm/.nbt-lookup-metadata.<own helper PID>`;
- ordinary 0444 `dummy-body.bin`, 586 known bytes, inside that owned directory;
- process-owned lookup `/dev/nbt_lookup_metadata.<own helper PID>`.

The parent checks its helper's exact backing identity and bytes, then calls
stat through the lookup. That metadata must identify the same owned regular
file, mode, UID, device/inode, link count and size. It then opens raw and
unbuffered stdio handles, verifies both identities/control bytes, and waits
for normal helper expiry. The helper detaches before printing its snapshot
and counters. After exact reaping and namespace absence, both new open and
stat must fail with ENOENT. The two held handles must still seek/read all
586 bytes and close successfully. Backing cleanup happens only afterward,
with the original identity checks.

No plugin root, XML/manifest, shared-library loading, HMI operation/restart,
CDS subscription, ECU or RPM request is involved. Namespace/path checks are
best effort, not atomic protection against another root process replacing
files. A process-owned name is detached by its own registration ID, never
unlinked by an unrelated process.

## Callback boundary and diagnostics

The new callback accepts either the reviewed complete stat profile or an
exact 41-byte ordinary read-only empty-path OPEN with spare receive capacity.
Other operations refuse. Stat validation is exactly the already-reviewed
parser/SDK wrapper; it is not loosened to allow generic combined requests.
Before returning a link reply, the callback checks request limits and the
backing file identity/mode. It does not implement an OCB or data service.

It captures at most the first 128 bounded bytes of the first combined request,
including refusals. The callback performs no stdout I/O. After detachment,
a single STAT_FRAME record reports actual copied count, allocated capacity,
offset, policy, clipped flag and captured hex, followed by helper counters.
If the native frame differs from the candidate profile, the parent's stat
control fails and the result remains a failure. Preserve diagnostics; do
not adjust checks on the car or retry toward ACCEPT.

The successful gate requires an unclipped 56-byte first stat frame, independently
decoded in Python, plus the complete thirteen-record native sequence,
consistent bounded open/stat counters, helper exit/reap, exact identity/data
controls and cleanup. A provisional RESULT line alone is insufficient.
The gate also requires actual integer program/transport exit 0 and empty
stderr. The gate executes nothing and reads no files; a future capture
client must supply genuine observed statuses and verify local/RAM pins.
No ready vehicle execution/capture package is included here.

## Lifetime and failure limits

Child/parent alarms remain 15/25 seconds; normal service lease is ten seconds.
The alarm remains active through output, cleanup and the post-write deadline
check. Child ownership ends only on an exact wait result or ECHILD; other
wait errors retain it for bounded abort. Only that unreaped child can be
signalled. Aborts preserve remaining backing fixtures. Parent death leaves
the helper's own timer and ordinary backing data; that behavior is still
unverified for this new binary on QNX. No forced-death mode is implemented.

The old ordinary-open normal-expiry result does not establish new metadata
forwarding. This new frame, resmgr handling, stat result and post-expiry
behavior remain native questions. A successful dummy result would still not
establish directory enumeration, a supported HMI scan/recovery trigger,
XML/resource admission, stable custom loading or live RPM.

## Offline tests

Seventeen Linux controller cases exercise normal symlink stand-in flow, stat
errors/wrong identity, backing mismatch, helper failure/absence, closed or
blocked output, wait ownership, parent death and a late clock error after
the provisional candidate. A symlink is explicitly not QNX redirection.
Eleven callback cases exercise the real callback, policies and SDK-wrapper
body with fixture types, including mutation/truncation/refusal, reply/status
integrity, bounded snapshots, unconfigured srcmsglen and completely blocked
stdout. The 27 actual SDK layout assertions are excluded from the host
fixture wrapper copy and remain active in the target compilation; those
fixtures cannot certify the ARM ABI.

Three new fixed-reply checks verify the new prefix, PID bounds and refusal
without output changes. Eleven pure assessor cases use labelled synthetic
records and independently decode the first stat frame; omissions, changes,
wrong exits or contradictory completion cannot pass. The 29 dependency
policy tests also run. No host test connects to a car or runs QNX/ARM code.

### Host stat interception correction

The first owner attempt stopped in the host suite: the two stat fault
injections were bypassed and the normal stand-in path completed. The
original --wrap=stat seam depended on a particular exported libc symbol.
Headers can forward stat through another symbol, so that seam was not
portable. The exact Ubuntu forwarding symbol was not captured.

Controller tests now compile test_support/host_trial.c, which includes the
system declarations first and maps only stat function calls to an explicit
host hook. Struct types and the native metadata_trial.c are unchanged. Each
failure test requires a marker proving that its hook actually ran. A
large-file/fortified build forcibly routes ordinary stat through a different
header symbol, verifies the normal path, then verifies both injected faults.
That regression works independently of the host's own libc symbol choices.

The target cross-build still compiles metadata_trial.c directly. Neither
host shim nor forwarding fixture is among its inputs, and target ELF checks
reject their symbol/marker strings. That host-hook correction brought the metadata suite to 42 cases and 71 combined checks before the capacity revision below. No QNX source, policy or native behavior was
changed to accommodate a failing host test.

## Revision 2: bounded context-capacity correction

The first revision-1 vehicle trial was refused before metadata forwarding:
the received frame was exactly 56 bytes, but QNX reported a context capacity
of 2056. The parser incorrectly capped it at the requested 2048-byte size.
The original result remains REJECT; backing fixtures were preserved.

The captured car libc explains the eight-byte difference: resmgr_attach uses
requested + 0x5c + nparts*8 for the allocation, while context_alloc positions
the message at 0x54 + nparts*8. For a 2048-byte request and one part this
exposes capacity 2056. Twenty-seven instruction checks and two resolved PLT
bindings support that calculation.

The upper bound is now 2056, while the exact 56-byte frame, spare-capacity
requirement, operation fields, identity checks, alarms and cleanup remain.
The resource request stays 2048. Four added SDK assertions check IOV size 8,
context IOV offset 84, context size 92 and requested-size field offset 8;
27 SDK assertions now compile in the target. The gate accepts only complete
revision-2 success and capacity at most 2056. It still rejects the original
failure even if someone substitutes zero statuses.

Two new frame, two callback and two assessor regressions raise the combined
host count to 77: 12 tail-policy, 19 frame/context and 46 integration/reply/gate.
The callback test actually allocates enough storage for its simulated
capacity; these host tests do not establish QNX forwarding. The Ubuntu
script also saves corrected parser and SDK assembly plus SDK preprocessing.
No new target ELF or Chromebook package is supplied by this preparation.
Do not run the old revision-1 package again.


## Subsequent native evidence — 1 December

The [clean authentication-client capture](../../docs/2026-12-01-lookup-metadata-auth-vehicle-results.md)
is now verified from all four original files. The unchanged gate/client
reproduce ACCEPT in 10119 ms with zero-byte stderr: stat identity, helper
expiry, refusal of new open/stat, continued held-file access and exact cleanup
are recorded. Earlier failed-capacity and password-warning captures retain
REJECT. The preparation/history sections above describe stages before this
final result. No repeat is requested, and no HMI/XML/CDS/RPM or abnormal-death
claim follows from the successful normal dummy control.
