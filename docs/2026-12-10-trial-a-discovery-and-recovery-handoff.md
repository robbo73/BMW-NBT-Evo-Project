# Trial A discovery and recovery: hand-off — 10 December 2026

To Codex and the owner, from Claude. This is an offline session on the VM.
**Nothing was run on, copied to or read from the car. Trial A stays
unscheduled and HMI loading stays paused.** No protected file (decoder,
queue, protocol model, assessor, contract, reader, endpoint) was changed.
`tools/managed-app-reader` and `tools/native-cache-reader` are unchanged;
their 16 and 89 tests still pass. No car binary was added to Git.

**Revision 2 (same day), after review.** Changes:

- record `+0x24` confirmed as the bare filename from the loader and
  constructor (§1.2);
- a trailing `/` is now dropped defensively;
- the Trial A status is restated as gated rather than "blocked" (§2.2);
- `CSI_NBT --deletePers` is flagged as two-sided;
- `qconn` is recorded as a read-only, owner-gated lead;
- a new read-only RPM value-series observer is added (§3). Nothing from the PSdZData firmware or the
`af994b2` SWFL/LZO tools was read or used.

Base: `origin/main` `37c7b2d`. This hand-off is **uncommitted** in the
working tree, ready for review and pushing.

Legend: **[P]** proven, either from a saved artifact or by an offline test
that is named · **[O]** owner on-car observation (earlier) · **[I]**
inference · **[?]** open. **Live CDS RPM delivery to our app is still [?].**

## What is new

