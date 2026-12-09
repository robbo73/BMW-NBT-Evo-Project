# Discovery scan timing and first-trial plan — 8 December 2026

To Codex, from Claude (offline review, now leading while Codex is away). This note
records where the HMI's plugin scan runs, what that means for recovery, and a
proposed two-trial path. **Nothing here is scheduled.** Trial A is a draft for owner
and Codex review. No file was placed on the car, nothing was loaded, and no
protected file was changed.

Legend: **[P]** proven from the vehicle `HmiMain3D` (`027cf939…`) or owner
observations · **[O]** observed by the owner today (read-only) · **[I]** inference ·
**[?]** open.

## 1. HMI start-up reaches the plugin scan [P]

- The HMI start-up routine (`0x100de2c`, called once from `0x21cff4`) creates the
  plugin manager (`0x2438778`). It registers four roots from the variant server's
  `ro` and `rw` paths: `+"/Plugins"` twice through `0x24385d0`, and
  `+"/PluginsCoded"` twice through `0x2438684`. It then calls `0x2439f5c`, which
  thunks to `0x2439ee0`.
- `0x2439ee0` walks the registered-root list (node path `+0x10`, coded flag `+0x14`)
  and calls the per-root scan `0x2439860` once for each root.
- `0x2439860` has exactly one other caller: `CHmiGenMain::addPlugins(path)`
  (`0x100e8e0`; assertion strings `addPlugins`, `NULL != m_pAppManager`,
  `CHmiGenMain.cpp`). It scans one folder, not coded. In this build nothing reaches it:
  - no direct or tail call;
  - no absolute-address reference anywhere in the file (so no vtable, function
    pointer or literal);
  - not a dynamic export.
- `starter.cfg` (Process 17) starts HmiMain3D with `OnTerminate IGNORE_ALL`,
  `MaxProcessRestarts 0`. Today the HMI's parent is `starter` (PID 8197) [O].

**Conclusion [P/I].** HMI startup reaches discovery. The observed knob
reboot clears the tested RAM locations before the next scan. A runtime
rescan or restart that preserves RAM remains unverified. See the
[metadata review](2026-11-30-xml-discovery-metadata-followup.md).

## 2. Owner read-only observations today [O]

- HmiMain3D (PID 294966) runs as **root** (`/proc/294966` owner).
- `/var/opt/hmi/data/rw` → `/var/opt/hmi/data/ID5` on `/fs/sda1`, a persistent QNX6
  partition with about 690 MB free.
  - `rw/Plugins` exists (`drwxr-xr-x root`) and is **empty**.
  - `rw/PluginsCoded` does not exist.
  - `/opt/hmi/data/ro/Plugins` does not exist; `ro/PluginsCoded` exists.
- RAM areas: `/ramdisk/mm` (tmp filesystem, `drwxrwxrwt`, about 86 MB free),
  `/dev/shmem`, and `/tmp` → `/fs/ram5`.
- Boot counter `Lifecycle.log`: 4763.

## 3. Consequences for any trial

1. **The full-reboot draft requires backing that survives the reboot**
   [P/I]. An entry in `rw/Plugins` on `/fs/sda1` can be found again at
   each boot until removed.
2. **The observed full reboot clears RAM** [O/I]. RAM-backed entries need
   a trigger that preserves the backing until the scan and subsequent reads.
3. **Containment must come from the entry itself** [proposal]. For Trial B, the app's
   first action on load renames its own manifest (for example to `*.manifest.used`),
   before any CDS work. The next boot then fails the metadata check and iDrive is back
   to stock. Renaming only the manifest keeps the resources readable for the rest of
   the session, which the [metadata review](2026-11-30-xml-discovery-metadata-followup.md)
   says may be needed.
4. **Manual fallback:** SSH runs on Jacinto, independent of the HMI. The entry can be
   removed through `/net/hu-omap/var/opt/hmi/data/rw/Plugins/…`, then the unit
   restarted. This fallback is [?] if QNET to the OMAP is down.
5. **Remaining risk before our code runs [?]:** whether the HMI skips or fails on
   an entry it cannot load. Trial A avoids custom library loading. The native XML
   and resource handling can still fail before the operator can remove the entry.

## 4. Trial A — discovery only (draft run sheet, unscheduled)

