# XML-only observation and recovery plan — 30 November 2026

**Current executable scope: offline review and a later read-only baseline
observation only. There is no activation command or ready vehicle exposure
package in this plan.** The reviewed four-file XML proposal remains local.
The purpose is to distinguish native discovery/admission/resource handling
from our custom C++ library. No CDS subscription or RPM request is included.

## Fixed identity and preserved controls

The [owner-generated proposal](2026-11-30-xml-only-ubuntu-review-results.md)
is the input: NbtAadXmlOnlyCheck.manifest, 549 bytes, SHA-256
`0f593cb72de523538875df1b08237bb86a7de2da7ff9bab525663f1e2b0b2a0f`,
file marker `{xmlOnly}`, autoStart=no, Etch connector 210, and the three
unchanged NbtAad resources. The original source/binaries, old hidden full-RPM
stage and hidden initialization-only stage must be preserved. No library,
firmware key, coding value, factory startup file or watchdog is to be changed.

The eventual lexical discovery directory would be the new leaf
`/var/opt/hmi/data/ID5/Plugins/NbtAadXmlOnlyCheck` under the already-observed
RW root. A future preflight must confirm its physical root is still
`/fs/sda1/opt/hmi/data/ID5`, reject existing/linked conflicting leaves,
and inspect all registered RO/RW roots for name, connector 210 and inherited
UI/action/focus-ID conflicts. The proposal's native-facing resource paths
must resolve to stable files for the lifetime of any created app.

These are proposed identities, not mkdir/mv/ln instructions. No exposure
path is created by the Ubuntu preparation or the read-only observer.

## Gates before any actual exposure

| Gate | Existing evidence | Required before exposure |
| --- | --- | --- |
| Artifact identity | Exact owner/cloud payload match, XML/ZIP/hash checks | Fresh local pins and future source read-backs |
| Observable native stages | New read-only managed-record observer passes host fixtures | Owner Ubuntu check, then a native baseline with candidates hidden |
| Stable opened-file lifetime | Ordinary stdio reads and endpoint disappearance were tested separately | A concrete mechanism that blocks new discovery without revoking an already-open native manifest stream |
| Triggering a single native scan | Registered paths observed; native manager code traced | A supported scan or HMI-only restart path whose effect on RAM/helper lifetime is established |
| Containment and recovery | Prior reverse move works; process-owned names disappear on helper death | Exact ownership-checked revocation, evidence collection and a confirmed response to lost SSH/HMI instability |
| Resource/UI effects | Existing description/assets preserved | ID collision and inherited UI/action review; no unreviewed interaction |

The last four gates are not resolved by a completed local payload or a stable
screen. A full head-unit restart can destroy a RAM provider before HMI scans;
ignition-off may not stop HMI or clear RAM. Neither may be treated as a
verified HMI-only scan trigger. Do not use guessed kill/restart commands,
internal function calls or raw flag writes to force a scan.

## Why the old expiring data endpoint is not this recovery mechanism

The native file reader performs fopen, seek-end, ftell, rewind, full fread and
close. Its [reviewed error path](2026-11-25-larger-body-endpoint-assessment.md)
does not explicitly reject ftell==-1. The held-descriptor vehicle experiment
proved that provider expiry makes operations on an open endpoint fail.

Combining those results does not establish safe native manifest reading
across expiry. It is therefore not acceptable to substitute real XML into
the old ten-second data endpoint and assume that deadline exit is containment.
An HMI memory/file-operation hang is also outside the scope of a local SSH
client timeout. Closing the discovery name must be distinguished from ending
service to an existing descriptor.

Preferred design to investigate: a process-owned **lookup-only redirect**
leading to an immutable ordinary RAM backing file. New lookups disappear
when the namespace owner dies, but a completed open would belong to the RAM
filesystem and continue seeking/reading independently. Existing SDK capture
contains `_IO_CONNECT_RET_LINK` and `struct _io_connect_link_reply`; that is
interface evidence, not a working implementation. No redirect helper is
implemented or approved by this plan.

An alternative design could revoke the pathname and drain existing handles,
but it must establish detach/open semantics and cannot call an unbounded
drain a whole-trial deadline. A hard stop must not silently reintroduce the
open-stream failure. No unverified substitute is prescribed here.

