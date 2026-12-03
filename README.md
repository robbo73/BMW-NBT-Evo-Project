# BMW-NBT-Evo-Project
Build inbuilt telemetry data in existing head unit

Build a native iDrive dashboard for the BMW M140i that displays live B58 telemetry directly on the NBT Evo. The goal is everyday operation without a laptop, Bluetooth dongle, or ENET adapter.

For the concise verified/offline/unverified table and current priorities, see **[STATUS.md](STATUS.md)**.

## Current status

**Head-unit-native/adapter-free B58 RPM has not been demonstrated. Vehicle library-loading tests and HMI activation remain paused following observed head-unit restarts.**

**Dashboard telemetry starts with CDS.** The first vehicle milestone is a live
`engine.RPMSpeed` callback that agrees with the cluster. MOST diagnostics are
planned for gauges CDS cannot supply. Gearbox temperature is deferred. See the
[3 December checkpoint](docs/2026-12-03-checkpoint.md) for the host shutdown
tests and [Claude’s assessed MOST findings](docs/2026-12-03-claude-most-report-assessment.md).

The [1 December handover](docs/2026-12-01-checkpoint.md) consolidates the findings
since the previous GitHub update. Two separate C-only dummy controls now have
verified accepted original captures: ordinary-open lookup expiry on 30 November
(10117 ms), and metadata plus held-file access on 1 December (10119 ms).
The metadata correction accounts for QNX reporting a 2056-byte context capacity
from a requested size of 2048. A client-only authentication update limits each
SSH connection to one password attempt while retaining strict stderr checks.
Earlier rejected captures remain unchanged.

The final [metadata vehicle result](docs/2026-12-01-lookup-metadata-auth-vehicle-results.md)
verifies stat identity, refusal of new open/stat after normal helper expiry,
continued access through held raw/unbuffered-stdio handles and exact cleanup.
These are dummy-file results; they do not validate XML parsing, HMI creation,
CDS callbacks, forced-death recovery or RPM. Next work is offline review of
resource admission, discovery/scan triggering and recovery using the captured
files; no repeat of these successful dummy controls is needed.

A subsequent [owner-supplied diagnostic report](docs/2026-12-01-diagnostic-reads-vehicle-results.md)
adds **reported Chromebook-side DME/EGS reads over ENET/HSFZ**, including about
668 RPM, candidate gauge channels and ROM-specific map/ethanol values. The [subsequent primary-file review](docs/2026-12-01-diagnostic-primary-review.md)
verifies both supplied DSI libraries and the DID script; the memory script's
hash differs. The [broker/runtime review](docs/2026-12-01-dsi-dependencies-review.md)
now closes named import coverage with an explicit socket dependency; original
responses/pcaps and runtime ABI behavior remain pending. Head-unit MOST reads, live CDS callbacks
and adapter-free operation remain unverified. Diagnostics is a stronger
coverage candidate for the desired gauges; it does not remove the HMI pause.
The assessment preserves the report and qualifies AFR, pressure, ROM,
runtime and EGS-routing assumptions.

Three original owner Ubuntu review archives now verify **72 host checks**:
the [fixed protocol/lifecycle model](docs/2026-12-01-most-rpm-host-ubuntu-results.md)
(32), [public-SDK capture helper](docs/2026-12-01-most-worker-sdk-ubuntu-results.md)
(14), and [callback/containment host code](docs/2026-12-01-most-worker-host-ubuntu-results.md)
(26). All source/output pins match; synthetic replays and fixture results
match cloud bytes. The SDK capture additionally verifies QNX GCC 4.9.4
compilation of 22 public signatures, four assertions and 39 constants.
No target was linked/run and no DSI library was loaded. The queue/containment
code exercises real Linux threads, processes and timers with synthetic packets;
a native DSI adapter and live MOST RPM remain unverified.

The [3 December field mapping](docs/2026-12-03-dsi-field-mapping.md) now traces
callback copying and scalar alignment in both captured DSI bases. It exposes
an alignment/count simplification in upstream host fakes. A separate guarded
decoder passes 21 host tests and preserves cookie, client word and route
metadata without claiming request correlation. The [owner Ubuntu archive](docs/2026-12-03-dsi-message-host-ubuntu-results.md)
now verifies all source/output pins, 21 tests and identical fixture bytes.
The [revised client and server assessment](docs/2026-12-03-claude-most-report-assessment.md)
covers message decoding, shutdown and the limits of matching a received status
to a particular request.

## Earlier investigation and context