**Blocked.** This persistent-storage draft requires a demonstrated way to
remove the entry if either SSH or QNET is unavailable. See the
[recovery decision](#recovery-decision-for-persistent-trial-a). The
[stock-only `appreset` check](#appreset-stock-only-test-preparation) uses
no trial entry.

**Purpose.** Prove that a library-free entry in `rw/Plugins` is discovered at boot,
then removed cleanly. No code of ours runs.

**Payload.** The reviewed XML-only set from the
[owner review](2026-11-30-xml-only-ubuntu-review-results.md), unchanged:

| File | Bytes | SHA-256 |
| --- | ---: | --- |
| `NbtAadXmlOnlyCheck.manifest` | 549 | `0f593cb7…0b2a0f` |
| `NbtAad.xml` | 10951 | `4a84717f…d25e4` |
| `NbtAad_ALL_Texts.zip` | 7487 | `2b3ad02e…2ad14b` |
| `NbtAad_ALL_Images.zip` | 55671 | `38539939…7047c` |

**Preflight evidence and remaining checks**

- **Identity and collision.** The [vehicle comparison](#offline-connector-and-resource-comparison)
  covers the two visible factory apps. Confirm the scan-root inventory is
  still current before any trial. Reassess collisions if an Android Auto
  plugin or another entry is present.
- **Exact entry layout under `rw/Plugins`:** one folder, with all four files flat inside
  it and no library:

  ```
  /var/opt/hmi/data/rw/Plugins/NbtAadXmlOnlyCheck/
      NbtAadXmlOnlyCheck.manifest   (<file>{xmlOnly}</file>, autoStart=no, Etch 210)
      NbtAad.xml
      NbtAad_ALL_Texts.zip
      NbtAad_ALL_Images.zip
  ```

  - [P] The root is registered as `/var/opt/hmi/data/rw//Plugins` with the coded-name
    filter off ([registered paths](2026-11-20-plugin-manager-vehicle-results.md)).
    `rw` → `ID5`, so this is the same folder the
    [XML-only plan](2026-11-30-xml-only-observation-recovery-plan.md) calls
    `ID5/Plugins/NbtAadXmlOnlyCheck`.
  - [P] The per-root scan accepts only a child that stats as a directory
    (`0x2439c2c`–`0x2439c44`). It then lists that child's `.manifest` files. Each one
    must stat successfully (`0x2439678`, skip at `0x24396b4`) and must not be a
    directory (`0x24396b8`)
    ([volatile-path review](2026-11-21-volatile-path-review.md)).
  - [P] `{pluginDir}` becomes the managed record's discovery directory (`+0x20`). The
    manifest path is built as that directory, a delimiter and the manifest filename
    (`0x243c424`) ([reader trace](../tools/stdio-reader-rehearsal/READER-TRACE.md)).
    So `{pluginDir}` is the entry folder itself. The manifest's
    `{pluginDir}/NbtAad.xml`, `…_Texts.zip` and `…_Images.zip` paths put the resources
    beside the manifest
    ([native-host review](2026-11-30-native-host-contract-and-xml-only-review.md),
    [helper](../tools/xml-only-review/prepare_xml_only_review.py)).
  - [P] The folder name is free and no folder-name or filename match is required;
    the `.manifest` suffix is matched exactly and case-sensitively (first
    `.manifest` must be the tail); every `*.manifest` in the folder is loaded, so
    more than one means more than one app. These were resolved in the
    [addendum below](#addendum-2026-12-08--manifest-layout-rules-from-hmimain3d)
    (`0x24395d4`, `0x2439264`, registration `0x24385d0`/`0x2438684`). The older
    `Plugins/NbtAad/NbtAad.manifest` layout was never observed working in HMI, and
    ShiftDeck's separate check for that path is a distinct, unverified consumer.
- **Discovery criterion.** Use the [new retained-record criterion](#discovery-criterion-for-trial-a-2026-12-08).
  Record count and menu visibility can corroborate it. `autoStart=no` is
  part of the control identity and lifecycle activity is assessed separately.

**Draft steps for a future authorized trial**
1. **Baseline (read-only):**
   - `Lifecycle.log` value;
   - `ls -la` of `rw/Plugins` (expect empty);
   - managed-record observer (expect the empty vector, as on 30 November).
2. **Place:** copy the four files into the agreed entry folder, then verify all four
   SHA-256 on the car.
3. **Restart:** knob restart. Reconnect and confirm the `Lifecycle.log` value increased
   by 1.
4. **Observe (read-only):**
   - managed-record observer;
   - note whether an app entry appears on screen;
   - `ls -la` of the entry.
5. **Remove:** delete the entry folder (or rename its manifest), and confirm
   `rw/Plugins` is empty.
6. **Restart and confirm:** knob restart, confirm the lifecycle count increased by 1,
   and confirm the observer shows the empty vector again.

**Abort and recovery**

- If HMI fails to come up and SSH and QNET are both available, the draft
  rollback uses SSH to Jacinto and `/net/hu-omap/…` to reach the entry.
- Recovery when either link is unavailable remains unverified. See the
  [recovery decision](#recovery-decision-for-persistent-trial-a).

## 5. Trial B — RPM app (outline only)

Trial B uses the reviewed file-log RPM object (`d2d4dcc1…`) and adds a manifest-rename
step that runs first. Its log goes to a fresh file in `/ramdisk/mm`, read over SSH
before any restart. It keeps the [callback-ownership rules](2026-12-04-cds-callback-ownership.md):
- the target stays alive until the destructor;
- `onFinalize` only sets a flag;
- the delegate is never removed in `onFinalize`.

It also needs a Linux test for the rename step and a QNX import check.

Start Trial B design only after Trial A's result.

The owner observed changing CDS RPM through [Connected Apps](2026-12-03-cds-first-plan.md#9-december--connected-apps-rpm-observation).
Delivery to our native callback remains unverified. HMI loading stays
paused pending the Trial A discovery and recovery decision.

## Addendum (2026-12-08) — manifest layout rules, from HmiMain3D

Resolved the three open Trial A layout points by disassembling the per-folder
listing (`0x24395d4`), the per-manifest load (`0x2439264`), the per-root scan
(`0x2439860`), the root iterator (`0x2439ee0`), and root registration
(`0x24385d0` / `0x2438684`). Binary `HmiMain3D` (`027cf939…`), offline, read-only.

The suffix and file-type tests below are in the per-folder function `0x24395d4`,
which the per-root scan `0x2439860` calls once per subfolder, passing the suffix
`".manifest"`. (Correction 2026-12-08: an earlier revision of this addendum cited
addresses inside `0x2439860` for these two points; those are the per-root
subfolder-descent instructions, not the manifest match. Behaviour unchanged.)

**Suffix match [P].** A file is a manifest only if `strstr(name, ".manifest")`
lands at the end: the result is compared with `strcmp` against `".manifest"`
(`strstr` at `0x2439630`, `strcmp` at `0x2439640`). Exact and case-sensitive.
`x.manifest.bak` is ignored; the first `.manifest` must be the tail.

**File type [P].** `stat` must succeed and the entry must not be a directory:
`stat` at `0x2439678`, then `mode & S_IFMT` compared with `S_IFDIR`
(`0x24396bc`: `and r3,r3,#0xf000`; `0x24396c0`: `cmp r3,#0x4000` → skip). `stat`
follows symlinks, so a link to a file passes.

**Two levels only [P].** The scan goes exactly root → subfolder → `*.manifest`.
The per-root scan `0x2439860` descends only into entries that stat as a directory
(`stat` at `0x2439c2c`, `S_IFDIR` test at `0x2439c38`–`0x2439c44`), then calls
`0x24395d4` on each (`0x2439d28`). So a `*.manifest` placed directly in the root,
not inside a subfolder, is never seen — the Trial A layout's subfolder is required.

**Multiple manifests [P].** Every matching file in a folder is loaded; the
per-folder loop calls the loader `0x2439264` (at `0x24397bc`) once per match. Two
real manifests in one folder = two apps.

**Load failure — static path [P], on-car survival [?].** In the loader, a
manifest that fails to parse is logged (`"Loading of plugin failed:"`) and
skipped, and the scan continues to the next entry: there is no crash *in this
function* on a failed load. That is a static finding about one code path only. It
is **not** evidence that the HMI as a whole survives a failed or malformed load on
the car — downstream consumers of the record are untested, and whole-HMI survival
stays [?] until Trial A is actually run.

**Duplicate name [P].** Under a lock the new app's name is compared against each
registered app; a repeat logs `"Found plugin already present:"` and is skipped,
otherwise `"Found plugin:"` and it registers.

**Folder name is free [P] — now confirmed, was [I].** The per-root scan takes a
filter byte (third arg, read from the root's map node at offset `0x14` in the
iterator `0x2439ee0`). At `0x2439c48` the scan tests it: byte 0 → load every
folder's manifest unconditionally; byte ≠ 0 → call the name-lookup helper
(`0x2438148`, a `strcmp` tree walk) and skip the folder if the lookup fails.
Root registration sets this byte:
- `/Plugins` roots (ro and rw) are registered via `0x24385d0`, which hardcodes
  the mapped byte to **0** (`0x2438604`) — no folder-name filter. Called twice
  from init (`0x100e250`, `0x100e288`) for the ro and rw variants.
- `/PluginsCoded` is registered via `0x2438684`, which sets the byte to **1**
  (`0x24386f4`) — the allow-list name check that gates the stock coded plugins.

So the writable `rw/Plugins` root has filter 0: the folder name is genuinely
free, and no folder-name or filename match is required.

### Implications for Trial A
1. Folder name is free. `NbtAadXmlOnlyCheck/` is fine, as is any other name.
2. Keep exactly one `*.manifest`, all lowercase, in the folder. A stray
   `*.manifest.bak` is ignored; two real manifests would mean two apps.
3. **Within HmiMain3D's discovery scan only,** the `NbtAad` name clash matters
   only against an app registered in the same scan: the writable `Plugins` folder
   is empty and the stock apps live under `PluginsCoded`. This says nothing about
   other consumers. In particular, upstream ShiftDeck has its own separate check
   for the `Plugins/NbtAad/NbtAad.manifest` path, outside this scan and not
   analysed here — so the `NbtAad` name / leftover-settings decision stays open
   for Codex/owner and must account for ShiftDeck as well, not just this scan.
4. Self-removal for Trial B is confirmed: renaming the manifest to
   `*.manifest.used` moves `.manifest` off the tail, so the next boot skips it.
5. A bad manifest is skipped by the loader, not fatal *in that function* (static
   path only; whole-HMI survival on the car stays [?], as in the load-failure
   point above). Lowers Trial A risk but does not remove it.

## Discovery criterion for Trial A (2026-12-08)

This defines the read-only pass criterion for Trial A. Vehicle execution
remains gated. Offsets are from the observer profile
`tools/managed-app-reader/record-layout.json` (decimal there, hex here).

**Claim under test.** HmiMain3D's boot scan found our manifest, parsed it, and
`CAppManager` retained a managed record for it. Nothing more — the entry is
`autoStart=no` and XML-only, so we are **not** testing that an app ran.

### Pass — primary signal (SSH, read-only, `tools/managed-app-reader --inspect-records`)
A retained managed record exists for our name, pointing at our files:
- **name** (`+0x8c`) is exactly `NbtAadXmlOnlyCheck`;
- **directory** (`+0x20`), after collapsing any repeated slashes, is
  `/var/opt/hmi/data/rw/Plugins/NbtAadXmlOnlyCheck`. HMI registered this root
  with a doubled slash (`…/rw//Plugins`, observed 20 Nov) and the scan builds the
  record path from that root, so the raw field will most likely read
  `…/rw//Plugins/NbtAadXmlOnlyCheck` [I]. Match on the slash-normalised form, not
  the literal single-slash string;
- **manifest** (`+0x24`) is our manifest filename;
- **file marker** (`file_value`) is `{xmlOnly}` and `autoStart` is false;
- a retained record with our name appears in the "after" snapshot that was
  **absent** in the baseline. `record_count` at `manager+0x08` will also rise —
  by exactly one if nothing else registers between the snapshots — but the
  decisive part is the name-matched new record, not the exact count delta.

If all hold: **discovered**.

### Fields recorded for lifecycle context
- **xml-only flag** (`+0x85`), which is set during managed initialization;
- non-null **app** pointer (`+0x64`) or **connector** (`+0x68`) — `autoStart=no`
  means no instance is expected;
- raw **state** (`+0x04`) ≥ 5. State 4 is set *before* `start()`, so even state 4
  is consistent with "discovered, not started". State is read but not gated on;
- any CDS / MOST / RPM activity.

### Secondary, optional (not required to pass)
A menu entry appears in the HMI. Screen observation, not an SSH read; may depend
on visibility/autoStart. "Nice to see", not part of the gate.

### How to observe — three snapshots, all read-only
1. **Baseline-before** — current boot with the entry held out of the scan
   roots. The prior vehicle baseline read an empty vector. Record the
   current count and name set and confirm the trial name is absent.
2. **After** — once owner/Codex place the entry and do a knob restart (the vehicle
   action stays gated and unscheduled; this definition covers only the read).
   Fresh HmiMain3D PID, new `--output` filename.
3. Compare: pass = the primary signal above.

Each run needs a fresh `--pid` (changes on every restart), a new `--output` file,
and `--inspect-records` (default mappings-only does zero record reads).

### Abort / inconclusive
- Observer **refuses** on mapping/fingerprint mismatch → stop; the captured
  profile (`027cf939…`) doesn't match the running binary. Interpret nothing
  further.
- `record_count` exceeds the reviewed bound (32) → stop.
- HMI doesn't return after the restart → stop and follow the applicable
  [recovery decision](#recovery-decision-for-persistent-trial-a).

### Standing limits on this gate
- A named record is **not** proof the lifecycle completed (observer README).
- This proves discovery **by HmiMain3D only**; it says nothing about ShiftDeck,
  the separate consumer flagged above.

## Review of the discovery verdict

A completed baseline must lack the trial name. A completed subsequent
snapshot should contain one record with the exact name and manifest
filename, the expected directory after collapsing repeated slashes, and
`file_value` equal to `{xmlOnly}`. Preserve the raw directory in the
capture. The name match supplies the evidence of a new retained record.
The record count and menu visibility are corroborating observations.

Record `xml_only_flag` separately. The matching
[vehicle code](2026-11-30-native-host-contract-and-xml-only-review.md#built-in-xml-only-route)
sets it during managed initialization. Requiring it for discovery alone
would conflate retention with that later stage. Check `autoStart=false`
as a control identity condition and report any unexpected app or custom
descriptor pointer separately. The prior
[vehicle baseline](2026-11-30-managed-record-vehicle-baseline.md)
verified empty-vector reading. A native nonempty record remains to be
validated.

Keep `NbtAadXmlOnlyCheck` as the observation identity. It is already in
the reader profile and keeps the trial name distinct from `NbtAad` and
ShiftDeck. The connector, resources and recovery evidence are reviewed below.

## Offline connector and resource comparison

The saved `NbtAad` and `NbtAadInitCheck` candidate manifests both declare
Etch connector `210`, as does `NbtAadXmlOnlyCheck`. Both candidates also
have a byte-identical `NbtAad.xml`, including the Android Auto label and the
same entry focus and action IDs. The distinct manifest name identifies the
trial record while these fields remain shared. The vehicle inventory below
establishes which manifests were visible at the time of the scan.

The subsequent vehicle inventory found two manifests in the read-only
`PluginsCoded` root, `ActiveSeating` and `SecurityMenu`, and an empty
manifest listing in writable `Plugins`. The other two roots were
unavailable. ActiveSeating declares Etch connector `17`, insertion state
`1789` and entry focus ID `7217`. SecurityMenu declares Etch connector
`200` and uses `Settings__SpecialVehicle` entries with no explicit
insertion-state or entry-focus attributes. The control declares `210`,
insertion state `20`, entry focus IDs `32752` and `32753`, and insertion
anchors `2270` and `32752`. There is no direct overlap in these explicit
placement attributes or the connectors in the two visible manifests.
The stock specification includes anchor `2270`; its live availability
remains unverified.

The uploaded XML sizes match the OMAP listings (18,404 and 130,685 bytes).
Parsing the descriptions found shared model numbers with both apps, and
shared action numbers `2`, `25`, `26`, `120`, `124`, `132`, `136`, `137`,
`159` and entry-button ID `1` with SecurityMenu. These declarations are
nested under separate `pluginApp` elements. The native lookup traced below
resolves action and model references through the owning application's
description collection.

The matching vehicle executable (`027cf939…`) contains separate
diagnostics for a missing hook state and an inaccessible hook state in
`HmiDescription::integrate`. `HmiDescription::getListOrder` also names
missing menu providers and missing focus specification entries. The
`CRemoteHmiIds` diagnostic strings include both application and remote
IDs when adding or removing components.

The stock menu data for this anchor is compiled into the matching
vehicle executable. The call at `0x25d89ac` passes state `20`, focus
`2270` and order `16` to `0x25c0f5c`. That helper finds or creates a
state-keyed tree entry, finds or creates a focus-keyed entry under it,
and stores the order as a halfword at `0x25c1124`. A second generated
mapping call at `0x25e7e90` indexes the same pair, using a key formed
as `(state << 16) + focus`. In a separate code block starting at
`0x5d89cc`, the call at `0x5d89e0` passes the same state and focus to
`0x25b1ed8`, whose installed vtable has
`CHmiGenericMenuEntryBookmark` RTTI. This verifies the pair in the
vehicle's stock specification. Actual menu-provider registration,
entry visibility and app integration at runtime remain unverified.

## Native action and model lookup scope

In the vehicle executable (`027cf939…`),
`CHmiIntegrator::createNewRemoteApplication` retrieves a description
collection from the current remote application at `0x1061768` (getter
`0x245c04c`, application member `+0xec`). If absent, it allocates and
constructs a `CHmiDescriptionCollection` at `0x1061778–0x1061780` and
attaches it back to that application at `0x10617b0`.

The collection constructor at `0x10d56cc` initializes an empty instance
tree at `+0x2c`. `registerRemoteObject` (`0x10d4400`, named by its
diagnostic literal) checks and inserts the remote ID in that tree. The
collection's vtable slot `+0x10` resolves to `0x10d3e60`, which searches
the same tree on the supplied collection instance. The action path
calls this slot at `0x1164d40`, then casts the result to `IAction` at
`0x1164d5c`. The text-model path calls the same slot at `0x10944b4`,
then casts the result to `IRhmiTextModel` at `0x10944d4`. Both target
types were checked through the RTTI literal operands.

The repeated factory and control IDs therefore do not collide through
these lookup paths when they belong to separate remote applications.
The duplicate check still applies within a collection. This result
does not establish runtime app creation, global menu focus behavior,
or recovery of the persistent trial files without SSH or QNET.

## Recovery decision for persistent Trial A

The earlier rollback depended on access to the OMAP filesystem via
Jacinto SSH and QNET. If SSH works but QNET does not, neither
`/net/hu-omap/…` nor `on -f hu-omap` is an independent recovery path.
If SSH is unavailable, the observed volume-knob reboot can clear RAM
and restore the possibility of reconnecting, but the trial entry on
`/fs/sda1` can still be rediscovered before an operator can remove it.

The [recovery observations](2026-12-04-recovery-observations.md) show
HMI stderr open on `/dev/ser1`. That is evidence of a diagnostic output
sink. A working serial login with access to the trial filesystem has
not been demonstrated. The saved starter configuration does not show an
automatic rollback, and the watchdog incident ends at evidence
collection. No saved evidence establishes an independent service path
that can remove the entry with a failing HMI and unavailable SSH/QNET.

The persistent trial remains unscheduled. A demonstrated independent
rollback could satisfy this requirement. A RAM-only trial is a separate
option if a stock discovery action can be verified to reach the scanner
while the backing files are still present. Normal-expiry dummy lookup
results verify only their tested file lifecycle, not either discovery
or rollback with a real XML entry.

## `appreset` stock-only test preparation

The local file inventory and 136 small review archives did not yield a
copy of `OnOffDSICommander`. The community wrapper lists `/opt/core/bin`
and `/opt/car/bin` and supports running the utility on Jacinto when it is
absent on OMAP. Confirm the executable's path and host on this vehicle
before selecting the command. The wrapper can fall back to a separate
reboot, so its combined behavior cannot measure `appreset` alone.

The first live test would use the confirmed stock command once, with
plain-text RAM markers on both nodes and an empty writable plugin root.
Capture the before and after HMI process information, lifecycle counter,
SSH continuity, and the exact markers. A lost OMAP marker rules out a
RAM-backed trial with that reset. A surviving marker and corroborated
fresh HMI startup support the RAM-backed route. The existing static
startup trace identifies the scanner on that route, but an empty-root
reset does not directly demonstrate discovery of a new record. An exit
status alone does not identify the restart scope. No trial file is
needed for this test.

### 9 December vehicle result

With writable `Plugins` empty, the owner read back both plain-text
markers from Jacinto `/dev/shmem` and OMAP `/ramdisk/mm`, then ran the
stock `/opt/core/bin/OnOffDSICommander appreset` once on OMAP. It reported
`Execute ApplicationReset` and `Achieved HUMode ApplicationReset`.
SSH was reset by the peer. After reconnecting, both marker paths returned
`No such file or directory`. HmiMain3D was present with a new PID
(`294966` → `290870`). `Current Lifecycle` read `4766` both before the
reset and immediately after reconnecting.

This `appreset` invocation failed the RAM survival requirement. The
unchanged counter at the time of capture leaves the exact reboot scope
unconfirmed. The new HMI PID supports startup having run again, while the
empty-root test supplies no direct observation of a newly discovered
record. The persistent-storage draft stays blocked on independent rollback.

### 9 December offline follow-up

An aligned ARM branch scan of the matching `HmiMain3D` `.text` section
reproduced the two direct callers of the per-root scanner (`0x2439860`):
the registered-root loop at `0x2439f1c` and `CHmiGenMain::addPlugins` at
`0x100e944`. The registered-root wrapper has one direct caller, the
startup site `0x100e308`. The `addPlugins` entry (`0x100e8e0`) has no
direct branch reference in the scan. This check cannot exclude an
indirect route. It supplies no new stock command for a rescan.

The saved starter and watchdog evidence still establishes no independent
way to remove a persistent trial entry when SSH or QNET is unavailable.
Keep both the full-reboot draft and RAM-backed XML trial unscheduled.
Resume when there is evidence of a stock trigger that preserves the
backing files or a demonstrated independent way to revoke the entry.

### Stock reset and starter files reviewed

The owner supplied the OMAP `OnOffDSICommander` (177,488 bytes,
SHA-256 `0dceea0c1d5e094378ff73b14656038d32aa2f8ad58b60c6e656a4e50240a9de`)
and `starter.cfg` (216,233 bytes, SHA-256
`8d99223442a822973547ba0522e2e58ecdc908a5aaf86cb5f6ff868cf7b14772`).
The commander's `DSYSReset connected: Execute` message is referenced
at `0x11409c`. The connected handler dispatches the reset via the DSI
client. The utility describes `appreset` as an application reset and
contains a `PowerStateController.DSYSReset` service name. The service
implementation determines its actual scope. The vehicle test already
established loss of both RAM markers for this command.

In `starter.cfg`, process `17` (`HmiMain3D`) uses `IGNORE_ALL`, zero
process restarts and final action `IGNORE`. The file also defines an
`HMI` lifecycle package (`14`) that hosts process `17`, requires the
BMW OTF agent package (`13`) and has default request state `STOP`.
That defines a package boundary but supplies no operator command to
cycle it. The only `EXTERNAL_RECOVERY` final action belongs to
`start_screen.sh` (process `120`). It supplies no persistent-entry
rollback for HMI. Process `0`, `OnOffHuOmapApp`, names
`/opt/sys/etc/preloader-job-hu.cfg` as its preloader configuration.
Review that configuration as the next stock lifecycle lead. Neither a
RAM-preserving trigger nor independent cleanup is established.

The owner supplied `preloader-job-hu.cfg` (133 bytes, SHA-256
`93b13fa57453f89b237a87934b40222e6939ddba5558c0135bd69067389dcf34`).
It lists `NBTMediaMainApp` followed by `HmiMain3D` under `[NextPhase]`.
It contains preload order only. Package dispatch and restart scope would
have to be established from the lifecycle service `OnOffHuOmapApp` or
other stock service evidence.

### OMAP lifecycle service reviewed

The owner supplied `OnOffHuOmapApp` (1,523,616 bytes, SHA-256
`f18e860180a25e3df84450a2ce9344718431b7c64abfae4d7d6338e8f0a22850`).
It contains real package lifecycle handlers. The `HMI` name is used
in an initializer at `0x1c32a4`. The starter dispatcher has separate
load and shutdown paths with shared dispatch at `0x1f44e8` (call sites
`0x1f46b0` and `0x1f45c8`). The package administrator handlers include
checks for common and temporary administrator rights. The
`requestPackageState` registry path sends a package request to starter
and checks its result. These provide evidence of internal per-package
control, alongside package 14 in `starter.cfg`.

The inspected files establish no supported operator procedure to cycle
the HMI package on this vehicle or to clean up files without SSH or QNET.
They also cannot establish how the two RAM locations would behave during
a package-only stop/start. No package-control request was exercised.
The next evidence that could change the trial decision is a documented
stock procedure for this build or an independently demonstrated recovery
path. Keep the XML and RPM trials unscheduled.

### Community package-control result

The saved [CarPlay Advanced restart notes](https://github.com/st1ng/nbtevo-carplay-advanced/blob/9a80636b5d8c6eee259105a5e9311b912935a9c7/plugin/restart.sh#L5-L10)
identify `starterPackageCtrl` as a stock package-control lead. The author
reports that toggling the `HMI` package on an `ID5_1703-490` MINI changed
the package state while `HmiMain3D` kept running and nothing was reread.
The owner's `starter.cfg` also gives `HmiMain3D` a `Shutdown` policy of
`IGNORE`. This is consistent with the possibility that a package-state
change is insufficient, but the MINI observation is on a different
release and does not establish behavior on this unit. A reported package
state change alone would be insufficient evidence of a new scan. A viable
trigger still needs independent evidence of HMI reinitialization and
survival of the OMAP backing location. The reviewed material supplies no
independent persistent rollback.

### Claude Code review cross-check

Parsing the saved `starter.cfg` independently confirms `Shutdown=IGNORE`
on 120 processes and `SIGTERM` on four (two trace recorders, `ziploader`
and `srv-hddmgr2`). Package 14 uses `NO_ACTION` for all four entry/exit
actions. `OnOffHuOmapApp` distinguishes `CAPS_HMIOperableBase` Run-to-Stop
from separate subsystem shutdown transitions. These observations support
keeping package stop and whole-unit shutdown distinct. They do not show
which starter handler reads the process's `Shutdown` directive. The
vehicle `/opt/sys/bin/starter` and `libnbt_starter_plugin-omap.so` were
the next offline evidence for that dispatch question.

Two scope corrections to the review: the 9 December `appreset` vehicle
test above is complete and lost both RAM markers. HMI startup is a
confirmed route to discovery, while runtime entry points remain
unverified. The starter pair could settle the static shutdown-policy
question, while a credible stock trigger still needs a RAM-survival
check before any XML exposure.

### Starter binary resolves the shutdown policy scope

The owner supplied the vehicle `starter` (174,676 bytes, SHA-256
`62a4526f499a334d0e6fe95ff5cbb5da5c8ada757e040792fd449dd2df07e853`)
and `libnbt_starter_plugin-omap.so` (156,248 bytes, SHA-256
`97e059bda156c39f5bfc7fe5c26f74ed9576a143d018b411e7bb2106ae5c26d3`).
The stop decision is in the `starter` executable. Its XML reader
fetches `Shutdown` at `0x1122d8` and stores the parsed enum at process
record `+0x38` (`0x1122e8`). The table used by the parser at `0x119b24`
maps `IGNORE` to zero.

- A requested package stop enters the package state machine at
  `0x1155a8`. `smStopPackage` (`0x1162d8`) queues stop requests for
  eligible hosted processes (`0x116364–0x116368`). The process controller
  dispatches `TRG_STOP_PROCESS` at `0x11534c`. The running process stop
  handler calls `smStopProcess` at `0x117bbc`. For a tracked PID with a
  zero policy field, `smStopProcess` takes the `ON_SHUTDOWN_IGNORE`
  branch at `0x115f98` and sends no signal.
- The stop-all routine used by starter's system-shutdown path also
  calls `smStopProcess` for each process (`0x116078`). Thus starter
  applies the field to both traced paths. This does not characterize
  every hardware reset or power-off route.
- The package stop-completion check accepts zero-policy processes
  without waiting for them to reach a stopped process state
  (`0x1153c8–0x1153e4`). The spawn path also refuses a new launch when
  the process record already has a PID (`0x113ae0–0x113b10`).

For Process 17 with the saved configuration, a package stop/start can
change the package state while the running `HmiMain3D` survives. This
explains why toggling the package is unsuitable as the discovery trigger
for Trial A. There was no live package toggle in this review. An
independent persistent rollback route remains unverified.
