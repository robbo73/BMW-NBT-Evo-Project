# Project status — 7 December 2026

The [gauge plan](docs/2026-12-03-checkpoint.md) records the CDS-first
priorities. The [CDS build review](docs/2026-12-04-cds-lifetime-and-build-review.md)
covers the verified QNX file-log object, the managed-app host fixture and
the live observation that HMI stderr goes to the serial device. The
[discovery and recovery plan](docs/2026-11-30-xml-only-observation-recovery-plan.md)
records the startup scan, the reset evidence and the remaining trial gates.

**Goal:** live B58 RPM on the BMW M140i's NBT Evo, without an external adapter
in normal use. **Head-unit-native/adapter-free live RPM has not been demonstrated.**

**Actual plugin loading and HMI activation/restart trials remain paused.**
The C-only endpoint/file rehearsals below are separate inert experiments.
An expired/dead endpoint can stop new discovery lookups; it does not unload
or stop code already loaded into HMI. HMI-only restart/guard-death recovery
is not a completed mechanism.

| Area | Evidence/status | Reference |
| --- | --- | --- |
| QNX SSH; external HU identification/VIN | Demonstrated; HU responses do not establish DME access | [Project README](README.md) |
| CDS-to-ShiftDeck host experiment | 24 synthetic checks pass in cloud and owner Ubuntu GCC 9.4; exact uploaded demo matches cloud. No native callback/screen or producer freshness proof | [Ubuntu results](docs/2026-11-27-cds-shift-ubuntu-results.md), [assessment](docs/2026-11-27-shiftdeck-integration-assessment.md) |
| Existing native gauge reference | Linked iDriveDeck releases BoostDeck/ShiftDeck; exact car framework pair listed; packaged ShiftDeck passes 50 function-prefix/vtable audit. MOST OBD RPM and stable execution on this car unverified | [27 November review](docs/2026-11-27-frezzzer-id6-review.md) |
| External DME/EGS diagnostics | Newly reported successful from Chromebook over ENET/HSFZ, including OBD RPM 667.5–669.5 and EGS temperature. Owner-supplied Claude note; uploaded scripts now reviewed as read-only normal paths, but original responses/captures are absent. Head-unit/MOST reads remain unverified | [Reported vehicle reads and assessment](docs/2026-12-01-diagnostic-reads-vehicle-results.md) |
| ROM-specific map/ethanol | Reported UDS memory values: map index 3/display Map 4 and two ethanol candidates at 49. Uploaded memory reader has a different hash from the report, lacks ROM/positive-length gating; values and authoritative ethanol field remain unverified | [Report and limits](docs/2026-12-01-diagnostic-reads-vehicle-results.md) |
| MOST/DSI prerequisites | Both supplied DSI base ELFs and hashes verified; 14 API exports each, direct dependencies and 26 ABI patterns per variant checked. Matching brokers/full libcpp now verified; explicit captured socket provider closes all required import names (5-file cpp-ne or 6-file gpp family). No chosen variant, library loading, native MOST read, full ABI proof or adapter-free EGS path established | [DSI review limits](docs/2026-12-01-diagnostic-reads-vehicle-results.md) |
| Fixed MOST RPM host preparation | Original owner Ubuntu archive verified: all nine source pins match, 32 checks pass with no skips and ten synthetic replays equal cloud bytes. Exact request/parser policy and desired lifecycle only; no native worker, DSI library load, real watchdog or callback-quiescence proof | [Ubuntu results](docs/2026-12-01-most-rpm-host-ubuntu-results.md), [preparation](docs/2026-12-01-most-rpm-host-preparation.md) |
| MOST worker public-SDK capture | Owner QNX GCC 4.9.4 capture verified: six source pins, 19 output hashes, 14 helper tests, 22 signatures, four assertions and 39 layout/constants agree. All 24 referenced names exist in captured libc. No target link/run, real native behavior or private DSI ABI proof | [Ubuntu SDK results](docs/2026-12-01-most-worker-sdk-ubuntu-results.md), [preparation](docs/2026-12-01-most-worker-sdk-preparation.md) |
| Worker callback/containment host code | Original owner Ubuntu archive verified: all eleven source pins and seventeen output hashes match, 26 tests pass without skips and three fixture results equal cloud bytes. Real Linux queue/join/ownership/kernel-timer faults use synthetic packets; no QNX build, DSI worker or native timing proof | [Ubuntu host results](docs/2026-12-01-most-worker-host-ubuntu-results.md), [preparation](docs/2026-12-01-most-worker-host-preparation.md) |
| DSI callback/message mapping | Both base variants support the decoder alignment checks. The revised stock client trace supports the 32-byte serialized prefix for message kinds 1 and 2. All 21 Ubuntu host tests passed. | [Ubuntu result](docs/2026-12-03-dsi-message-host-ubuntu-results.md), [assessment](docs/2026-12-03-claude-most-report-assessment.md) |
| Jacinto and MOST diagnostics | Claude traces listener notifications and cookie handling for defined replies. iDriveDeck's diagnostic match uses content and timing. A live RPM response over MOST on the M140i remains unverified. | [Server assessment](docs/2026-12-03-claude-most-report-assessment.md#jacinto-server-side-follow-up) |
| Existing RPM cache, engine off/idle | Read-only observations completed; invalid cache and no RPM property in the inspected provider snapshots | [Vehicle observations](docs/2026-11-19-property-state-vehicle-results.md) |
| Native subscription versus initial async-get | Distinct paths traced offline; full RPM candidate built/reviewed, not run | [API trace](docs/2026-11-20-cds-async-get-review.md), [build](docs/2026-11-20-initial-get-build-review.md) |
| Connected Apps CDS RPM | Owner observed `engine.RPMSpeed` varying from 656 to about 667 at idle in AAIdrive. The project's native callback remains unverified | [9 December observation](docs/2026-12-03-cds-first-plan.md#9-december--connected-apps-rpm-observation) |
| Stock RPM field vs CDS subscription (12 Dec) | Two owner captures in separate HMI sessions. AAIdrive running (PID 274486): scope RPM subscriptions 1 → 0. AAIdrive in the background (PID 290871): 0 → 0. Both had 7 → 7 sessions. In both, the main provider's `engine.RPMSpeed` showed no subscription, bind or handlers, while the stock `CEngineSpeed2` field read valid, changing RPM (655–672). The phone subscription is counted in the per-session client provider, not on the main provider [I]. Tool SHAs match; live callback, delivery, freshness and tool cluster check unverified | [Running audit](docs/evidence/2026-12-12-cds-aaidrive-running-audit.json), [background audit](docs/evidence/2026-12-12-cds-value-and-subscription-audit.json), [lifecycle note](docs/2026-12-12-aaidrive-rpm-subscription-lifecycle.md#against-the-owners-captures) |
| AAIdrive RPM subscription lifecycle (source) | AAIdrive `1.4.4` (`72534e5`) / IDriveConnectKit `0.8` (`95492b0`) traced. The phone Car Data Report and the car Detailed Vehicle Info screen share one car-side subscription, removed only when the last listener goes. The phone screen shows a cached value with nothing marking it stale. A 1 → 0 drop while the Car Data Report stays foregrounded with the screen on has no normal AAIdrive removal path and remains open | [Lifecycle note](docs/2026-12-12-aaidrive-rpm-subscription-lifecycle.md) |
| CDS-first lifecycle follow-up | Saved full/init-only source identities verified. Full candidate posts extra work even on base-init failure; base onFinalize is empty while full stop/destruction has separate handler/semaphore/connector cleanup. 28 selected patterns and CDS vtable target checked; runtime quiescence/admission still open | [Candidate/lifecycle review](docs/2026-12-03-cds-candidate-lifecycle-review.md) |
| Shared per-property delegate map | Offline: same-key assignment replaces one two-word value; not a callback-count proof | [25 November map check](docs/2026-11-25-delegate-map-review.md) |
| Initialization-only candidate | Built/reviewed; five files read back in hidden stage; not activated | [Staging results](docs/2026-11-21-init-check-staging-results.md) |
| App admission/scanner configuration | Read-only cached predicates/paths observed; not proof of actual plugin admission/loading | [Admission](docs/2026-11-20-app-admission-vehicle-results.md), [paths](docs/2026-11-20-plugin-manager-vehicle-results.md) |
| C-only dummy RAM lease | Native normal deadline and explicitly delivered SIGHUP cleanup passed; not protection against guard SIGKILL | [Vehicle results](docs/2026-11-23-ram-lease-vehicle-results.md) |
| Fixed 23-byte process-owned endpoint | Native normal exit and helper SIGKILL cases passed; subsequent endpoint unavailable | [Deadline](docs/2026-11-23-endpoint-vehicle-results.md), [forced death](docs/2026-11-24-endpoint-forced-death-results.md) |
| Dummy symlink outside plugin roots | Native normal expiry and forced helper death passed, with dangling link and fixture cleanup | [Alias results](docs/2026-11-24-discovery-link-vehicle-results.md) |
| C-only stdio reader through alias | Native seek-end/ftell/rewind/full-read/close passed; both exits 0 and cleanup passed; 23-byte body only | [Reader results](docs/2026-11-24-stdio-reader-vehicle-results.md) |
| 586-byte dummy binary body | Native full stdio read/close, deadline exit 0, alias cleanup and complete trace assessment passed; three seeks and one 1024-byte request returning 586 bytes | [26 November results](docs/2026-11-26-larger-body-vehicle-results.md) |
| Larger bodies / real manifest / forced death | Native bodies above 586 bytes, real XML/HMI integration and forced provider death with an open handle remain unverified | [Build review](docs/2026-11-25-larger-body-build-review.md), [review assessment](docs/2026-11-25-larger-body-endpoint-assessment.md) |
| Held raw descriptor after normal expiry | Native 100-byte control passed; after confirmed provider exit both reads, seek and close returned -1/errno 9 promptly. Reader/provider exit 0; exact uploaded capture passes offline reassessment | [Vehicle results](docs/2026-11-26-held-expiry-vehicle-results.md) |
| Held-descriptor supervisor/capture | Native normal path passed: control-trace gate, parent release, cleanup, launcher/SSH exit 0, assessor PASS and client ACCEPT. Emergency timer/death paths untested | [Vehicle results](docs/2026-11-26-held-expiry-vehicle-results.md), [build](docs/2026-11-26-supervisor-r2-build-review.md) |
| Native loader length-error handling | Offline: ftell==-1 is not explicitly rejected; allocation call is new[], runtime consequences unverified. Current C reader already rejects it | [Static check and correction](docs/2026-11-25-larger-body-endpoint-assessment.md) |
| XML-only observation/recovery plan | Owner Python 3.8.10 review verified: 16 + 89 tests pass, source/plan/readiness/synthetic bytes match. Empty native baseline now observed (next row); lifetime/scan/recovery gates remain unresolved, with no exposure implementation | [Ubuntu results](docs/2026-11-30-xml-plan-ubuntu-results.md), [plan](docs/2026-11-30-xml-only-observation-recovery-plan.md) |
| Native managed-record baseline | Uploaded original reports verified against terminal results: empty manager vector, 18 reads / 1024 bytes. Fingerprints/manager checks passed; nonempty record layout and lifecycle remain untested | [Vehicle baseline](docs/2026-11-30-managed-record-vehicle-baseline.md) |
| Lookup-only redirect interface | Uploaded QNX GCC 4.9.4 capture verified: source/output hashes, 12 compile-time checks and 27 ARM constants agree. Redirect protocol/runtime remain unverified; no executable | [Ubuntu results](docs/2026-11-30-lookup-redirect-ubuntu-results.md) |
| Lookup reply protocol / pure prototype | Captured libc: 25 instruction sites and three call relocations checked. Corrected owner build verified: six source pins, 13 output hashes, nine host tests and nine SDK compile-time checks pass. ARM assembly confirms direct IOV stores with no SETIOV dependency. Namespace owner, backing file and runtime lifetime behavior are not implemented | [Owner build](docs/2026-11-30-lookup-reply-ubuntu-results.md), [protocol](docs/2026-11-30-lookup-redirect-protocol-review.md) |
| Isolated dummy lookup helper/client | Revision-1 owner build verified historically; external review found invalid srcmsglen bound, combined-operation forwarding and callback-output coupling. Revision-2 owner build verified. Native normal expiry passed in 10117 ms: new open ENOENT, both held raw/unbuffered stdio handles still read/seek/close, exact cleanup and program/SSH 0; original capture reassesses ACCEPT. Forced death untested | [Vehicle result](docs/2026-11-30-lookup-redirect-vehicle-results.md), [Revision-2 build](docs/2026-11-30-lookup-trial-r2-ubuntu-results.md), [Review/fixes](docs/2026-11-30-lookup-trial-review-followup.md), [historical build](docs/2026-11-30-lookup-trial-ubuntu-results.md) |
| Dummy metadata revision 2 | New clean capture accepted in 10119 ms; original four files verified, including zero-byte stderr. Unchanged gate/client reproduce ACCEPT; metadata identity, helper expiry, new open/stat ENOENT, held raw/unbuffered access and exact cleanup pass. Earlier captures remain REJECT; no HMI/RPM proof | [Accepted capture](docs/2026-12-01-lookup-metadata-auth-vehicle-results.md), [prior qualified record](docs/2026-12-01-lookup-metadata-r2-vehicle-results.md) |
| Native creation / XML-only control | 37 static instruction checks find no mismatch in the selected existing factory/constructor call contract. Exact `{xmlOnly}` branch bypasses custom library loading; owner local review output now verified byte-for-byte against frozen output. No vehicle staging/trial | [Owner review](docs/2026-11-30-xml-only-ubuntu-review-results.md), [contract/preparation](docs/2026-11-30-native-host-contract-and-xml-only-review.md) |
| Runtime-binding observer | First owner terminal-pasted native snapshot completed: 27 slots / seven storage words, 78 reads / 808 bytes. GNU stream references/COPY and HMI allocation targets observed; nine PLT targets remain. Both original JSON files verified against the terminal report; initialization order and plugin stability unverified | [Vehicle snapshot](docs/2026-11-30-runtime-binding-vehicle-results.md), [Ubuntu preparation](docs/2026-11-27-runtime-binding-ubuntu-results.md) |
| Earlier native framework/probe crashes | Core establishes mixed C++ stream destruction fault. Eight captured libraries now close the focused dependency graph: BMWOTFapi requires QNX libecpp; named imports are covered. Actual bindings, initialization context and unit restarts remain unresolved | [Runtime-library review](docs/2026-11-27-runtime-libraries-review.md), [core checkpoint](docs/2026-11-17-checkpoint.md) |
| Stock Sports Displays comparison | Uploaded closed/open RPM reports checked against pasted values: same provider, RPM entry absent and cache invalid in both. Engine running; about 600 RPM owner-reported with open result. Separate power/torque proxies not observed | [RPM comparison](docs/2026-11-27-sports-displays-rpm-observation.md), [stock-screen trace](docs/2026-11-20-sports-displays-requests.md) |

