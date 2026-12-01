# Source preparation and historical staging helper

## Reviewed 586-byte larger-body pair and Chromebook bundle

The [separate preparation](larger-body-rehearsal/README.md) adds a bounded
binary body, read/seek tracing and reader. The corrected owner run passed
all 36 tests and built both QNX programs. Their [ELF/import/callback
review](../docs/2026-11-25-larger-body-build-review.md) passes; a pinned
[ready bundle](larger-body-rehearsal/ready-instructions.md), nine runner
fixtures and ten local trace-parser fixtures are prepared. No rebuild is
needed. The new pair has not run on the BMW; old packages/stages are unchanged.

## Reviewed stdio reader and Chromebook ready bundle

The [C-only dummy reader](stdio-reader-rehearsal/README.md) follows the
fopen/seek-end/ftell/rewind/full-read/close pattern found in the manifest
loader. The owner passed 12 host checks and cross-built it. Its
[ELF/runtime review](../docs/2026-11-24-stdio-reader-build-review.md) passes,
and the [ready instructions](stdio-reader-rehearsal/ready-instructions.md)
cover Chromebook storage and the proposed inert alias test. Nine new runner
fixtures pass. The owner has now completed verified RAM read-backs, reader
help-only startup and the native stdio alias/read/expiry/cleanup test. See the
[vehicle result and limits](../docs/2026-11-24-stdio-reader-vehicle-results.md).
No milestone-7 edit or plugin activation is involved.

## Dummy discovery-link preparation on Ubuntu

The [new rehearsal](discovery-link-rehearsal/README.md) reuses the reviewed
endpoint binary and adds an isolated dummy alias test outside all plugin
roots. The owner passed Ubuntu verification and all 13 Linux tests, followed
by both native alias tests: normal expiry and forced helper death, with
expected text, dangling aliases and fixture cleanup. See the
[vehicle results](../docs/2026-11-24-discovery-link-vehicle-results.md).
The ready bundle needs only Ubuntu checksum/syntax/
fixture verification, with no Docker, compilation, ARM execution or car
connection. See the [preparation record](../docs/2026-11-24-discovery-link-preparation.md).

## Inert endpoint prototype on Ubuntu

The [fixed-text QNX endpoint prototype](endpoint-rehearsal/README.md) is
prepared using the captured SDK interfaces. Its initial serving test failed
on an idle-timeout handling bug after a successful help-only check. The
[correction](../docs/2026-11-23-endpoint-timeout-correction.md) has 25 passing
host checks and its corrected QNX cross-build now passes offline review. Do not rerun the
initial 3df7b9161c30 build. The server has no plugin/HMI operation; its build
script does not touch milestone-7 or execute ARM code.
The corrected cross-build has now been supplied and
[reviewed](../docs/2026-11-23-endpoint-timeout-fix-build-review.md). Its
compiled retry branch matches the fix. The owner has now confirmed native
fixed-text reading, normal deadline exit 0 and post-exit lookup failure.
See the [vehicle results](../docs/2026-11-23-endpoint-vehicle-results.md).
On 24 November the restored, hash-verified copy also passed the helper-only
forced-death check: expected text, wait status 137 and endpoint unavailability.
See the [forced-death result and limits](../docs/2026-11-24-endpoint-forced-death-results.md).
A dummy discovery alias has since passed both normal expiry and forced
helper death. Manifest/HMI integration remains unverified.

## QNX resource-manager interface capture on Ubuntu

The [include-only SDK capture](resource-api-capture/README.md) obtains the
existing toolchain's declarations/macros for investigating a process-owned
endpoint. It creates no target executable and needs no BMW connection.
The separate prototype above implements an inert fixed-text endpoint,
without any manifest or plugin integration. Preprocessed vendor output
is for private review and is not committed to GitHub.

## Inert RAM lease rehearsal on Ubuntu