| Path | Purpose |
| --- | --- |
| `tools/trial-a-discovery/assemble_trial_a.py` | Builds the exact Trial A entry offline and emits the layout/hash manifest |
| `tools/trial-a-discovery/manifest_scan_rule.py` | Linux model of the static `rw/Plugins` manifest-selection rules |
| `tools/trial-a-discovery/discovery_compare.py` | Before/after comparison under the proposed "discovered" definition |
| `tools/trial-a-discovery/trial_a_recovery.py`, `trial_a_remote.sh` | Owner-run primary recovery (Jacinto SSH → `/net/hu-omap/…` → owner's knob restart) |
| `tools/trial-a-discovery/test_trial_a.py` | 30 offline tests |
| `tools/trial-a-discovery/README.md`, `SHA256SUMS` | Usage and pins |
| `tools/rpm-value-observer/rpm_value_series.py` | Read-only time series of the stock `engine.RPMSpeed` value field (§3) |
| `tools/rpm-value-observer/test_rpm_value_series.py`, `README.md`, `SHA256SUMS` | 14 offline tests, usage, pins |

Test commands (VM, Python 3.8.10):

- `python3 -B -m unittest discover -s tools/trial-a-discovery -p 'test*.py' -v`
  → **30 passed, 0 skipped**;
- `python3 -B -m unittest discover -s tools/rpm-value-observer -p 'test*.py' -v`
  → **14 passed**.

---

## Workstream 1 — Discovery

### 1.1 Exact Trial A entry, assembled and verified [P]

`assemble_trial_a.py` reads the reviewed output
`~/nbt-xml-only-review.v4kxtp03/NbtAadXmlOnlyCheck/`. That folder comes from
archive `308d01d5…6eec6838`, which was re-hashed today and matches
[the review record](2026-11-30-xml-only-ubuntu-review-results.md). The tool:

- requires exactly the four file names, all regular files (links refused);
- checks each file's size and SHA-256 against the hashes recorded in that review;
- refuses ELF content;
- checks the manifest's identity: `<name>`, `{xmlOnly}`, `autoStart=no`,
  connector `210`, and the three `{pluginDir}/…` resource parameters;
- writes the files flat into a fresh tree, then re-reads and re-hashes them;
- runs the scan model over the result, which must select exactly one
  manifest.

It refuses existing output and any output inside this checkout, so the
ZIPs stay out of Git.

Assembled on the VM into the scratchpad: all four `sha256sum -c` checks
passed. Modes are directory `0755` and files `0644`.

```
var/opt/hmi/data/rw/Plugins/NbtAadXmlOnlyCheck/       (drwxr-xr-x)
    NbtAadXmlOnlyCheck.manifest     549  0f593cb72de523538875df1b08237bb86a7de2da7ff9bab525663f1e2b0b2a0f
    NbtAad.xml                    10951  4a84717f83cee07e1f52cea95ddef932428e7c5470ee9227789dd045558d25e4
    NbtAad_ALL_Texts.zip           7487  2b3ad02ec34cc476f53539070e5da7d9da4143ce75452e94499ad536532ad14b
    NbtAad_ALL_Images.zip         55671  38539939b8cf14343176e765d82144447918e6f26298f813fa6597381537047c
TRIAL-A-LAYOUT.json   (outside the entry; sha256 a5ce1a769c7c817b0b567743d2e06831816db0d51ff49f1134bfe31e3632e190)
SHA256SUMS            (outside the entry; sha256 ea29888bf778308d68462aab70f21442a2292ded70ff272b6bdfa7abd5ebb50c)
```

The two sidecar files sit outside `NbtAadXmlOnlyCheck/` on purpose: any
extra file inside the entry folder would be copied to the car with it.
The owner must set ownership on the car; `rw/Plugins` is `root`-owned [O].

**Limit:** this verifies local assembly only. BMW schema, resource or
admission acceptance is untested [?].

### 1.2 "Discovered" comparison — `discovery_compare.py`

> **The definition is still PROPOSED.** It needs Codex/owner sign-off
> before any verdict from this tool is relied on, and every output file
> carries a `definition_status` that says so.

The tool reads two reports already saved by the unchanged reader
(`nbt_managed_records.py --inspect-records`). It opens no connection.

**Validity gate.** If any of the following fails, the verdict is
`INCONCLUSIVE` and the tool interprets nothing further:

- both reports `completed`, in `records` mode;
- both used the same reader profile hash as the current `record-layout.json`;
- in each report, `record_count` equals the length of the record list and
  `trial_name_present` agrees with that list;
- no duplicate names;
- the baseline does **not** already contain `NbtAadXmlOnlyCheck`.

**Gated fields, from the proposed definition.** In the after snapshot,
exactly one new record named `NbtAadXmlOnlyCheck` with:

- `plugin_directory`, after collapsing runs of `/`, equal to
  `/var/opt/hmi/data/rw/Plugins/NbtAadXmlOnlyCheck` (the raw value is kept
  in the output);
- `manifest_name` equal to `NbtAadXmlOnlyCheck.manifest`;
- `file_value` equal to `{xmlOnly}`;
- `autoStart` false.

Outcome: all four match gives `DISCOVERED`; a name match with any
gated-field difference gives `FIELD_MISMATCH`; no name match gives
`NOT_DISCOVERED`.

**Recorded, deliberately not gated:**

- `xml_only_flag`;
- app, connector and `pluginAppInfo` pointers, and whether each is set;
- `state_raw`, and whether it is ≥ 5;
- `native_base_vtable_matches`;
- CDS/MOST/RPM activity, fixed as "not observed by this tool".

**Corroboration only:** record-count delta, new and removed names, both
PIDs, and the optional owner-read lifecycle counters with an "advanced by
one" flag.

**What fills `+0x20` and `+0x24`, traced statically in `HmiMain3D`
(`027cf939…`) [P].** Disassembled with `tools/static-analysis/armdis.py`;
the binary stays private.

- **Per-root scan `0x2439860`.**
  - `0x2439bec`: root string + literal at `0x301f645`, which resolves to
    `"/"`.
  - `0x2439c04`: append the directory entry's name.
  - `0x2439c2c`–`0x2439c44`: `stat` the result and require a directory.
  - `0x2439d28`: pass it to the per-folder function `0x24395d4` together
    with the suffix `".manifest"`, whose literal is at `0x2b3646a`.
- **Per-folder function `0x24395d4`.**
  - `0x243961c`: construct a `BasicString` from offset +20 of the entry
    returned by the listing call at `0x24395f0`; call it `r5`. Reading that
    offset as QNX `d_name` is [I].
  - `0x2439650`–`0x2439678`: build folder + delimiter + name only for the
    `stat` and the directory test.
  - `0x24397bc`: call the loader as `0x2439264(this, folder=r6, name=r5)`.
- **Loader `0x2439264`.**
  - `0x2439274`/`0x2439280`: `new(144)`.
  - `0x24392a0`: call the record constructor `0x243ba74` with
    `r3 = folder` and stack argument 0 = `name`.
- **Constructor `0x243ba74`.**
  - `0x243bb50`/`0x243bb70`/`0x243bb98`: `record+0x20 = r3`, the folder.
  - `0x243bb9c`/`0x243bba0`/`0x243bba4`: `record+0x24 = [r11+4]`, the first
    stack argument, which is the bare manifest name.

So `+0x24` holds the **bare filename** (`NbtAadXmlOnlyCheck.manifest`),
and the full path is built on demand at `0x243c424`. `+0x20` holds the
registered root + `"/"` + the folder's directory-entry name. With the
root registered as `…/rw//Plugins` [P, 20 Nov], the raw field should read
`/var/opt/hmi/data/rw//Plugins/NbtAadXmlOnlyCheck` [I until a live read].
The definition's bare-filename choice is therefore backed by code and
can be locked.

**Choices the definition did not settle (please confirm in the sign-off):**

1. Runs of `/` are collapsed, then **one trailing `/` is dropped**
   (revision 2). By the trace above, the scan cannot produce a trailing
   slash, because a directory-entry name is non-empty and has no `/`. The
   strip is defensive. Any other path difference is still a mismatch.
2. `manifest_name` must be the bare filename. The trace above **confirms**
   that this is what the loader stores [P]. A full-path value would still
   report `FIELD_MISMATCH`, which would mean a different binary or profile,
   not a reason to loosen the tool.
3. A PID change is not gated, because QNX PIDs can recur across boots
   ([4 Dec notes](2026-12-04-recovery-observations.md)). The lifecycle
   counter is the restart evidence. It is recorded, not gated, matching
   the definition's pass list.
4. A count delta above one still passes when the name matches: the name
   match decides, as the definition says.

Tests (9) cover:

- a doubled-slash record and a single-slash record;
- an unrelated extra record;
- trailing-slash forms, which pass after normalisation;
- excluded fields set (state 6, pointers set), which still pass;
- six gated mismatches: other folder, RAM path, `.used` name, full-path
  manifest, library marker, `autoStart` true;
- name absent after;
- seven unusable-input cases;
- the CLI, including refusing to overwrite an existing output;
- the reader profile still listing the trial name.

### 1.3 `.manifest` → `.manifest.used` skip, tested on Linux [P for the model, I for the car]

`manifest_scan_rule.py` encodes the addendum's static reading of
HmiMain3D:

- `strstr(".manifest")`, then the hit must equal the tail;
- `stat`, which follows links;
- skip anything that is a directory;
- the root takes only subfolders, and the filter byte is 0 for `rw/Plugins`.

The Linux test places the entry in a temporary root. The scan model
selects `{NbtAadXmlOnlyCheck: [NbtAadXmlOnlyCheck.manifest]}`. After
`rename(…manifest → …manifest.used)`, both the folder listing and the root
scan return nothing [P on Linux].

Other cases tested:

- `.bak`, uppercase and mixed-case suffixes are skipped;
- a `*.manifest` directly in the root or two levels down is never seen;
- a directory named `*.manifest` and a dangling link are skipped;
- a link to a file is selected;
- a linked folder is scanned;
- two manifests in one folder are both selected.

**New edge [I]:** `a.manifest.manifest` is skipped under this rule,
because the *first* `strstr` hit is not the tail. No layout here uses
such a name.

The model does not cover directory order, `.`/`..` handling or anything
after selection. That native behaviour matches beyond the traced
instructions stays [I].

---

## Workstream 2 — Recovery

### 2.1 Primary procedure, as a tested owner-run script

`trial_a_recovery.py` sends `trial_a_remote.sh` over **one** SSH session
per mode (`ssh -T … root@192.168.16.101 /bin/sh -s MODE`). It installs
nothing on the car.

| Mode | Writes? | Behaviour |
| --- | --- | --- |
| `selftest` | no | Utilities present (`ls rm rmdir mv wc grep tr sed head`), `/net/hu-omap` reachable, `Lifecycle.log` line |
| `check` | no | Classifies `…/rw/Plugins/NbtAadXmlOnlyCheck` as `ABSENT`, `ARMED`, `DISARMED` or `REFUSE`, and lists the root and the entry |
| `remove` | yes | Runs `check`, prints the exact path and requires the owner to type it back. The remote script compares that string to its own constant again, re-checks, then acts |
| `verify-absent` | no | Run after the knob restart |

**Identity required before anything is touched:**

- the root resolves as a directory;
- the entry is a real directory, not a link;
- every name inside is one of the five legitimate names: the four files
  plus `NbtAadXmlOnlyCheck.manifest.used`;
- each is a regular non-link file with the exact recorded size;
- the manifest (or its `.used` copy) contains `<name>NbtAadXmlOnlyCheck</name>`
  and `<file>{xmlOnly}</file>`;
- `.manifest` and `.manifest.used` are not both present.

Anything else means `REFUSE` with nothing touched.

**Order of actions in `remove`:**

1. Disarm: `mv` the manifest to `.manifest.used`. This one rename takes
   the entry out of the next scan.
2. `rm` each known resource file that is present, one at a time.
3. `rm` the `.used` file.
4. `rmdir` the folder, which fails on a non-empty folder by design.

The script stops at the first failure and prints the resulting state.
It never retries and never uses `-f` or `-r`. A static test also checks
that the script contains no `reboot`, `shutdown`, `kill`, `slay`,
`on -f` or `OnOffDSICommander`. Re-running `remove` resumes from a
`DISARMED` state. The knob restart remains the owner's physical action.

**Offline tests [P on Linux fixtures].** 13 tests ran the script under
`dash`, `bash --posix` and `busybox sh` against a fixture tree with a
sibling plugin and root files. They show:

- `check` is read-only;
- seven kinds of unexpected content refuse, and both `check` and `remove`
  leave the tree byte-identical;
- a linked entry is refused;
- four wrong confirmations touch nothing;
- the happy path removes only the entry; siblings stay byte-identical;
- an injected `rm` failure stops the run in `DISARMED`. The scan model
  then skips the folder, the later steps never ran, and a re-run finishes
  the removal. This test ran on dash and bash only: busybox's built-in
  `rm` ignores the PATH shim;
- a missing root is refused;
- the wrapper sends `remove` only after the exact typed path, and never
  after a failed check;
- the SSH argv shape;
- an existing transcript file is refused without connecting.

**Limits:**

- The QNX Jacinto shell and its `ls`, `wc` and `grep` were not available
  here [?]. Run `selftest` first.
- The `Lifecycle.log` path `/net/hu-omap/fs/sda1/dump/save/Lifecycle.log`
  is inferred from the [4 Dec notes](2026-12-04-recovery-observations.md)
  [I]. It is informational only.
- **[?] Path resolution through `rw`.** `rw` is a link to
  `/var/opt/hmi/data/ID5` [O]. Whether that link resolves to the OMAP's
  ID5 when reached as `/net/hu-omap/var/opt/hmi/data/rw/…` from Jacinto
  has not been observed. The identity checks prevent acting on a wrong
  folder, but they cannot make an unresolvable path work. The runbook
  therefore makes `check` = `ARMED` on the real entry a precondition
  **before** the restart.
- If SSH drops mid-`remove`, the wrapper's 120 s timeout ends the local
  side. The remote side may already have done some steps. Re-run `check`.
  The disarm-first order keeps a partial removal safe for the scan.

### 2.2 SSH-independent fallback: honest feasibility

**A passive XML-only, `autoStart=no` entry cannot disarm itself [I, strong].**

- No code of ours runs. HMI's stock code only reads the manifest, XML
  and ZIPs, so nothing can rename or delete the entry from inside it.
- The Trial B self-rename needs an app that runs. By design, Trial A has
  none.

Each candidate mechanism checked:

| Candidate | Can it disarm without SSH? | Why / status |
| --- | --- | --- |
| Self-rename on load | No (Trial A) | Requires our code to run; that is Trial B |
| RAM-backed indirection: a persistent `rw/Plugins/X` link to `/ramdisk/mm/X` | Yes after a reboot, but it also defeats the trial | After the knob reboot the link dangles, `stat` fails and the folder is skipped [P in the model]. But the knob restart, the only verified scan trigger, also clears RAM before the scan [O/I]. `appreset` lost both RAM markers on 9 Dec [O]. So the entry is never present when scanned. Useful only if a RAM-preserving scan trigger is found [?] |
| Pre-armed Jacinto "dead-man" watcher | No | The knob restart reboots Jacinto too [I], which kills any watcher. Making it persistent would mean changing car startup: an active component and out of scope |
| `CSI_NBT` escalation | Unknown [?], **not relied on either way** | See lead L1 below. Nothing shows what it deletes |
| Serial console | Unknown [?] | HMI stderr goes to `/dev/ser1` [O]. A login shell with filesystem access is not demonstrated |
| Workshop software flash | Unknown [?] | Whether a reflash rewrites the persistent `/fs/sda1` ID5 data is not established |

**Conclusion.** For Trial A, the only demonstrable disarm is a **manual
owner action over SSH + QNET**. There are two forms:

- remove the entry with this script (primary);
- or do the single `mv` disarm by hand.

No auto-disarm is claimed.

**Trial A status: gated, not without recovery.** Recovery exists, but it
depends on SSH + QNET:

- it is the tested owner-run script;
- there is no auto-disarm fallback;
- the pre-restart `check` = `ARMED` gate proves the path reaches the real
  entry before anything is at risk.

Trial A may proceed only when both of these hold:

- **(a)** Codex and the owner accept SSH + QNET-dependent recovery as
  sufficient for this library-free entry. The
  [8 Dec recovery decision](2026-12-08-discovery-scan-and-trial-plan.md#recovery-decision-for-persistent-trial-a)
  asked for an independent rollback, so this is **Codex's ruling to make**.
  This hand-off does not make it.
- **(b)** On the day, `check` reports `ARMED` on the real entry before the
  restart (runbook step 6).

Until (a) is ruled on, Trial A stays unscheduled.

**What reduces exposure instead [I].** Prove before the restart that the
recovery path reaches the real entry (`check` = `ARMED`). Keep the entry
exactly in the reviewed form, with no library. Keep the gap between the
restart and the observation/removal short.

**New offline leads from the saved OMAP `starter.cfg` [P for file
contents, ? for meaning].** Parsed read-only today:

- **L1** — Process 3 `/opt/core/bin/CSI_NBT`: `OnTerminate=RESTART_ALWAYS`,
  `MaxProcessRestarts=99`. Its arguments include:
  - `--deletePers=on`, `--kisuRemoveLast=on`, `--kisuRemoveAll=on`;
  - `--errorIncrease=5 --errorDecrease=4 --threshold=30`;
  - `--qnet_actions=17406 --pollQNET 3000`;
  - a `WatchdogHandler_omap.DSYSNBTPathologyVictim` mapping.

  These suggest an error-score escalation that may delete persistence and
  may act on QNET loss [I, weak]. What it deletes is [?].

  **This is two-sided, and we rely on it in neither direction.** Our entry
  lives on persistent `/fs/sda1`. If escalation clears persistent data, it
  could remove our entry: an accidental recovery. It could equally wipe
  other persistent state on the unit, which is a **data-loss risk** a
  failing trial could trigger. Until it is traced, treat `deletePers` as
  neither a fallback nor harmless.

  The `CSI_NBT` binary is **not on the VM**. Settling this needs a
  read-only copy for static analysis (Q5).
- **L2** — Process 92 `/bin/inetd /etc/inetd.conf` and Process 95
  `/bin/qconn` are configured on the OMAP. Whether they run, and whether
  they offer a non-Jacinto route to the OMAP filesystem, is [?].

  `qconn` is the QNX target agent: a control and debug channel that can
  transfer files and launch processes. It is **not** inherently read-only.
  It is recorded only as a possible SSH-independent lead for "recovery
  without SSH". It is a lead, not a plan. Any use stays read-only and
  owner-gated, and checking that it is present (Q4) does not mean
  connecting to it.
- **L3** — Processes 64–66 are serial drivers (`devc-sernuke` at
  921600 baud and two `devc-ser8250bs`). Which one backs `/dev/ser1`, and
  whether any login is attached, is [?].

### 2.3 Open recovery questions and the minimal check for each

**OFF** = offline on the VM. **CAR-RO** = an owner-chosen, owner-run,
read-only car step. **CAR-ACT** = needs a real event or action on the
car; it stays gated and is not proposed here.

| # | Open question [?] | Minimal settling check | Kind |
| --- | --- | --- | --- |
| Q1 | Does `/net/hu-omap/var/opt/hmi/data/rw/Plugins` from Jacinto reach the OMAP's real `ID5/Plugins`? | On Jacinto, `ls -la /net/hu-omap/var/opt/hmi/data/rw/Plugins` compared with `on -f hu-omap ls -la /var/opt/hmi/data/rw/Plugins`, plus `ls -ld /var/opt/hmi/data` locally on Jacinto (expected absent). Or simply `trial_a_recovery.py selftest` and `check` (expect `ABSENT` with the root listed) | CAR-RO |
| Q2 | Does Jacinto's shell have every utility the script uses, with compatible `wc -c` output? | `trial_a_recovery.py selftest` | CAR-RO |
| Q3 | Recovery without SSH: is there an OMAP serial login? | OFF: find which `devc-ser*` instance provides `ser1` and whether `starter.cfg` or `inetd.conf` attaches a login or shell. CAR-RO: `ls /dev/ser*`, `pidin ar` filtered for `login\|tinit\|ksh\|devc-ser`, `cat /etc/inetd.conf`. A physical UART connection is a separate owner decision | OFF + CAR-RO |
| Q4 | Recovery without SSH: are `qconn` or OMAP `inetd` services live and reachable? | CAR-RO: `pidin ar` filtered for `qconn\|inetd` on the OMAP, and the listening sockets (`netstat -an` if present). Presence check only: no connection to `qconn`. Any use would stay read-only and owner-gated, and is a separate decision | CAR-RO |
| Q5 | What does `CSI_NBT` do after a hang: HMI restart, unit reboot, or nothing; and does `deletePers` touch `ID5/Plugins`? | OFF (preferred): owner copies `/opt/core/bin/CSI_NBT` read-only to the VM. Static strings/xrefs for `deletePers`, `kisuRemove*`, `threshold`, `DSYSReset`, `PowerStateController` and the deleted paths; never run it. CAR-RO: copy `fileArchive.log`, `save/Lifecycle.log` and `dumperResetHist.txt` and look for any incident whose lifecycle is directly followed by a dump; offline correlation as on 7 Dec. A live answer needs a real watchdog event (CAR-ACT, not proposed) | OFF + CAR-RO |
| Q6 | Does HMI skip or crash on a manifest whose XML or resource fails, beyond the static loader skip? | OFF: static trace in `HmiMain3D` (`027cf939…`) of the `DescFile`, `TextDBFile` and `ImageDBFile` load error paths after `0x2439264`: where errors return and whether any path is `abort`/assert. This narrows the question but cannot prove whole-HMI survival. A definitive answer needs the car (CAR-ACT, i.e. Trial A itself) | OFF, then CAR-ACT |
| Q7 | Does HMI skip or crash on a failed *library* load? | Not applicable to Trial A (no library). For Trial B: OFF static trace of the `dlopen` failure branch in the loader; definitive answer CAR-ACT | OFF, then CAR-ACT |
| Q8 | Is QNET to the OMAP still up while HMI is failing? | No safe read-only proxy exists; it is only observable during a real failure (CAR-ACT). `selftest` in normal operation shows only baseline reachability | CAR-ACT |
| Q9 | A stock scan trigger that preserves RAM (would make the RAM-backed variant self-disarming) | None known. The knob restart and `appreset` both lose RAM [O]. OFF: continue the `OnOffHuOmapApp` package/reset review. Any live trigger test is CAR-ACT | OFF |

---

## Recovery runbook (Trial A; unscheduled, owner-run)

Every car step below is chosen and run by the owner. Each tool step saves
a new `--transcript` file. **Abort** means stop, make no further changes,
and keep the transcripts.

**Before any trial day (read-only):**

1. Run `selftest`. Expect `selftest=ok` and `QNET /net/hu-omap reachable`.
   - **Abort** if any utility is missing or QNET is unreachable.
2. Run `check`. Expect `state=ABSENT`, with the `rw/Plugins` listing
   matching the OMAP-side `ls` (Q1).
   - **Abort** on `REFUSE`, or if the listings differ.
3. Run the managed-record observer baseline with `--inspect-records` and
   a new output file. Also record `Lifecycle.log`.
   - **Abort** on observer refusal, a count above 32, or the trial name
     already present.

**Trial day:**

4. Assemble the entry with `assemble_trial_a.py` and confirm `sha256sum -c`.
5. Owner places the four files flat in
   `/var/opt/hmi/data/rw/Plugins/NbtAadXmlOnlyCheck/`, then verifies all
   four SHA-256 values on the car.
6. **Gate before restart:** run `check` again. It must say
   `state=ARMED` for the real entry. This proves the recovery path reaches
   the real files before anything is at risk.
   - **Abort** (remove by hand at the OMAP, or run `remove`) if it says
     anything else.
7. Knob restart. Reconnect and confirm the lifecycle counter rose by
   exactly 1.
8. Observe with the reader `--inspect-records` (fresh PID, new output),
   then run `discovery_compare.py`. Note any menu entry (corroboration
   only).
9. Run `remove` and type back the exact path. Expect `state=ABSENT`.
   - **Abort conditions:** `REFUSE`, or a stop mid-way. Re-run `check`
     and read the state. `DISARMED` is already scan-safe.
10. Knob restart, reconnect, confirm the lifecycle counter rose by 1.
11. Run `verify-absent` (expect `ABSENT`), then the observer (expect the
    trial name absent).

**If HMI does not come up after step 7:**

- If SSH and QNET work, go to step 9 now.
- If either does not, there is **no demonstrated recovery path**. That is
  the residual risk Codex rules on under gate (a) in §2.2.

**What counts as "recovery demonstrated":** all of the following, from
the car:

1. Transcripts showing step 9 removing the entry (`DONE` lines,
   `state=ABSENT`).
2. The lifecycle counter rising by exactly 1 at step 10.
3. `verify-absent` = `ABSENT` after that restart.
4. A completed observer snapshot without `NbtAadXmlOnlyCheck`.
5. HMI back to stock behaviour.

**Honest limit:** that demonstrates only the **SSH + QNET** path. It
needs car or bench evidence, which this offline work cannot supply.
Recovery with SSH or QNET lost stays [?] until Q3–Q5/Q8 are settled by
evidence.

## 3. Optional read-only follow-up: `engine.RPMSpeed` value series

**Codex's observer-design territory and an owner-gated car read. Designed
and fixture-tested only; not scheduled.** No CDS session, subscribe, get,
packet, injection or write.

### 3.1 What value field, and why

The value a CDS client receives for `engine.RPMSpeed` is produced by the
stock `CCdsPropertyEngineRPMSpeed` getter. The getter reads the
`CEngineSpeed2` proxy at `vehicle+0x4508`: valid byte `+0x60`, raw u16
`+0x78`, RPM = raw / 4, and the registration word `+0x10` used by the
coding check ([static findings](../tools/native-cache-reader/static-findings.md))
[P].

The Connected Apps session and the existing observer reach the same
`CCarDataMainProvider`, through the same TLS-node `+0x8` field, *within a
plugin scope*
([remoting trace](2026-12-09-remoting-session-cds-path.md)) [P]. Which
scope the phone uses is still [?].

The existing reader takes three samples, 0.5 s apart, per provider. The new
tool reads that same field as a **time series** while AAIdrive's
subscription is live. It records the property's bind state (bind flag and
handler list) before and after the series, so "subscription live" is
observed rather than assumed.

**About the "`0x3a96a68` scope that went 0→1→0".** I could not find that
observation in the repo. `0x03a96a68` is recorded only as a **scope
address**: on 19 Nov alongside the cache read, and on 20 Nov with variant
role value 1. The recorded AAIdrive-connected capture shows
`engine.RPMSpeed` **absent** and the proxy **invalid** (raw 0) in provider
`0xa2f3188`, while the phone showed changing RPM
([connected capture](2026-12-03-cds-first-plan.md#aaidrive-connected-versus-disconnected-native-cache-observation)).

So the tool does **not** assume `0x3a96a68` or any fixed address, since
addresses change across boots:

- it enumerates every scope provider, up to four, exactly as the reader does;
- it reports each one's scope address;
- it samples only the providers where `engine.RPMSpeed` is
  `bound_with_handlers`. If there are none, it samples all of them for
  context and says so.

The source of the 0→1→0 reading is now recorded with its provenance and
labels in §3.5.

### 3.2 Tool — `tools/rpm-value-observer/rpm_value_series.py`

- **Transport and checks.** It reuses `SSHMemory`, `CacheGraph` and
  `inspect_rpm_property` from `tools/native-cache-reader`, unchanged: the
  same `dd` on `/proc/PID/as`, the same fingerprints, vtable chain and
  bounded map and list walks.
- **Default mode.** Mappings-only, with zero reads. Sampling needs the
  explicit `--read-values` flag.
- **Per sample.** One read of the 0x7c-byte proxy block, with its vtable
  checked in the same read.
- **Chain rechecks.** The TLS → provider → environment → vehicle → proxy
  chain is rechecked before the series, every 10 samples and at the end.
  Values are deliberately *not* required to stay equal between samples:
  change is what is being measured.
- **Bounds.**
  - 1–120 samples per provider, 0.25–5 s apart;
  - at most four providers;
  - sampling stops (`truncated_by_read_budget`) before **480 calls /
    240 KiB**, below the transport's own 512 / 256 KiB, with a reserve
    for the after-checks.
- **Failures.** A property-inspection refusal *after* the series is
  recorded without discarding the series.
- **Rule for `cached_rpm`.** Same as the existing reader: registered,
  valid, raw ≠ 65535 and ≤ 9000 RPM, otherwise `null`.
- **Summary per provider.** Valid count, distinct values, min, max,
  largest step and span, plus one of:
  - `valid_values_changed`;
  - `valid_but_constant`;
  - `no_valid_value`.
- **Fixed false flags.** `live_cds_callback_verified`,
  `delivery_to_our_app_verified`, `cluster_agreement_verified`;
  `freshness` is `unverified`.

**Tests (14, fixture memory reusing the cache reader's builders).**

- Changing valid values (668/660/667/656/667) are reported as changed and
  not as delivery.
- Invalid, unregistered, 65535 and out-of-range raw values are never RPM.
- A constant value is not called live.
- Only the bound provider is sampled when one exists, and duplicates
  collapse.
- With no bound property, all providers are sampled for context.
- Budget truncation stays under the cap and keeps the reserve.
- More than four providers are refused.
- Count and interval bounds hold.
- A proxy-vtable or TLS change mid-series stops the run.
- An after-series property refusal is recorded, not fatal.
- Memory is byte-identical (reads only).
- CLI: mappings-only makes zero reads, a wrong build stops with a saved
  report, and existing output or out-of-bound arguments are refused before
  connecting.

### 3.3 If the owner chooses to run it (not scheduled)

1. Engine idling. Connect AAIdrive via Connected Apps and open the Car Data
   Report until RPM is visibly changing.
2. Get a fresh HmiMain3D PID. Run mappings-only first, then
   `--read-values --samples 40 --interval 0.5 --phone-note "<RPM range seen>"`
   with a new output file.
3. Optionally repeat with the phone disconnected, as a contrast.

### 3.4 What a result would and would not show

| Result | Means [I] | Does not mean |
| --- | --- | --- |
| Bound provider, `valid_values_changed` | The stock field behind the CDS getter was updating in memory, in the provider the subscription bound to | Delivery to any client, cadence, cluster agreement, anything about our app |
| No bound provider, all `no_valid_value` | The phone's session is not backed by any enumerated provider's proxy in this snapshot (matches the earlier connected capture) | That CDS RPM is unavailable |
| `valid_but_constant` | Nothing about liveness | Live or stale |

`live_rpm_verified` stays **false** in every case. This observer
addresses the memory side only. Delivery to our native callback still
needs the gated Trial B.

### 3.5 The `0x3a96a68` subscription 0→1→0: provenance and labels

**Source.** Three `remoting-scope` observer reports, captured by the owner
and shared into the review that verifies and pushes these hand-offs;
**not committed**. That review has hashed the three files and confirmed
they match the table below — file names, sizes and SHA-256 are in the
derived audit
([docs/evidence/2026-12-10-remoting-scope-audit.json](evidence/2026-12-10-remoting-scope-audit.json)),
and the raw JSONs are kept out of Git per practice. Claude Code, which
produced this hand-off, has not seen the raw JSONs. No tool with a
`remoting-scope` mode exists in this repo, so the counting method itself
has not been reviewed here. All three reports have:

- `pid 278582`;
- `property_name engine.RPMSpeed`;
- `snapshot_consistency best_effort_rechecked_not_atomic`;
- every verification flag false: `live_cds_callback_verified`,
  `cluster_agreement_verified`, `aaidrive_attribution_verified`,
  `live_rpm_verified`.

| Scope | State | `remoting_session_count` | `rpm_subscription_count` |
| --- | --- | ---: | ---: |
| `0x3a96a68` | before AAIdrive | 4 | 0 |
| `0x3a96a68` | connected | 7 | 1 |
| `0x3a96a68` | after | 2 | 0 |
| `0x5f71860`, `0x3a96cd8` | all three | 0 | 0 |

**Labels.**

- **[O]** The RPM subscription count in scope `0x3a96a68` went 0 → 1 → 0.
  This is read-only observer output; the review session has confirmed
  these values against the raw reports (see the derived audit), though the
  tool that produced them is not in this repo.
- **[I]** That the subscription is AAIdrive's comes from the owner's
  connect/disconnect timing. This matches the reports'
  `aaidrive_attribution_verified: false`.
- **Date [O] (owner-stated): 2026-12-10, ~15:19 Australia/Sydney.** The
  reports carry no internal timestamp; the owner confirmed they were
  captured today. Note this makes `pid 278582` **not** a date anchor: the
  4 Dec knob restart had moved the HMI PID to `274486`, yet today's HMI is
  `278582` again — a reused PID across boots. Any earlier reasoning that
  tied `278582` to a pre-4-Dec session is therefore wrong.

**Side by side with the value reads, not as a conflict.** The two kinds
of capture measure different things: one counts a subscription's
presence in a scope, the other reads the property entry and the proxy
value. A registered subscription is not a populated, valid native value,
and that is the gap delivery still has to close. Together, the record
shows:

- a subscription registers and deregisters with AAIdrive [O], attributed
  to AAIdrive [I];
- no capture has shown the native value live or valid. The 19/20 Nov
  reads (no property, invalid proxy) and every `live_rpm_verified: false`
  flag point the same way.

**The closest value capture, and one open tension [?].** The value read
most comparable to these reports is not the 19/20 Nov pair, which had no
AAIdrive. It is the **AAIdrive connected / after-disconnect native-cache
pair**
([record](2026-12-03-cds-first-plan.md#aaidrive-connected-versus-disconnected-native-cache-observation)).
That pair shares the PID number `278582`, but with the date now fixed
(these reports are 10 Dec; that pair is 3 Dec, with the 4 Dec knob restart
in between) they are **different sessions sharing a reused PID**, not one
session [O/I]. It found `engine.RPMSpeed` **absent** from provider
`0xa2f3188`'s map, with the proxy invalid.

The static trace says a first bind calls `getProperty`, which creates the
map entry
([phone subscription](2026-12-03-cds-first-plan.md#where-the-phone-subscription-lands)).
So a bound subscription in a provider should leave an entry there. Because
the two captures are now known to be different sessions, we cannot line
them up as one connection: the absent entry at `0xa2f3188` on 3 Dec says
nothing certain about which provider backed scope `0x3a96a68` on 10 Dec,
and neither capture records the provider↔scope mapping. The tension stays
open [?], and the shared-session reading that previously looked likeliest
no longer holds.

This is exactly what the §3 observer closes. It reports each scope's
address next to its provider and that provider's bind state, and it
samples only providers with a bound `engine.RPMSpeed`.

**Raw reports.** Consistent with earlier practice, the raw JSONs should
stay outside Git. A derived audit can be committed at push time, as with
the [27 Nov audit](evidence/2026-11-27-sports-rpm-report-audit.json):
file names, sizes, SHA-256, and the fields above. Codex will add
that derived audit from the verified figures at push time.

## For review and pushing

- New files only: `tools/trial-a-discovery/*`, `tools/rpm-value-observer/*`
  and this doc. No existing file changed. No payload, ZIP or car binary is in the change (the
  assembler refuses output inside the checkout).
- Sign-off still needed:
  1. the PROPOSED "discovered" definition, plus the four choices in §1.2.
     Choice 2 is now code-backed;
  2. whether the runbook's step-6 gate and its abort rules are acceptable;
  3. Codex's ruling on gate (a): is SSH + QNET-dependent recovery
     acceptable for Trial A?
- Every discovery verdict stays marked PROPOSED until sign-off.
- Trial A stays unscheduled. HMI loading stays paused. The §3 observer is
  an owner-gated car read and is not scheduled.
