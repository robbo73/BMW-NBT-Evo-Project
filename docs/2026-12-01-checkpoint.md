# Consolidated handover — 1 December 2026

The initial 1 December consolidation covered findings after commit
`22b416db80fe8a9c711cf9bba2c07067b1b59d78` (verified revision-2 ordinary-open
lookup build). The subsequent owner-supplied diagnostic report is added below.
This handover preserves both progress and rejected evidence. **Head-unit-native/adapter-free B58
RPM has not been demonstrated; HMI activation/custom-library trials remain
paused.** The accepted experiments below are separate C-only dummy controls.

## Verified changes since the last update

| Area | Result and scope | Details |
| --- | --- | --- |
| Ordinary-open lookup redirect | Accepted native normal-expiry capture in 10117 ms. New open fails after helper expiry; held raw/unbuffered stdio handles retain backing access; exact cleanup, program/SSH 0 | [Vehicle result](2026-11-30-lookup-redirect-vehicle-results.md), [client package](2026-11-30-lookup-trial-chromebook-package.md) |
| Metadata and scanner trace | Captured libc stat uses a separate combined request. An internal addPlugins path is identified, but no supported external scan trigger is established | [Metadata/scan follow-up](2026-11-30-xml-discovery-metadata-followup.md) |
| Stat operation and complete frame | Exact eight-byte _IO_STAT policy plus complete 56-byte message/context validation. Owner SDK/assembly output verifies offsets and boundaries | [Tail-policy build](2026-11-30-lookup-stat-ubuntu-results.md), [frame build](2026-11-30-lookup-stat-frame-ubuntu-results.md) |
| Metadata host injection | First owner run exposed bypassed stat fault injections. Explicit host-only stat interception and forwarded/fortified regression fixed the test harness without altering native source for that fix | [Host fix](2026-11-30-lookup-metadata-host-fix.md), [first owner build](2026-11-30-lookup-metadata-ubuntu-results.md) |
| First native metadata attempt | REJECT: actual context capacity 2056 exceeded the candidate 2048 cap; first request refused before metadata/held-file controls | [Original result](2026-12-01-lookup-metadata-vehicle-results.md) |
| Bounded capacity revision 2 | Captured allocator/context arithmetic explains the extra eight bytes. Upper cap becomes 2056; request stays 2048, frame stays exactly 56. Owner build passes 77 tests and 27 SDK assertions; all 58 strong import names covered in captured libc | [Preparation](2026-12-01-lookup-metadata-capacity-preparation.md), [build review](2026-12-01-lookup-metadata-capacity-ubuntu-results.md) |
| Second native metadata capture | All thirteen native success-profile records match in 10021 ms, but formal capture remains REJECT because stderr contains exactly two password-retry messages | [Qualified record review](2026-12-01-lookup-metadata-r2-vehicle-results.md) |
| Authentication client | One password prompt per SSH connection, no method fallback/shared connection/automatic retry. No filtering of stderr; native binary and strict assessor unchanged. Owner Chromebook passed all 44 offline checks | [Client update](2026-12-01-lookup-metadata-auth-client.md), [source/instructions](../tools/lookup-metadata-client/README.md) |
| Final native metadata capture | Distinct clean run: program/SSH 0, zero-byte stderr, exact first frame and thirteen ordered records, helper expiry, new open/stat ENOENT, held-file access and cleanup in 10119 ms. Four original files verified; unchanged gate/client reproduce ACCEPT | [Accepted original capture](2026-12-01-lookup-metadata-auth-vehicle-results.md) |

## What the final accepted control establishes

The exact received stat frame is 56 bytes with context capacity 2056, valid
header/path and one non-chained _IO_STAT tail. Before expiry, metadata reports
the same 586-byte 0444 backing identity. After normal helper exit/reaping,
new open and stat fail with ENOENT, while already-open raw and unbuffered-stdio
handles retain full seek/read/close access. Cleanup of the exact-owned file
and directory completes. Lookup counters alone are not descriptor identity
proof; the separate reviewed identity/data controls are also required.