The [C-only rehearsal](ram-lease-rehearsal/README.md) prepares a separate
filesystem timeout experiment, with 13 passing Linux fixture checks. The
Ubuntu build script produces a QNX ELF/readelf review archive without
touching milestone-7, connecting to the BMW or executing the ARM output.
It contains no plugin activation or library loading, and guard death remains
an explicit recovery limitation. The owner has now built the QNX output;
its [offline ELF/runtime review](../docs/2026-11-21-ram-lease-build-review.md)
passes against the captured libc. On 23 November the owner completed the
verified RAM transfer, help-only startup and normal deadline/cleanup path.
See the [vehicle results and limits](../docs/2026-11-23-ram-lease-vehicle-results.md).

## Chromebook initialization-check ready bundle

The [initialization-check helper](init-check/README.md) provides offline
verification, hidden staging/read-back and guarded containment for the
separate reviewed lifecycle build. Its default does not contact the car;
there is no activation or restart command. The separately delivered ready
bundle includes the pinned candidate, which is not stored in GitHub.
29 offline filesystem-backed checks pass; vehicle use of this new helper
remains untested. See the [preparation checkpoint](../docs/2026-11-20-init-check-ready-bundle.md).

## Separate native initialization check on Ubuntu

`prepare_init_check.py` verifies the reviewed full RPM source and can create
a separate lifecycle-only source file with `--write-copy`. It never edits
the original. `build_init_check.sh` runs that preparation and builds the
distinct libNbtAadInitCheck.so using the existing QNX Docker image:

```sh
bash /path/to/build_init_check.sh ~/milestone-7
```

It preserves the full source/binary, refuses existing check-output files and
produces ~/nbt-init-check-review.tar.gz. Build and upload that archive for
offline review; no vehicle installation or execution is performed. See the
[initialization review and trial-plan limits](../docs/2026-11-20-initialization-review.md).

## Initial RPM async-get preparation on Ubuntu

`prepare_initial_rpm_get.py` prepares patch 5 against the exact reviewed
17 November `rhmiapp/nbt_aad_app.cpp`. Its default is a check only:

```sh
python3 /path/to/prepare_initial_rpm_get.py ~/milestone-7
```

After matching the source revision, explicit `--apply` preserves a backup
and adds the initial RPM request:

```sh
python3 /path/to/prepare_initial_rpm_get.py ~/milestone-7 --apply
```

Use either this helper or patch 5, once. A revision mismatch stops before
editing; preserve local changes and inspect differences instead of removing
the hash guard. The helper does not build or connect to the BMW. The
[source review](../docs/2026-11-20-initial-get-preparation.md) records the
verified baseline/output hashes and current validation limits. The owner has
since rebuilt it; the [offline build review](../docs/2026-11-20-initial-get-build-review.md)
records the result. It has not been run on the vehicle. Loading remains paused.

## Guarded stream cleanup on Ubuntu

`prepare_stream_cleanup.py` removes the two unused `<iostream>` includes from
the reviewed source revision after patches 1–3. It checks both complete source
hashes and existing backup paths before editing either file, then preserves
backups with suffix `.before-20261117-stream-cleanup`.

**The owner has already run this helper and rebuilt the candidate. Do not run
it again on that source tree.** It performs the same edits as patch 4; choose
one method only when preparing a matching earlier copy.

For a matching source copy that has not received the cleanup:

```sh
python3 /path/to/prepare_stream_cleanup.py ~/milestone-7
```

This is an Ubuntu source helper. It does not build, contact the BMW, install a
plugin or execute target code. A revision mismatch stops before edits; inspect
the difference rather than removing the hash checks. See the
[17 November checkpoint](../docs/2026-11-17-checkpoint.md) for the reviewed
output and unresolved runtime issue. The helper was validated on a separate
matching source copy; the owner then used it successfully on Ubuntu.

## Historical: stage the frozen RPM logging candidate

**Historical helper: vehicle library-loading tests and HMI activation are
currently paused following observed unit restarts.** This helper targets only
the old 15 November archive, not the rebuilt 16 November candidate. See the
[current checkpoint](../docs/2026-11-17-checkpoint.md) before further vehicle work.