- QNX SSH access and external Python identification/VIN requests to the NBT Evo diagnostic service have been demonstrated. Those earlier tests did not establish DME access; see the new reported external diagnostic result above.
- The QNX ARM plugin builds with the GCC 4.9.4 Docker image. Source fixes remove the unsupported exception relocation, make system logging optional and remove two unused `<iostream>` includes. The 17 November rebuild removes both stream-initialization imports without adding required imports.
- The previous candidate loads and exposes `pluginAppInfo` in a standalone QNX probe, then crashes during exit. Loading stock `AppFramework` alone also faults. An existing probe core now identifies a cross-runtime shutdown path: QNX's stream destructor calls GNU's stream destructor, which passes address `8` to the allocator. Binding/initialization ordering and the associated unit restarts remain unresolved.
- The latest full RPM candidate is **reviewed offline only**: 112212 bytes, SHA-256 `a1e5bd912a24984bac48d420bb711beecce83d87ad6678f7c1c322e46881faf3`. Its initial RPM async-get adds one required import, exported by the actual car's AppFramework, and retains the earlier relocation/stream cleanup. It has not been executed on the car or activated in HMI. The earlier candidate was rolled back to its hidden, disabled stage. HMI initialization, live `engine.RPMSpeed` updates and an RPM display remain unverified. See the [20 November build review](docs/2026-11-20-initial-get-build-review.md).
- A separate 43757-byte initialization-only build passes offline checks: no CDS, callback-posting, action-registration, socket or process-launch imports remain. It preserves the full RPM source/binary and has not been run on the vehicle. See its [build review](docs/2026-11-20-init-check-build-review.md) and [draft trial/recovery plan](docs/2026-11-20-init-check-trial-plan.md).
- The [Chromebook ready bundle](tools/init-check/README.md) provides integrity checks, hidden staging/read-back and guarded containment for that separate build. Its 29 fixture checks pass. On 21 November the owner completed vehicle preflight, all five hidden-stage read-backs and rollback-path inspection; no move, activation or HMI restart was requested. See the [staging results](docs/2026-11-21-init-check-staging-results.md). The vehicle-execution pause remains in place.
- Host telemetry checks pass, and the earlier Ubuntu test suite completed including lifecycle ThreadSanitizer, with two checks skipped. These results do not establish stable vehicle execution.
- The separate fixed-text QNX endpoint prototype's first serving test exposed an idle-timeout bug. The correction has 25 passing host checks and passes [QNX build review](docs/2026-11-23-endpoint-timeout-fix-build-review.md). On the vehicle, corrected build 83c6e473829e now passes help-only startup, regular-file metadata, expected-text reading, deadline exit 0 and post-exit lookup failure; see the [results](docs/2026-11-23-endpoint-vehicle-results.md). On 24 November the restored, hash-verified copy also passed a [forced-death check](docs/2026-11-24-endpoint-forced-death-results.md): expected text, SIGKILL wait status 137 and subsequent endpoint unavailability. The dummy alias now also passes normal expiry and forced helper death; manifest/HMI integration remains unverified. Do not rerun initial build 3df7b9161c30; no plugin is served or loaded by this experiment.
- A separate C-only RAM deadline rehearsal has been cross-built and [reviewed offline](docs/2026-11-21-ram-lease-build-review.md): its only dependency is libc.so.3 and all 28 required function imports are exported by the captured car runtime. On 23 November its verified RAM copy passed help-only startup/exit, normal deadline cleanup and explicit SIGHUP cleanup on QNX. See the [vehicle results](docs/2026-11-23-ram-lease-vehicle-results.md). It uses dummy paths and contains no activation/loading operation. Guard death remains an explicit limitation; this is not yet a live-plugin recovery mechanism.

The [dummy discovery-link rehearsal](docs/2026-11-24-discovery-link-preparation.md) reuses the proven endpoint binary. The owner completed Ubuntu integrity checks and all 13 Linux tests, then passed both native alias tests: expected text, normal exit 0 or forced-death exit 137, dangling alias and fixture cleanup. See the [vehicle results](docs/2026-11-24-discovery-link-vehicle-results.md). Both cases stayed outside real plugin roots and served no manifest. Next work is offline manifest-reader/discovery-mechanism review.

The [native manifest trace](docs/2026-11-24-manifest-reader-review.md) confirms seek-end/measure/rewind/full-read behavior before parsing. The owner has now cross-built the separate C-only dummy reader after 12 passing host tests. Its [ELF review](docs/2026-11-24-stdio-reader-build-review.md) passes: libc.so.3 only, all 22 required function imports available, compatible COPY objects and no unsupported relocations. After verified RAM read-backs and help-only startup, the owner passed the [native stdio alias rehearsal](docs/2026-11-24-stdio-reader-vehicle-results.md): seek/length/rewind/full-read/close, reader exit 0, helper deadline exit 0, dangling alias and fixture cleanup. This verifies the tested dummy-file access pattern; XML parsing and actual manifest/HMI integration remain unverified.