Any redirect/lifetime prototype must first be tested outside plugin roots
with fixed dummy bytes: lookup and metadata, native stdio seek/length/read,
held raw and stdio handles across normal expiry and forced owner death,
new-open failure, unchanged backing bytes, and cleanup/ownership behavior.
It must preserve the old reviewed C-only binaries and contain no XML/HMI
operation. A successful prototype would close only this gate.

## Read-only native-stage observation

The [managed-record observer](../tools/managed-app-reader/README.md) reuses
the existing SSHMemory/Snapshot transport and follows only an existing
CAppManager singleton/vector. It invokes no lookup, scan, constructor,
method, function pointer, activation or restart. It checks six code/header
fingerprints, the manager and record vtables, vector bounds, BMW string
headers/lengths, flags and existing pointers, then rechecks visited regions.

The separate native-record metadata is needed because neither a missing
custom-library mapping nor missing custom log is a failure criterion for
an XML-only app. Our plugin's INIT CHECK banners cannot appear without it.
A directory path being registered also does not prove a record was admitted.

| Observation | What it supports | What it does not establish |
| --- | --- | --- |
| Retained named record with expected directory/manifest/file fields | Current manager has a matching parsed record | Scan timing, app creation or resource/lifecycle completion |
| XML-only flag true and raw state marker 2 | Matches the native managed-init branch and marker handling | Full description/resource parsing or callback completion |
| Nonzero app pointer, XML-only flag true, descriptor pointer zero, native base vtable | Current record holds an object matching the stock base-app path | How long it has lived, successful start or future shutdown |
| Raw marker 3 | Native create-success path stores this marker | All later lifecycle stages |
| Raw marker 4 | Set **before** app start() is invoked | Start/onInit returned successfully; it can represent in-flight work |
| Raw marker 5 | Set **before** a later activation call | Activation completion or screen stability |
| No matching record | Absent in this snapshot | Never scanned/admitted, or absence in another manager/scope/history |

State markers are reported raw; the observer never converts a high number
into a completed-lifecycle verdict. The active autoStart=no proposal may
remain at the manifest-record stage without XML-only initialization or an
app instance. That is not permission to change autoStart to yes. First exposure,
if later authorized, targets record retention only. Any intentional entry
interaction/app construction is a separate reviewed step, because the
inherited AA-labelled controls have not been adapted for this experiment.

## Ordered procedure once the gates have actual evidence

1. Capture the fresh HMI identity, stable-screen/power conditions, package
   pins, absent trial paths/records and all ID conflicts. Establish which
   existing stock records provide baseline type/layout observations.
2. Stage only verified immutable resources/backing data outside discovery
   roots. Run read-back checks and a no-exposure containment rehearsal.
3. Check both owned namespace revocation and opened-file lifetime. Ensure
   old candidates stay hidden, the new leaf is fresh and any helper lifetime
   crosses the intended single scan trigger. If not, stop before exposure.
4. Expose only the exact autoStart=no XML-only proposal for one bounded
   discovery opportunity. Native method injection or repeated reboot attempts
   are not part of the procedure. No custom shared library is available in it.
5. Observe fresh native records and identity without interacting with inherited
   AA controls. Record raw markers/pointers and screen behavior. Do not infer
   start completion or RPM from a record or screenshot.
6. Revoke future discovery using the verified ownership mechanism. Preserve
   ordinary backing resources while the HMI may still hold/use them. Path
   revocation does not remove a cached record or unload an existing app.
7. Verify post-revocation behavior with the established scan/restart procedure,
   obtain fresh identity and preserve complete reports. A stale PID is not a
   valid negative observation. Cleanup is limited to exact owned trial paths.

These are sequencing requirements. Steps 2–7 do not yet have implemented,
reviewed target commands, so the runnable workflow stops at the read-only
baseline. It must not grow an activation operation merely because host
unit tests pass.

## Stop/recovery cases and evidence to keep

- Any hash/type/layout/ID conflict: do not expose or repair state. Preserve
  the stopped report and original files.