Download [stage_rpm_candidate.py](stage_rpm_candidate.py) from GitHub using
**Download raw file**, then move it into **Linux files → bmw-idrive** on the
Chromebook. Run in the standard Chromebook Linux terminal, not the BMW shell:

```sh
python3 ~/bmw-idrive/stage_rpm_candidate.py
```

The default archive is `~/bmw-idrive/nbt-rpm-test-package.tar.gz`. An explicit
archive path can be passed as the sole argument. Keep the vehicle stationary
with adequate sustained power while doing vehicle work.

The helper:

- Requires the exact audited archive and all five expected payload hashes.
- Uses the existing root SSH connection at 192.168.16.101, with the observed
  ssh-rsa host-key option and normal host-key verification intact. It uses no
  embedded password/token. The short-lived multiplexed connection is closed
  on completion or error.
- Runs file operations in the OMAP node's context and verifies the known
  physical ID5 root. It refuses an existing NbtAad target, staging directory
  or symlink, rather than overwriting it.
- Creates only `/var/opt/hmi/data/ID5/.nbt-rpm-stage-09902c834a37`, copies the
  five files with noclobber and reads every file back byte-for-byte.
- Sets the candidate file permissions after transfer checks pass.

It **does not create Plugins, activate the candidate, execute its code, modify
platform libraries or restart HMI**. A failure can leave a partial hidden stage;
stop and inspect the error instead of deleting or replacing files blindly.

Success prints five `VERIFIED:` lines and:

```text
STAGED ONLY: /var/opt/hmi/data/ID5/.nbt-rpm-stage-09902c834a37
```

The helper passed ten local filesystem-backed mock transport checks covering
successful staging, existing paths/symlinks, bad inputs, interrupted transfer
and corrupted read-back. The owner subsequently verified all five file
read-backs on the vehicle. An SSH multiplexing refusal required fresh
connections and repeated password prompts. That candidate was later made
discoverable, was not observed loaded in HMI, and was rolled back to its hidden
stage. The archive itself is not stored in this repository. See the historical
[preflight](../docs/2026-11-15-vehicle-preflight.md)
and [candidate fingerprints](../docs/2026-11-15-checkpoint.md).

## Runtime-binding observer

The [Python runtime-binding observer](runtime-binding-reader/README.md) reads selected existing stock HMI/runtime pointers through the established SSH transport. Its preparation has 16 new passing synthetic tests and retains the 89 unchanged cache-reader tests. The [first owner-reported vehicle snapshot](../docs/2026-11-30-runtime-binding-vehicle-results.md) now completed; no QNX binary, method invocation, plugin activation or CDS request is part of it. The original JSON files now pass exact file-level verification.

## XML-only offline review

The [XML-only review helper](xml-only-review/README.md) reads eight pinned milestone-7 inputs and generates a separate local manifest/resource proposal. It has no network, compiler, staging or activation operation. Native XML-only behavior and any vehicle trial remain unverified; do not copy its output into a discovery root from this preparation.

## Native managed-record observer

The [managed-record reader](managed-app-reader/README.md) observes existing CAppManager metadata without triggering a scan or app construction. It supports the [XML-only observation/recovery plan](../docs/2026-11-30-xml-only-observation-recovery-plan.md). Sixteen synthetic checks and the unchanged 89 cache-reader tests now pass the [verified owner Ubuntu review](../docs/2026-11-30-xml-plan-ubuntu-results.md); the first native baseline now shows an empty manager vector, with both original reports verified. Nonempty record layout remains untested. It contains no exposure/restart or manifest-serving mechanism.

## Lookup redirect SDK review

The [lookup interface capture](lookup-redirect-review/README.md) prepares
preprocessed declarations, macros and assembly from the owner's existing
QNX Docker compiler. It checks header layouts and reply expressions before
an isolated dummy redirect is designed. It has no main(), executable,
namespace attachment, target execution or plugin operation. See the
[preparation and limits](../docs/2026-11-30-lookup-redirect-sdk-preparation.md).
The [owner QNX output](../docs/2026-11-30-lookup-redirect-ubuntu-results.md)
now passes hash, layout and assembly inspection; redirect runtime behavior
remains untested.