A [separate larger-body preparation](docs/2026-11-25-larger-body-preparation.md) now passes 36 cloud host checks across binary data, callbacks/logging, receive handling and the bounded reader. The first Ubuntu attempt stopped on two read-injection tests; a [host-only fortification fix](docs/2026-11-25-larger-body-host-test-fix.md) and fresh preparation are ready, with target sources unchanged. The corrected owner run passed all 36 tests and cross-built the 586-byte pair. Both [ELF/import/callback reviews](docs/2026-11-25-larger-body-build-review.md) pass. On 26 November the verified pair passed the [native 586-byte dummy run](docs/2026-11-26-larger-body-vehicle-results.md): exact binary stdio read/close, deadline exit 0, dangling alias, cleanup and complete trace assessment. The trace contains three seeks and one 1024-byte read request returning 586 bytes, with no dropped events. Native larger sizes and real XML/HMI integration remain unverified. A separate [raw-descriptor normal-expiry trial](docs/2026-11-26-held-expiry-vehicle-results.md) subsequently passed; its scope differs from forced death or an open stdio stream. The verified 23-byte builds remain intact.

The [26 November open-handle expiry assessment](docs/2026-11-26-open-handle-expiry-assessment.md) reviews the owner-supplied Claude proposal against the tested source. It accepts a separate raw-descriptor reader with release after confirmed provider exit, while tightening readiness, signal races, deadlines, output capture and verdicts. The owner subsequently passed all 22 host checks and cross-built the separate reader; its [ELF/import/SDK/control-flow review](docs/2026-11-26-open-handle-reader-build-review.md) passes. The later C supervisor and frozen bundle now pass the [native normal-expiry trial](docs/2026-11-26-held-expiry-vehicle-results.md): a held raw descriptor fails read/seek promptly after confirmed provider exit, and fixture cleanup and status-plus-assessor acceptance pass.

See the [1 December checkpoint](docs/2026-12-01-checkpoint.md) for the current handover; the [17 November checkpoint](docs/2026-11-17-checkpoint.md) preserves the earlier candidate and crash context. Source changes are preserved as [reviewable patches](patches/README.md).

The [16 November checkpoint](docs/2026-11-16-checkpoint.md), [15 November checkpoint](docs/2026-11-15-checkpoint.md), [vehicle preflight](docs/2026-11-15-vehicle-preflight.md) and staging-only helper are historical records. Their vehicle activation plans are superseded by the current pause. The [tools guide](tools/README.md) also documents the guarded source-cleanup helper already used on Ubuntu.

## Read-only inspection tool — 19 November

The [captured CDS property catalogue](docs/2026-11-27-cds-property-catalog.md) lists all 263 distinct names registered by this vehicle's `libhmiremoting.so`, with [TXT](docs/cds-properties.txt), [CSV](docs/cds-properties.csv) and per-entry static evidence. Registration does not establish live delivery or availability on the M140i.

The [native cache reader](tools/native-cache-reader/README.md) is a client-side Python tool for Chromebook Linux or Ubuntu. Static analysis identified the native `engine.RPMSpeed` provider and its raw-to-RPM conversion. Following a startup revision, mappings-only and two bounded cache inspections completed on the vehicle, passing code/header fingerprints and object checks. The existing engine-speed cache remained invalid both with the engine off and at an owner-reported idle of about 700 RPM; live RPM remains unverified. The reader has 89 passing offline tests and installs no target executable, loads no libraries and does not restart HMI. The property/state mode also completed engine-off and idle observations: no RPM entry existed in the inspected provider and its function block was active in both. See the [vehicle results](docs/2026-11-19-property-state-vehicle-results.md). The activation pause remains in effect. See the [19 November checkpoint](docs/2026-11-19-native-cache-checkpoint.md). No BMW binaries are included.

Offline review of the actual vehicle's coding library identifies the separate app-admission predicates. The opt-in observer's first vehicle run completed: both predicates passed in one cached variant-server instance. Its association with the app manager's execution scope remains unverified, and the result does not prove plugin loading. See the [vehicle results](docs/2026-11-20-app-admission-vehicle-results.md) and [coding review and limits](docs/2026-11-19-app-admission-review.md).