## New external diagnostic report

The [owner-supplied 1 December Claude report](docs/2026-12-01-diagnostic-reads-vehicle-results.md)
adds reported external DME/EGS responses and candidate ROM-specific values.
The [subsequent primary-file review](docs/2026-12-01-diagnostic-primary-review.md)
now verifies two DSI base libraries and the DID script; the memory script
hash differs. Read-only source request lists, API exports and selected ABI
paths are checked; the [subsequent dependency review](docs/2026-12-01-dsi-dependencies-review.md)
closes required name coverage for both coherent families with an explicit
socket provider. Original responses/pcaps, full ABI and live MOST remain
unverified. No further dependency collection is requested for this stage. Diagnostics is the stronger coverage candidate for the extended
gauges; a native MOST worker and any HMI integration remain unverified.
Lambda is not calibrated AFR, pressure location/scaling needs validation,
and the DME-only tunnel does not establish EGS access. The 263-name CDS
catalogue does not exhaust all possible fields/firmware. Preserve the native
execution pause and existing Android Auto path.

## Next focused work

**Start with CDS RPM.** The ARM review object supplies an RPM session with a
bounded log. The host fixture verified an observation before shutdown and
ignored a late callback after closure. The vehicle shell can read back a
temporary file on OMAP. Managed-app write access, a supported discovery
route that preserves the backing files, and recovery with a trial present
remain open. Keep the vehicle trial unscheduled. MOST is secondary for
signals CDS cannot supply. Gearbox temperature is deferred.
[Gauge plan](docs/2026-12-03-cds-first-plan.md) · [Shutdown review](docs/2026-12-03-cds-handler-shutdown.md)