The reviewed native executable remains 21416 bytes, SHA-256
`28cdb11b7289749644e40be2fe165a759fecd6bef5c4602153d284e0fec8b50a`.
Native revision `lookup-metadata-2`; client `metadata-capture-auth-1`.
The final original archive is SHA-256
`cc15e09845528bb330fe29518534223dffa19ad295a11c7004627772992ca59d`.
The full source/output/artifact hashes are in the linked evidence notes.
Neither earlier rejected capture was sanitised, reclassified or overwritten.

## What remains unresolved

- Directory enumeration, real XML/manifest/resource parsing, app admission,
  native app creation and CDS callbacks are not exercised by these controls.
- No supported external scan/recovery route is established. Discovery expiry
  prevents new lookups; it does not unload HMI code or undo loaded objects.
- Normal helper expiry does not verify forced death, emergency timers or
  guard-death recovery in the metadata executable.
- The earlier framework/stream shutdown fault and reported whole-unit restarts
  remain unresolved. Do not resume standalone dlopen probes or alter BMW
  watchdog/startup/configuration processes on the strength of dummy results.
- Head-unit RPM/DME access, MOST telemetry scaling/cadence and cluster
  agreement remain unverified. A later external diagnostic report is qualified below. Preserve the existing Android Auto path and staged candidates.

Next work is offline review of XML/resource admission, a supported scan/trigger
and recovery gates using the existing captures and libraries. No repeat of
the accepted dummy controls or fresh Ubuntu build is requested now. The Mac
emulator, broader gauges, G2 and CarPlay cluster directions remain deferred.

## Publication checks and reproducibility

Before this consolidated update, seven relevant source/dependency suites were
run on the cloud host, all passing with no skips:

| Suite | Checks |
| --- | ---: |
| Stat operation policy | 12 |
| Complete stat frame/context | 19 |
| Dummy metadata controller/callback/reply/assessor | 46 |
| Authentication-updated metadata client | 31 |
| Older ordinary-open capture client | 21 |
| Ordinary-open native trial host stand-ins/assessor | 35 |
| Pure lookup reply/SDK host prototype | 9 |
| Total | 173 |

These Linux checks use synthetic data, temporary stand-ins and local OpenSSH
configuration evaluation; they do not rerun QNX or the car. Owner QNX build
checks and original native captures remain distinct evidence.

Git contains the source/tests, documentation, hashes and derived audits.
QNX ELFs, SDK preprocessing/assembly output, copied BMW libraries, raw vehicle
captures and Python caches remain outside the published change. The complete
milestone-7 application and QNX SDK/image remain separate. An ordinary clone
can run the documented host suites; it cannot rebuild or certify the whole
native dashboard without those separately held inputs.


## Subsequent owner-supplied diagnostic report

After commit `790d4f2`, the owner supplied [Claude's reported diagnostic
results and follow-up](2026-12-01-diagnostic-reads-vehicle-results.md).
The report describes successful Chromebook ENET/HSFZ DME/EGS reads, RPM around
668, ROM-specific map/ethanol candidates and MOST/DSI prerequisites. The
primary captures/scripts/libraries are not supplied here; status is reported
external success with independent primary review pending. The original note
and its hash are retained, with our qualifications rather than an unqualified
native or adapter-free success claim.

The follow-up agrees with the existing 27 November static framework/renderer
assessment, but 0..9000 is our parser policy (not the publisher's full range),
passive invalid cache does not rule out active CDS, and absence of explicit
catalogue names does not exhaust all payloads/firmware. Lambda-to-AFR, pressure
location/scaling, ROM-specific addresses, DSI car ABI and EGS over MOST remain
open. No code, car action or native execution accompanies this report update.
The 173 checks above belong to the preceding publication; this follow-up is
documentation/provenance only and adds no new runtime test result.