The manager-path observer also completed a vehicle run. It confirms the intended RW Plugins root is registered without the per-directory coded-name filter. The older candidate remains hidden; no new plugin was loaded. See the [registered-path results](docs/2026-11-20-plugin-manager-vehicle-results.md).

The [held-expiry offline assessor](docs/2026-11-26-held-expiry-assessor-review.md), contributed by Claude and reviewed here, passes 50 synthetic tests after numeric hardening and adding a mandatory pre-release control-trace assertion. Its proposed contract retains watchdog coverage through cleanup. No target controller or native held-handle result exists yet.

The [subsequent shell-controller review](docs/2026-11-26-shell-controller-assessment.md) reproduces its 12 host test methods but finds pre-release trace validation, blocked-output/watchdog and byte-preservation failures, plus the already-missing target printf and acknowledged PID ownership gap. It is not adopted as a vehicle runner; the active hardened assessor and tested binaries remain unchanged.

The [C supervisor follow-up review](docs/2026-11-26-c-supervisor-assessment.md) confirms improved ownership, raw capture and pre-release checks, but reproduces three clock/write/wait error-path defects and identifies a remaining guardian identity gap. Five local checks pass; 15 namespace-dependent tests are skipped here. The reported full Claude runs are separate evidence. That first C revision was not accepted for a target build/package.

The [r2 launcher/supervisor preparation](docs/2026-11-26-supervisor-r2-preparation.md) incorporates the ownership redesign, status-plus-assessor gate and four local clock/signal regression fixes. Its 50 host cases yield 34 passes and 16 namespace skips in cloud; the owner then passed all 50 on Ubuntu. The [QNX build/SDK/compiled review](docs/2026-11-26-supervisor-r2-build-review.md) passes, and a Chromebook RAM-only dummy-trial bundle with a status-preserving capture helper is prepared. The [native held-descriptor normal-expiry result](docs/2026-11-26-held-expiry-vehicle-results.md) now passes on the supplied complete capture: provider expiry, prompt read/seek failures, cleanup, launcher/SSH exit 0 and offline PASS/ACCEPT. Emergency timer paths and actual HMI/plugin behavior remain unverified.

The [DAviS0d Windows NBT emulator review](docs/2026-11-26-bmw-nbt-emulator-review.md) finds a substantial older x86 NBT UI/simulation project, not an Evo ARM test environment. Ten focused model/static-contract checks pass, but Windows boot was not tested and required IFS files need their actual Git LFS payloads. Its simulated gauges do not verify live CDS/RPM; own-code reuse is restricted by its licence.

The [return to plugin-loading review](docs/2026-11-26-runtime-context-review.md) confirms the current six Ubuntu hashes and separates the earlier standalone shutdown crash from the HMI non-loading observation. Both loader flags and lifecycle slots match. The next evidence gap is the introducing dependency/load and runtime binding order: eight libraries mapped in the probe core have not been supplied. Inventory existing Ubuntu vehicle copies first; no rebuild or loading test is requested.

The [eight-library collection and offline audit](docs/2026-11-27-runtime-libraries-review.md) now close that focused dependency gap: stock `libBMWOTFapi.so.3` directly requires QNX `libecpp-ne.so.4`. All 13 libraries from the old probe map are captured, and both current candidates have named providers for all required imports. Stock hmibase still contains stream initializers; actual bindings, initialization order and the associated unit restarts remain unresolved. No rebuild or new loading test follows from this result.

The [27 November FreZZZeR/iDriveDeck review](docs/2026-11-27-frezzzer-id6-review.md) finds that the two requested repos are diagnostic tooling and an unfinished native prototype, while their linked upstream already releases BoostDeck/ShiftDeck. Our exact car framework pair is listed, and the packaged ShiftDeck passes 50 function-prefix plus vtable checks against our captured pair. Its MOST transport is implemented but OBD RPM over that path remains unverified on the car; some same-pair HMI freezes are reported. Evaluate this as a UI/integration base while retaining the current loading pause and adapter-free RPM goal.

The [ShiftDeck integration assessment](docs/2026-11-27-shiftdeck-integration-assessment.md) accepts a narrow host-only reuse step: a new mutex receipt latch feeds three unchanged MIT ShiftDeck drawing methods into a fake model sink; 24 synthetic checks pass. CDS JSON already carries RPM, and receipt time cannot establish producer freshness. Three CDS method prefixes and 16 actual framework instruction sites add static removal/message/finalizer evidence. The owner then passed all 24 checks on Ubuntu GCC 9.4; the [uploaded replay matches the cloud result byte-for-byte](docs/2026-11-27-cds-shift-ubuntu-results.md). No milestone-7, native plugin or vehicle change follows; callback lifetime/cadence and runtime stability remain open.

