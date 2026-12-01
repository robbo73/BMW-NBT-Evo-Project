# Consolidated handover — 1 December 2026

## End-of-day stopping point

This single end-of-day update consolidates the work after `17f9245`.
The earlier same-day updates and chronological notes below remain intact.
Original owner archives now verify all three new host reviews, with **72
checks passed and no skips** (32 protocol/model, 14 SDK helper, 26 worker
queue/containment). The QNX SDK capture is compile-only; no target executable
or DSI library was run. Head-unit-native RPM remains unverified and HMI/
custom-library execution remains paused.

| Today's additional result | Verified scope | Reference |
| --- | --- | --- |
| Primary scripts and DSI bases | DID script and both base hashes match; memory-script hash differs. Fixed source requests, fourteen exports each and selected ABI paths checked; original ECU responses absent | [Primary review](2026-12-01-diagnostic-primary-review.md) |
| Broker/runtime dependencies | Both coherent families have required named-import coverage with the explicit socket provider. No variant selected or runtime loading proof | [Dependency review](2026-12-01-dsi-dependencies-review.md) |
| Fixed RPM protocol/lifecycle | Original owner source pins and 32 tests verified; ten synthetic replays equal cloud bytes | [Ubuntu result](2026-12-01-most-rpm-host-ubuntu-results.md) |
| Public QNX interfaces | Owner GCC 4.9.4 compile-only capture, 14 helper checks, 22 signatures, four assertions, 39 constants/layouts; all 24 referenced names exported by captured libc | [SDK result](2026-12-01-most-worker-sdk-ubuntu-results.md) |
| Callback queue and containment | Owner 26 Linux tests pass, source pins match and three synthetic fixture results equal cloud bytes. Actual Linux joins, child ownership and timer faults are exercised | [Worker-host result](2026-12-01-most-worker-host-ubuntu-results.md) |

**Resume on Ubuntu tomorrow.** No repeat tests, new file collection or BMW
connection are needed at this stopping point. Next, trace the actual DSI
callback/event/stream metadata into the host-tested policy, confirming which
correlation fields really exist rather than adopting the synthetic profile.
Then review native storage/lifetime, atomic lowering, selected coherent library
family, stop/join-before-free and independent containment before a target
build/test package. Preserve the existing Android Auto path and HMI pause.

This publication contains source, documentation, hashes and derived audits.
BMW binaries, diagnostic scripts supplied for private review, raw vehicle
captures, SDK preprocessing/assembly, compiled fixtures and package archives
stay outside Git. Statements in stage notes/audits and frozen package READMEs
about pending execution/publication describe their capture time; the summary
above and STATUS.md give the final current state.

Publication verification checks 49 changed/source files, all 26 source-manifest
pins, eleven JSON files and 213 relative Markdown links. No captured binary,
SDK dump, archive or private key is included. The 72 passing checks come from
the already verified original owner reviews and unchanged pinned sources;
publication does not claim a fresh SDK or vehicle run.

## Earlier same-day handover and evidence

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


## Subsequent diagnostic primary files

The [source/ELF follow-up](2026-12-01-diagnostic-primary-review.md) now verifies
both DSI base libraries and b58_did_check.py against their reported hashes.
The memory script is a different byte version. Static source inspection
confirms thirteen signal reads (nine UDS 22, four OBD 01) and five fixed
single-byte UDS 23 reads. Original response output remains absent.
Each DSI library exports all fourteen required API names. Direct matching
service-broker dependencies and cpp-ne's distinct libcpp runtime are now
confirmed, while those dependency files remain unreviewed. Fifty-two selected
ABI pattern checks support callback offsets and storage operations, not a
complete car/server ABI. Stop queues an event; cleanup/join still matters.
No worker/variant is selected or built. All findings stay local for the next
requested GitHub update; no new BMW or Ubuntu operation is requested now.


## Subsequent broker/runtime closure

The [new verified dependency archive](2026-12-01-dsi-dependencies-review.md)
supplies both matching service brokers and full libcpp-ne. Each coherent DSI
family now has named providers for all required imports when libsocket.so.3
is explicitly retained: five cpp-ne files or six gpp files. The brokers use
five socket functions without listing that dependency in DT_NEEDED. No further
library collection is needed for this focused check. Next is offline bounded
worker/protocol/lifecycle design before Ubuntu SDK/build review; no library
load, worker or MOST request is performed and no runtime success is inferred.