- Helper timeout/death: future lookups must fail while already-open ordinary
  backing descriptors remain usable. Otherwise the lifetime gate fails.
- New HMI PID, blank/restarting screen, unexpected record/type or interrupted
  read: stop the trial; preserve identity, captures and helper/SSH exit status.
  Do not force another load, linker resolution or reboot to obtain a pass.
- Lost SSH: local client termination does not prove target revocation. The
  independently verified namespace-owner behavior and known recovery route
  must cover this before exposure; if they do not, that trial is not ready.
- Cached app after pathname revocation: not a containment failure by itself,
  but also not proof of unloading. Keep its resources until a verified later
  process lifetime boundary; never claim a stopped endpoint removed its code.

Keep separate outcomes for artifact/transport integrity, record admission,
native object creation, lifecycle return/completion, UI stability and recovery.
The overall result is incomplete if any required observation is missing.
No result in this control verifies CDS delivery, RPM, DME diagnostics or
Android Auto coexistence. Those remain later milestones.

## Current Ubuntu action

The source-only preparation bundles this plan, the managed-record reader,
its profile/tests and the unchanged cache-reader dependency/tests. The host
runner verifies pins, runs synthetic tests and writes a labelled local
review archive. It has no real SSH or activation operation. No new QNX
compile or change to milestone-7 is needed for this preparation.

## Follow-up after the normal-expiry lookup trial

The [original native dummy capture](2026-11-30-lookup-redirect-vehicle-results.md)
now verifies ordinary backing-file access through held raw/unbuffered stdio
handles after normal lookup-helper expiry. Forced death and emergency paths
remain unverified, so the broader lifetime gate is not closed. The
[metadata/scan follow-up](2026-11-30-xml-discovery-metadata-followup.md)
also confirms that HMI stat uses a separate combined request profile, which
the proven OPEN-only helper refuses. A bounded pure stat policy is prepared
for Ubuntu SDK assembly review; complete-message framing and native metadata
behavior are not implemented. The internal addPlugins scan path has no
established supported external trigger. Exposure/activation stays paused.


## 1 December follow-up: accepted metadata control

The [new clean revision-2 capture](2026-12-01-lookup-metadata-auth-vehicle-results.md)
now verifies the normal-expiry dummy stat/open/held-file/cleanup controls with
all four original files and unchanged strict gate/client ACCEPT. The first
capacity refusal and the later authentication-contaminated capture remain
REJECT. The [bounded correction and owner build](2026-12-01-lookup-metadata-capacity-ubuntu-results.md)
validate the 2056-byte context cap; the resource request remains 2048 and the
complete metadata frame remains exactly 56 bytes.

This supplies the tested normal-path metadata and opened-file lifetime
evidence. It does not establish directory enumeration, manifest/resource
parsing, a supported external scan trigger, forced provider death, guard
recovery or safe HMI loading. The historical preliminary statements above
about an unimplemented stat parser describe the earlier 30 November step;
its implementation and qualified native result are now recorded separately.
No exposure/activation command or further dummy rerun follows from this result.

## 4 December observation check

All four managed-record observer files passed their source hashes and all
16 Linux tests passed. An additional synthetic check showed that the observer
can report `NbtAadXmlOnlyCheck` with file marker `{xmlOnly}`, autoStart off,
and both the app and descriptor pointers zero. That is the expected scope of
the first discovery observation. A named record with those fields can
establish manifest registration before any app instance exists.

A second synthetic snapshot confirmed that the observer can report the
trial name absent even while another app record remains. For a real control,
compare the named record and its manifest fields against a fresh preflight
snapshot. Record HMI process identity and screen responsiveness separately.
An absent name is evidence about that snapshot. Removing the trial path can
leave a retained record, so use a verified lifecycle boundary before treating
absence as evidence of cleanup.

These checks leave the first native nonempty record layout, supported scan
trigger and SSH-loss recovery open. The observer was exercised offline.

Claude's cross-check of the saved records found no supported external
discovery trigger and no demonstrated recovery from SSH loss during a
controlled trial. The earlier SSH resets were incidental to loader work.
The delivered SIGHUP and forced endpoint death tests each cover their own
dummy case. Normal lookup and metadata expiry do not establish how HMI
would recover or whether a cached app record would disappear.