The owner also completed a [Sports Displays closed/open RPM cache comparison](docs/2026-11-27-sports-displays-rpm-observation.md): both pasted reports completed, with the same provider and an absent RPM property/invalid cache. Idle was reported at about 600 RPM with the open-screen result. This did not inspect the separate power/torque proxies or issue a CDS subscription; the three uploaded original reports now pass offline JSON/content checks against the pasted observations, with their hashes recorded.

A separate [read-only runtime-binding observer](docs/2026-11-27-runtime-binding-observer-preparation.md) is prepared for an offline Ubuntu check: 16 new and 89 unchanged cache-reader tests pass, including a frozen-package rerun. It selects 27 existing HMI/runtime pointer slots and seven stream-storage first words, using the existing SSH transport. The [owner Ubuntu Python 3.8.10 upload](docs/2026-11-27-runtime-binding-ubuntu-results.md) now verifies all 105 tests, source pins and a byte-identical synthetic observation. No QNX build or milestone-7 change is needed. The first [owner-reported vehicle binding snapshot](docs/2026-11-30-runtime-binding-vehicle-results.md) now completes with 78 reads / 808 bytes, observing GNU stream references and HMI allocation targets. Nine function targets remain in PLT ranges; initialization order and safe plugin loading are not established. Both uploaded original JSON files are verified, including an exact binding-report byte match to the terminal output.

The [30 November native creation review](docs/2026-11-30-native-host-contract-and-xml-only-review.md) checks 37 instruction sites and identifies the exact `{xmlOnly}` route, which uses BMW’s native base app instead of loading our shared library. An offline-only generator prepares a separate four-file resource/manifest control with autoStart=no and no ELF. The [uploaded owner assembly](docs/2026-11-30-xml-only-ubuntu-review-results.md) is verified byte-for-byte against the frozen output. Exposure remains subject to the observation/recovery gates below; this does not request CDS or establish safe HMI activation.

The [XML-only observation/recovery plan](docs/2026-11-30-xml-only-observation-recovery-plan.md) now separates record retention, app pointers and raw lifecycle markers. A [read-only managed-record observer](docs/2026-11-30-managed-record-observer-preparation.md) now passes the [verified owner Ubuntu review](docs/2026-11-30-xml-plan-ubuntu-results.md): 16 new plus 89 unchanged tests, matching source/plan/readiness pins and exact synthetic output. The [first native baseline](docs/2026-11-30-managed-record-vehicle-baseline.md) now completed with an empty manager vector (18 reads / 1024 bytes); nonempty record type/layout checks remain untested. There is no exposure/activation command: stable opened-file lifetime and an established scan/recovery route remain unresolved. The existing expiring data endpoint must not serve a real manifest on the assumption that open-handle loss is safe.

## Development setup

- **Ubuntu VM on the Windows PC** holds the modified source in `~/milestone-7`. The native plugin uses C++11 and the `qnx65-armv7-toolchain:4.9` Docker image. Its host test suite uses `make -C tests HOST_CXX=g++-10 check`. The separate desktop prototype uses C++17 and SDL2/SDL2_ttf.
- **NBT Evo** is the native QNX 6.5.0 ARM target, using BMW RHMI for the screen and CDS as the candidate telemetry route. `HmiMain3D` runs on `hu-omap`: two Cortex-A15 cores, approximately 1.5 GHz, 4 GB RAM. The `hu-jacinto` SSH node has a Cortex-A8 and 256 MB RAM; it is separate from the HMI host.
- **Chromebook** provides SSH access after Bavarian activation. Access survives closing Bavarian but needs activation again after the car's shutdown/sleep cycle. **Windows** holds the earlier Python ENET diagnostic scripts and transfers files to Ubuntu.

This repository preserves documentation, patches, and source/tests for the isolated review tools. The complete modified milestone-7 application, QNX SDK/Docker image, BMW libraries and candidate binaries are held separately; this checkout alone cannot reproduce the full native application build.

## Next milestone

1. Review the remaining XML/resource admission, supported scan/trigger and recovery paths offline. The accepted dummy lookup/metadata controls close only the tested normal-expiry file-access questions; they do not establish an HMI exposure mechanism.
2. Establish a reviewed HMI initialization and recovery procedure after assessing the unresolved runtime failure. Do not use another standalone car probe to validate the cleanup.
3. Verify genuine changing `engine.RPMSpeed` payloads against the instrument cluster, then add an RPM screen and validate operation without external adapters.
4. Expand to other signals and Even Realities G2 only after the native RPM feed works reliably.
