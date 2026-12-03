# Current checkpoint — 3 December 2026

This update covers work since `88ff42b`, the 1 December handover.

## End-of-day findings

- **Dashboard scope.** Use CDS for signals it supplies on the M140i. Start with RPM and compare a live callback to the cluster. Investigate MOST diagnostics for remaining gauges, including boost and AFR. Gearbox temperature is deferred. ENET reached the transmission controller and iDriveDeck skips that gauge on MOST. [Gauge plan](2026-12-03-cds-first-plan.md)
- **CDS shutdown.** The ordinary stock app handler finishes an executing synchronous callback before acknowledging stop. Finalization runs earlier. Four Linux prototype cases covered silence and synthetic RPM before, during and after finalization. Each finalized once. Late replies left the dashboard empty while the callback target remained alive. Native app admission, callback-target lifetime and live RPM remain open. [Shutdown evidence](2026-12-03-cds-handler-shutdown.md)
- **MOST client and server.** The revised client trace supports the decoded message layout. Claude reports that the Jacinto stub delivers property status to a registered listener. Defined DSI replies can echo a cookie. Association of a property notification with a specific Get remains unproven. The separate iDriveDeck diagnostic tunnel uses an echoed service and parameter. A delayed reply to an identical request can match. [Assessment](2026-12-03-claude-most-report-assessment.md)
- **MOST worker lifetime.** The saved GNU client can call back during teardown. Its owner must keep the target alive through a successful join of the run thread. The matching service-broker wrappers reach `devctl` without setting a deadline. [Worker review](2026-12-03-claude-most-report-assessment.md#callback-lifetime-in-the-gnu-dsi-client)

## Offline review history

The [CDS candidate/lifecycle follow-up](2026-12-03-cds-candidate-lifecycle-review.md)
now checks the saved full/init-only sources and actual framework: CDS
dispatch follows message 0x40000005 and virtual +0x78; base onFinalize is
empty, but stop/destruction has distinct handler/semaphore/connector cleanup.
The full candidate also posts extra work despite base-init failure. Those
facts guide a minimal derivative; they are not diagnoses of the prior crash.
The subsequent stop-order trace confirms that onFinalize runs before the
handler stop request, and the completion Runnable signals the semaphore
rather than performing finalization. Connector shutdown and callback
quiescence remain open before changing source or proposing a car trial.
No inputs need re-collecting now.

The local connector follow-up resolves stop to CLocalCommAdapter's +0x34
method and property removal to its +0x50 method. Both use the adapter's
event-handler subobject. Completion of in-flight callbacks remains open.
The Ubuntu handoff `nbt-cds-rpm-object-prep.tar.gz` prepares a relocatable
RPM-only client object for symbol review. Its serialized host fixture checks
failed initialization, one subscription and initial get, removal and payload
handling. A saved callback also runs after destruction of the fixture session
while its code stays loaded. Five expected framework imports match the saved
vehicle frameworks. The owner completed the Ubuntu run.
Archive SHA-256: `0c67756b250bd5b2c53577ebe88f674dd8da3cff829ffe5610986787012d1fa1`.

The returned review archive has SHA-256
`46677693ca8e139b59f86cc880a6068d6c4258e2a5e398327815ac3649e49f81`.
Its five preparation files match the frozen package byte for byte. All four
output digests verified. The 3664-byte little-endian ARM ELF32 relocatable
object has SHA-256 `200f110fc2ce2b7600bc4163c264b46c01a83d7b5b20ae9560563a8ae8335028`.
Its text relocations contain one call site each for subscription, initial get
and removal. The five BMW imports match exports in the saved framework pair.
All five C library imports, including QNX's `_Stderr`, match the saved libc.
The host fixture exercised failed initialization and supplied the 600 RPM input.

The next offline integration review should use one shared set of framework
class declarations across translation units. The standalone review object
uses a reduced PluginApp declaration. Callback code lifetime through final
shutdown and the location of diagnostic output in HMI still need validation.

The next Ubuntu handoff is `nbt-cds-integration-prep.tar.gz`, SHA-256
`d870fa1c844228054cc021e04405ffd06209d08fdb387130d09c0bbd819c3520`.
It derives shared declarations and the base initialization and finalization
hooks from the pinned init-check source. The harness uses stderr for the
hook log and omits the Android Auto global pointer reset. Its caller owns a
session and explicitly detaches before finalization. Host checks passed from
a fresh extraction for failed initialization, duplicate calls, synchronous
receipts at subscribe and get, and a delayed callback with code still mapped.
That order is a host scenario. Native teardown and safe code unload remain open.
The Ubuntu run compiles one relocatable object for inspection.

The returned integration review archive (SHA-256
`3281ec8d4f6d914b299bc35e44f1f131911fe077d5e640801d1666a16dd6e9bb`)
passed offline inspection. All six output digests matched. The generated
source and shared header matched fresh generation from the pinned input,
and the host log matched the expected synthetic sequence byte for byte.
The 4768-byte ARM ELF32 relocatable object's SHA-256 is
`93497466d47cee94bfebac24c7ff113584f64eba15c6dcfe93665d087808fbe0`.
All seven BMW imports and the six C library imports have corresponding
exports in the captured libraries. The 600 RPM receipt after finalization
was deliberately delivered by the host fixture while callback code remained
mapped. Actual callback lifetime during native shutdown remains open.

The [CDS session-close review](2026-12-03-cds-session-close.md) traces
separate subscription and pending-get collections. Stock delivery skips a
missing app delegate. Session close waits on counted provider work and the
provider destructor cleans its pending queues. The get submission releases
its count on return from the async API. Native callback completion at app
destruction or code unload was the outstanding question at that stage.

The [manager and handler shutdown review](2026-12-03-cds-handler-shutdown.md)
establishes the ordering for a synchronous CDS callback already executing on
the stock app handler. It returns before that handler acknowledges stop and
before the manager's normal descriptor destruction and library release.
Finalization occurs earlier. The next CDS design question is who owns delegate
removal and how that operation is serialized with message delivery.

The [DSI field trace](2026-12-03-dsi-field-mapping.md) now records 49 selected
patterns per captured base variant. Callback stack copying, read/write
alignment and copied-byte returns have primary support. Applying them to the
upstream logical message schema gives a 32-byte body prefix; the upstream
fake instead packs 29 bytes and ignores Read alignment/counts. A new guarded
host decoder and 21 passing tests address that fixture gap without modifying
earlier sources or claiming live MOST behavior.

The callback cookie, message-client word and per-request cookie remain
separate. No request-echo or native profile is established. The decoder keeps
all raw context and explicitly supplies no live bridge to the old reduced
queue/model. Native received-length validation also needs care: DSIRead's
capacity bound is not a general proof of actual received/used length.

The [original owner Ubuntu review](2026-12-03-dsi-message-host-ubuntu-results.md)
now verifies all eight source pins, fourteen output hashes and 21 passing
tests with no skips under Python 3.8.10 / GCC 9.4.0. All four fixture records
equal the cloud bytes. No repeat is needed. This used Linux Python/cc/nm
only, with no Docker/SDK, library loading, car call or milestone-7 edit.

**Secondary MOST review:** review existing stock MOST callers/service evidence
for the actual schema and cookie/correlation semantics before a native
adapter can use the fixture layout. Retain all metadata in an owned envelope;
do not substitute one cookie/client field for another or reduce the event
prematurely to the old report callback. Stay on Ubuntu; no car connection
is requested now.

Remaining gates are the actual MOST service schema/correlation, full owned
queue envelope, private storage/lifetime, native atomics/timing and independent
containment. Primary evidence from the service contract/callers or reviewed
live data is needed before promoting fixture semantics. Head-unit-native RPM
remains unverified and HMI/plugin loading remains paused. The accepted earlier
host/native dummy controls and the [1 December handover](2026-12-01-checkpoint.md)
remain valid within their recorded scopes.