For discovery, a supported entry point and its effect on the scan need
evidence beyond an internal scanner reference. For recovery, a controlled
disconnect with a dummy fixture could measure whether that fixture is
revoked without the test connection. Recovery of the head unit and its
retained records would still need separate evidence. The
[scan trace](2026-11-30-xml-discovery-metadata-followup.md) and
[signal rehearsal](2026-11-23-ram-lease-vehicle-results.md) document the
current bounds.

### Startup and restart evidence

The saved startup comparison archives concern the QNX compiler's executable
startup objects. The captured HMI startup path reaches the native scanner.
The post-restart capture records a running HMI and watchdog heartbeat logs
after the earlier loader incident. It lacks a before-and-after capture
around a documented reset action and cannot establish which processes or
RAM fixtures survived. A historical PID can recur after a reboot.

A stock-only observation of a documented action for this vehicle would
need the HMI process identity, OMAP and Jacinto uptime, and iDrive
responsiveness on both sides of the action. This distinguishes a display
refresh, an HMI restart and a wider head-unit restart. It leaves discovery
and retained-record cleanup to be measured separately.

### Stock restart observation on 4 December

The owner held the audio volume/power knob for 30 seconds with the XML-only
control kept hidden. The original SSH session dropped and a fresh connection
worked afterward. On OMAP, `HmiMain3D` changed from PID `278582` to
`274486`, confirming process replacement. Both nodes responded after
reconnection. Their default 1979 boot timestamps leave the extent of the reset
unknown. The observation establishes one stock restart and reconnect
sequence. Discovery of the control and recovery with a trial present
remain unmeasured.

### Follow-up with RAM markers

Before a stock knob restart, the owner read back plain-text markers from
Jacinto's `/dev/shmem` and OMAP's `/ramdisk/mm`. SSH reset during the
restart. After reconnecting, both exact paths returned `No such file or
directory`. The post-reconnect HMI PID was `274486`. That PID alone cannot
identify which nodes rebooted.

The proposed RAM-backed XML control requires its OMAP backing files across
the discovery event. This restart cannot be relied on to preserve them.
Keep the XML control hidden until a supported discovery route with the
required file lifetime is established.

### Community reset reference reviewed on 7 December

Claude identified an `appreset` reference in a community installation
guide for an app installed on persistent storage. This provides a lead.
The saved evidence does not establish the action's scope on the vehicle's
1903 build, whether it reaches the scanner, or whether OMAP RAM survives.
The separate 2211 firmware is useful as a reference, but its behavior
cannot establish those properties on this vehicle.

The knob restart replaced HMI and cleared the tested temporary files.
Persistent backing would change the trial's recovery requirements because
a reset could leave the trial files available for discovery again.
Discovery, file lifetime and recovery with the control present remain
open. Leave the XML-only vehicle session unscheduled.

Claude's follow-up stopped at the reset utility. Neither the reset utility
nor its receiving service was identified in the saved material. The vehicle
`HmiMain3D` is still available in the shared review workspace and its
`027cf939…` hash was rechecked. It supplies downstream startup evidence.
The reset dispatch, restart scope and RAM survival remain unverified.

Claude used the matching vehicle executable to recheck the registered-root
loop. The plain writable `Plugins` root participates when registered and
the coded-name filter applies to `PluginsCoded`. At scan time, the child
path must resolve to a directory and the manifest metadata check must
succeed. A successful metadata check only establishes eligibility for
further processing. The manifest still has to open and the resources must
remain available when read. These observations agree with the
[metadata review](2026-11-30-xml-discovery-metadata-followup.md) and leave
the external trigger and recovery requirements open.

The saved [CarPlay Advanced restart wrapper](https://github.com/st1ng/nbtevo-carplay-advanced/blob/9a80636b5d8c6eee259105a5e9311b912935a9c7/carplay-advanced.sh#L398)
can fall back to a separate system reboot when its shell survives the
application reset attempt. It explicitly accounts for a successful
command return without a restart. A reboot observed after that wrapper
does not isolate the effect of the application reset. The saved vehicle
restart capture contains no matching command or event to establish its
effect on the M140i.