## Lookup reply prototype

The [pure reply builder and request policy](lookup-reply-prototype/README.md)
follow the [captured-libc protocol trace](../docs/2026-11-30-lookup-redirect-protocol-review.md).
Nine host checks pass. The Ubuntu helper runs those tests and emits QNX
assembly for the builder/SDK bindings. No namespace owner, backing-file
creation, target executable or car operation is implemented.

The [corrected owner reply build](../docs/2026-11-30-lookup-reply-ubuntu-results.md)
now passes all nine host tests and nine SDK compile-time checks; exact source
pins and ARM IOV/status stores are verified. No repeat build is requested.
Native normal-expiry redirect/held-file behavior is now recorded in the [ordinary-open vehicle result](../docs/2026-11-30-lookup-redirect-vehicle-results.md); the pure prototype itself still creates no namespace.

## Isolated dummy lookup helper/client

The [single-child trial preparation](lookup-redirect-trial/README.md) uses
fixed dummy RAM and /dev names, a direct-file control, raw/unbuffered stdio
handles and bounded normal/forced-death modes. Its frozen source passes
31 host checks including ownership and blocked-output cases. The Linux
stand-in is not a QNX redirect. The owner script only cross-builds/captures
metadata; no target execution, HMI operation or milestone-7 change occurs.
See the [scope and remaining gates](../docs/2026-11-30-lookup-trial-preparation.md).

The [owner trial build](../docs/2026-11-30-lookup-trial-ubuntu-results.md) now
passes all 31 tests and ELF/import inspection: libc.so.3 only, 57 strong
imports and a matching four-byte errno COPY object. No target execution
has occurred; a vehicle capture package remains to be prepared.

Revision 2 follows the [external review and captured-libc checks](../docs/2026-11-30-lookup-trial-review-followup.md):
no srcmsglen dependency, ordinary readonly OPEN only, no callback stdout,
and a provisional result with a strict exit/stream/record gate. All 44 host
checks pass; a new QNX build/import review is pending. The old executable
is superseded for a vehicle trial.


## Current lookup and metadata results — 1 December

The [revision-2 ordinary-open owner build](../docs/2026-11-30-lookup-trial-r2-ubuntu-results.md)
subsequently passed review, then the [original native capture](../docs/2026-11-30-lookup-redirect-vehicle-results.md)
passed strict reassessment in 10117 ms. Its [capture client](lookup-trial-client/README.md)
is preserved as the older separate control; no repeat is requested.

The [stat operation policy](lookup-stat-prototype/README.md) and
[complete-frame/SDK wrapper](lookup-stat-frame/README.md) feed the separate
[dummy metadata trial](lookup-metadata-trial/README.md). The first native
request exposed the 2048-versus-2056 context-capacity assumption. The
[bounded revision-2 correction and owner build](../docs/2026-12-01-lookup-metadata-capacity-ubuntu-results.md)
now pass all 77 host checks and compiled/import review. The exact frame is
still 56 bytes, with unchanged operation/identity/lifecycle requirements.

The [authentication-updated client](lookup-metadata-client/README.md) has
31 host checks and uses the unchanged 13-test assessor (44 combined). It
limits each SSH connection to one password prompt without filtering stderr.
The [new accepted native capture](../docs/2026-12-01-lookup-metadata-auth-vehicle-results.md)
now passes original-file verification in 10119 ms, including zero-byte stderr.
Both previous rejected captures are retained as distinct evidence. The pure
host tests do not themselves validate QNX or establish live RPM.

No QNX ELF, SDK output, BMW library or raw vehicle capture is published in
these source directories. A frozen ready package requires the separately
reviewed owner binary and audit; this checkout is not an installer for HMI.
Actual HMI/CDS/RPM work remains paused pending the remaining gates in
[STATUS.md](../STATUS.md). No successful dummy control needs repeating.
