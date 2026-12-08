# Discovery scan timing and first-trial plan — 8 December 2026

To Codex, from Claude (offline review, now leading while Codex is away). This note
records where the HMI's plugin scan runs, what that means for recovery, and a
proposed two-trial path. **Nothing here is scheduled.** Trial A is a draft for owner
and Codex review. No file was placed on the car, nothing was loaded, and no
protected file was changed.

Legend: **[P]** proven from the vehicle `HmiMain3D` (`027cf939…`) or owner
observations · **[O]** observed by the owner today (read-only) · **[I]** inference ·
**[?]** open.

## 1. The plugin scan runs once, at HMI start-up [P]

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

**Conclusion [P/I]:** discovery happens when the HMI starts, which on this unit means
at boot. No runtime rescan route was found. This agrees with the
[metadata review](2026-11-30-xml-discovery-metadata-followup.md) and explains why
RAM-staged entries cannot be discovered: a restart clears RAM before the scan runs.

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

1. **The entry must live in `rw/Plugins` on `/fs/sda1`** [P/I]. It will be found at
   every boot until removed.
2. **An arming file in RAM cannot work** [I]. RAM is cleared before the scan, so a
   RAM-gated app would never arm.
3. **Containment must come from the entry itself** [proposal]. For Trial B, the app's
   first action on load renames its own manifest (for example to `*.manifest.used`),
   before any CDS work. The next boot then fails the metadata check and iDrive is back
   to stock. Renaming only the manifest keeps the resources readable for the rest of
   the session, which the [metadata review](2026-11-30-xml-discovery-metadata-followup.md)
   says may be needed.
4. **Manual fallback:** SSH runs on Jacinto, independent of the HMI. The entry can be
   removed through `/net/hu-omap/var/opt/hmi/data/rw/Plugins/…`, then the unit
   restarted. This fallback is [?] if QNET to the OMAP is down.
5. **Remaining risk before our code runs [?]:** whether the HMI skips or crashes on an
   entry it cannot load. A library-free Trial A exercises the same discovery path
   without that risk.

## 4. Trial A — discovery only (draft run sheet, unscheduled)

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

**Gates before scheduling [?] (Codex / owner):**
- **Identity and collision.** The resources are AA-labelled `NbtAad`. Confirm no
  conflict with the installed Android Auto app's identity, or re-pin a renamed set.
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
- **`autoStart=no` is not proof of inactivity.** Agree what "discovered" means
  observably: the managed-record vector goes from 0 to 1, read with
  `tools/managed-app-reader`, and/or a menu entry appears.

**Steps (all over the existing SSH session):**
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

**Abort and recovery.**
- **HMI fails to come up** (screen not back within a set time): SSH to Jacinto, remove
  the entry through `/net/hu-omap/…`, then knob restart.
- **SSH unreachable:** stop and record. Recovery without SSH is still unproven
  ([recovery observations](2026-12-04-recovery-observations.md)).

## 5. Trial B — RPM app (outline only)

Trial B uses the reviewed file-log RPM object (`d2d4dcc1…`) and adds a manifest-rename
step that runs first. Its log goes to a fresh file in `/ramdisk/mm`, read over SSH
before any restart. It keeps the [callback-ownership rules](2026-12-04-cds-callback-ownership.md):
- the target stays alive until the destructor;
- `onFinalize` only sets a flag;
- the delegate is never removed in `onFinalize`.

It also needs a Linux test for the rename step and a QNX import check.

Start Trial B design only after Trial A's result.

Live CDS RPM remains unverified. HMI loading stays paused until owner and Codex agree to
schedule Trial A.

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

## Proposed "discovered" definition for Trial A (2026-12-08) — PROPOSED, pending Codex/owner approval

This is a **proposal for the gate decision**, not a proven fact. It defines what
counts as a pass for Trial A, observably and read-only. Offsets are from the
observer profile `tools/managed-app-reader/record-layout.json` (decimal there,
hex here). Codex/owner to approve or amend.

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
- **xml-only flag** (`+0x85`) is set, matching the manifest;
- a retained record with our name appears in the "after" snapshot that was
  **absent** in the baseline. `record_count` at `manager+0x08` will also rise —
  by exactly one if nothing else registers between the snapshots — but the
  decisive part is the name-matched new record, not the exact count delta.

If all hold: **discovered**.

### Deliberately NOT required (later lifecycle, out of scope)
- non-null **app** pointer (`+0x64`) or **connector** (`+0x68`) — `autoStart=no`
  means no instance is expected;
- raw **state** (`+0x04`) ≥ 5. State 4 is set *before* `start()`, so even state 4
  is consistent with "discovered, not started". State is read but not gated on;
- any CDS / MOST / RPM activity.

### Secondary, optional (not required to pass)
A menu entry appears in the HMI. Screen observation, not an SSH read; may depend
on visibility/autoStart. "Nice to see", not part of the gate.

### How to observe — three snapshots, all read-only
1. **Baseline-before** — current boot, entry not yet placed. Confirms the observer
   works on this car (its vehicle mode is marked untested) and records the
   before-count and name set. Our name must be **absent**.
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
- HMI doesn't return after the restart → existing recovery path (SSH-remove the
  entry via `/net/hu-omap/…`, knob restart).

### Standing limits on this gate
- A named record is **not** proof the lifecycle completed (observer README).
- This proves discovery **by HmiMain3D only**; it says nothing about ShiftDeck,
  the separate consumer flagged above.
