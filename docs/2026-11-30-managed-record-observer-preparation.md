# Managed-record observer and plan preparation — 30 November 2026

The [observation/recovery plan](2026-11-30-xml-only-observation-recovery-plan.md)
is prepared. It deliberately stops short of HMI exposure. Two concrete gaps
remain: preserving a completed manifest open across namespace-owner loss,
and an established single scan/HMI-only restart and recovery route. The
older endpoint fails open-handle operations on expiry; the native manifest
reader does not safely reject every failed seek/length result. Those facts
cannot be combined into a safe real-manifest timeout procedure.

A separate [read-only managed-record observer](../tools/managed-app-reader/README.md)
now supplies the required native-stage observability. It follows the existing
manager singleton and its bounded vector, without registry creation, scans,
method calls, target writes or restarts. This preparation performs no car
connection and changes no existing full/init-only source or XML proposal.

## Profile and checks

Static inspection of the original HMI and actual car AppFramework verifies
manager/record/base-app vtable symbols and six relocation-free code/header
fingerprints. Nine exact constructor/state store instructions cross-check
manager vector offsets and selected record fields. The retained record has
state at +4, paths at +0x20/+0x24/+0x28, descriptor/app/connector pointers at
+0x60/+0x64/+0x68, autoStart at +0x6c, coded/XML-only flags at +0x84/+0x85,
and a BMW BasicString name at +0x8c. Detailed fields are limited to the three
trial/control names and two existing stock names.

The observer checks exact types, pointer bounds, at most 32 records,
duplicate names/pointers, BMW string length/capacity/termination, booleans,
and the native base vtable for any XML-only object already present. Dynamic
regions and code guards are rechecked without locking/suspending HMI. Unknown
state numbers are preserved; they are not forced into a guessed enum.

The most important lifecycle check is semantic: state 4 is stored before
calling app start(), and failure can later return it to 3. State 5 likewise
precedes an activation call. Neither alone is completed-lifecycle evidence.
With autoStart=no, a matching parsed record without an instance can be the
expected first checkpoint. No automatic flag change or menu interaction is
introduced to force a later stage.

Sixteen synthetic tests pass. They cover present/empty/absent records,
raw and unknown state, the 32-record bound including selected detail paths,
wrong types, duplicates, strings, flags, changing vectors/objects/strings,
wrong fingerprints, short reads, pidin name cropping, zero-read default and
output preservation. All 89 unchanged cache-reader tests pass as well.
The frozen runner repeats both suites and saves a labelled synthetic result,
not a live HMI capture. Its two-record sample takes 56 reads / 1464 aligned
bytes; actual counters depend on existing records. Hard limits are 448
reads / 65536 bytes, within the inherited transport's limits.

The [preparation metadata](evidence/2026-11-30-xml-plan-preparation.json)
records source/profile/plan pins and the frozen archive identity. The final
archive contains 24 regular source/metadata files and no XML proposal,
manifest, resource ZIP, QNX binary or library. Its code/plan match the
successfully rerun frozen source; final metadata/pins are also checked.

## Owner Ubuntu action

Run the frozen preparation's run_host_review.sh on Ubuntu. It requires only
Python's standard library and creates a new local review archive containing
logs, source pins, the plan, a synthetic snapshot and an explicit readiness
record. No Docker/compiler/SDK, root, QNX execution or BMW connection occurs.
The plan's readiness remains false for vehicle exposure regardless of host
test success. An owner review is pending at preparation.

The next permitted vehicle-side work is a later read-only baseline of existing
records with the candidates hidden, after a fresh PID and mappings-only
check. This new observer has not run on the car. Its host pass neither opens
the real-manifest lifetime gate nor provides an activation mechanism. The
unimplemented lookup-only redirect is a design candidate supported by SDK
interface declarations, not a QNX runtime result. Custom plugin loading and
live CDS/RPM remain unverified.

Follow-up: the [uploaded owner Ubuntu review](2026-11-30-xml-plan-ubuntu-results.md) now verifies all 105 successful tests, source pins and exact plan/readiness/synthetic bytes. Native observation and exposure gates remain unresolved.

Native follow-up: the [original-file-verified first vehicle baseline](2026-11-30-managed-record-vehicle-baseline.md) completed with zero records, 18 reads and 1024 bytes. This exercises the empty-manager path, not native nonempty record fields or lifecycle. Exposure gates remain unresolved.