The [owner MOST RPM host run](docs/2026-12-01-most-rpm-host-ubuntu-results.md)
is verified and needs no repeat. The [subsequent owner SDK capture](docs/2026-12-01-most-worker-sdk-ubuntu-results.md)
is also verified and needs no repeat. The [callback/containment host package](docs/2026-12-01-most-worker-host-preparation.md)
now has [verified owner Ubuntu reproduction](docs/2026-12-01-most-worker-host-ubuntu-results.md),
including all 26 Linux tests and identical fixture results. No repeat is needed.
The [new field trace and host decoder](docs/2026-12-03-dsi-field-mapping.md)
now separate primary alignment/callback facts from the upstream schema and
unverified correlation. Its [owner Ubuntu reproduction](docs/2026-12-03-dsi-message-host-ubuntu-results.md)
is verified and needs no repeat. Next, review existing stock MOST callers/
service evidence for actual schema and correlation. Preserve all event metadata;
the native schema and a safe full-envelope queue bridge remain unresolved.
Native call bounds, callback lifetime, stop/join ordering,
receive metadata and private DSI storage remain gates before a worker build.
No BMW connection or HMI loading is requested.

1. The [ShiftDeck integration review and isolated host experiment](docs/2026-11-27-shiftdeck-integration-assessment.md)
   now pass 24 synthetic checks, with original draw/easing/digit methods and
   a mutex receipt latch. The [owner Ubuntu run](docs/2026-11-27-cds-shift-ubuntu-results.md)
   also passes all 24; source pins match and the saved demo equals cloud bytes.
   No repeat or native rebuild is requested. JSON is already RPM,
   receipt time is not measurement freshness,
   and the upstream 750 ms baseline is not yet a CDS policy. Actual framework
   removal and Message paths have additional static evidence, but removal
   quiescence, dispatch thread, native cadence, display size and app permission
   remain unresolved. Do not adopt the upstream header or change finalizer
   return types from its declarations alone. Keep Android Auto untouched.
   The [existing upstream gauge audit](docs/2026-11-27-frezzzer-id6-review.md)
   remains supporting static evidence, not a safe-loading result; the MOST
   OBD-RPM path is still unverified. The new external diagnostic report motivates offline MOST/DSI review, not native execution. Continue the separate
   [runtime-context investigation](docs/2026-11-26-runtime-context-review.md),
   with the [eight-library collection and dependency audit now complete](docs/2026-11-27-runtime-libraries-review.md). The [Python binding observer](docs/2026-11-27-runtime-binding-observer-preparation.md) now passes the [verified owner Ubuntu check](docs/2026-11-27-runtime-binding-ubuntu-results.md); selected [vehicle bindings are now observed](docs/2026-11-30-runtime-binding-vehicle-results.md), while initialization order and plugin execution remain open. No repeat inert rehearsal
   or milestone-7 edit is required now.