## Subsequent host-only RPM preparation

The [fixed protocol/lifecycle preparation](2026-12-01-most-rpm-host-preparation.md)
now passes 32 host checks with no skips, and ten synthetic replays. A second
complete run from the frozen archive's fresh extraction passes and matches
the first replay bytes. Source, manifest and delivery hashes are recorded in
the derived audit. Owner Ubuntu review is the next step; no SDK/Docker or
vehicle connection is needed. The model is not a native worker, watchdog or
callback-quiescence mechanism. Receive metadata remains synthetic and native
RPM remains unverified. Publication waits for the end-of-day request.

## Subsequent owner Ubuntu host result

The [original uploaded host archive](2026-12-01-most-rpm-host-ubuntu-results.md)
now verifies owner reproducibility: Python 3.8.10, Ubuntu GCC 9.4.0, 32 tests
passed with no skips. All fifteen output-manifest entries and nine original
source pins match; all ten synthetic replay records equal the cloud bytes.
No repeat is needed. Next is offline SDK/interface and standalone worker
design review on Ubuntu. No QNX/native worker execution or vehicle operation
occurred, and HMI loading remains paused. This finding is held locally for
the requested end-of-day GitHub update.

## Subsequent public-SDK capture preparation

The [Ubuntu SDK preparation](2026-12-01-most-worker-sdk-preparation.md) is
frozen and read-back verified, with fourteen helper host checks passed and
no skips. It captures 22 public signatures, four ARM32 assertions and 39
layout/constants through preprocessing/macros/assembly only. Actual owner
SDK compilation is pending. No target link/run, private DSI proof, vehicle
connection or native worker accompanies the package. The separate design
records ownership, callback-copy/join and containment gates. Publication
continues to wait for the end-of-day request.

## Subsequent verified owner SDK result

The [original SDK review archive](2026-12-01-most-worker-sdk-ubuntu-results.md)
now verifies all six source pins and nineteen output hashes. QNX GCC 4.9.4
compiled 22 public signatures and four assertions without warnings; all 39
layout/constants and three wrapper bodies agree with captured SDK headers.
Fourteen helper host tests passed with no skips. All 24 referenced API names
are exported by the captured car libc, which is name coverage rather than
loading/relocation proof. No target link/run or DSI library load occurred.
The owner capture is complete; next is offline adapter queue/containment work
and host faults, with private DSI metadata/lifetime and native timing still
gated. No BMW connection or HMI operation is requested. Publication remains
deferred to the requested end-of-day update.

## Subsequent callback and process-containment host preparation

The [new Linux-only package](2026-12-01-most-worker-host-preparation.md)
implements eight-event bounded callback copies, atomic sticky failures,
producer join/destruction contracts, exact-PID ownership and a bounded child
result/output path. Twenty-six tests pass without skips or root/namespaces/
/proc, including real threads, child containment, orphan self-stop, blocked
stdout and a frozen-clock kernel stop. The complete helper passes again from
the frozen archive's fresh extraction, and three saved synthetic fixture
results match byte-for-byte. Owner Ubuntu reproduction is the next step;
Docker/SDK and a BMW connection are unnecessary. Actual private DSI metadata,
quiescence and native timing remain gates, and headers refuse QNX compilation.
No new native RPM or HMI result is inferred. Publication remains deferred.

## Subsequent verified owner callback/containment host run

The [original Ubuntu archive](2026-12-01-most-worker-host-ubuntu-results.md)
now verifies all eleven source pins and seventeen output hashes. Twenty-six
tests passed without skips under Python 3.8.10 / GCC 9.4.0, and the three
saved fixture results equal the cloud bytes: synthetic good completes with
exit 0, queue-full and stuck fail with exit 1; all children are collected and
only the stuck child requires an owned-PID kill. No native/vehicle result is
inferred. Next is offline actual DSI event/stream mapping and native-port
review; no repeat host test or BMW connection is requested. Findings remain
local for the end-of-day GitHub update.