2. Continue the unresolved runtime/restart and XML-only admission review
   offline before any HMI load. The [1 December consolidated handover](docs/2026-12-01-checkpoint.md)
   links all findings since the last GitHub update. The [XML-only native contract](docs/2026-11-30-native-host-contract-and-xml-only-review.md),
   [owner payload review](docs/2026-11-30-xml-only-ubuntu-review-results.md) and
   [empty native managed-record baseline](docs/2026-11-30-managed-record-vehicle-baseline.md)
   remain supporting evidence; nonempty record layout, admission, a supported
   scan trigger and recovery are not verified.

   The [ordinary-open lookup control](docs/2026-11-30-lookup-redirect-vehicle-results.md)
   now has verified original-file ACCEPT in 10117 ms. The separate
   [metadata correction and owner build](docs/2026-12-01-lookup-metadata-capacity-ubuntu-results.md)
   verify the bounded 2056-byte context cap, exact 56-byte frame, all 77 owner
   host checks and 27 SDK assertions. The [clean metadata capture](docs/2026-12-01-lookup-metadata-auth-vehicle-results.md)
   now has four original files verified and unchanged gate/client ACCEPT in
   10119 ms: stat identity, helper expiry/reaping, new open/stat ENOENT, held
   raw/unbuffered access and exact cleanup. Program/SSH both 0; stderr empty.
   The earlier capacity refusal and authentication-contaminated capture remain
   REJECT as distinct historical records.

   The [client-only authentication update](docs/2026-12-01-lookup-metadata-auth-client.md)
   limits each SSH connection to one password attempt without filtering stderr;
   native binary/assessor bytes are unchanged and the owner Chromebook passed
   all 44 offline checks. No repeat of the accepted controls or Ubuntu rebuild
   is requested. Review the remaining XML/resource admission, supported
   scan/trigger and recovery gates offline. Forced-death/emergency paths and
   HMI behavior remain unverified. Endpoint expiry is a discovery constraint,
   not a crash fix or an unload.
3. Consider a separate bounded stock-screen observation after fingerprints,
   offsets and the script are reviewed. Valid power/torque proxies would
   support those channels, not prove that only an RPM bind is missing.

## Offline verification and reproducibility

Recorded suite counts are 25 endpoint, 21 stdio (12 reader + 9 runner),
13 discovery-link, 13 RAM-lease, 89 cache-reader and 29 init-check.
The separate larger-body preparation now has **36 host checks** after a
fortified read-hook fix. The first owner run failed two injection cases,
then the corrected owner run passed all 36 and cross-built both executables.
Nine new runner and ten trace-parser host cases also pass. These do not add
native results beyond the separately recorded 586-byte vehicle run.
The owner supplied an independent Claude report that all six suites passed
again in a scratch checkout. That is a reported third-party rerun, not a
new Codex rerun or a new vehicle result. Host checks do not emulate QNX/HMI.

The repo preserves source for the inert tools, patches and evidence notes.
The full milestone-7 app source, QNX Docker image/SDK, captured BMW libraries
and frozen candidate binaries remain separate. This checkout alone cannot
reproduce or certify the complete native dashboard. G2 integration, emulator
setup and CarPlay cluster directions remain deferred.
