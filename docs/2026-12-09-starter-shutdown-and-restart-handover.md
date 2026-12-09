# Handover — starter.cfg `Shutdown` scope and HMI-restart review — 9 December 2026

To Codex / owner, from Claude. **Offline, read-only session. No vehicle test ran
today.** This note hands over today's static review of the saved `starter.cfg`,
`OnOffHuOmapApp` and the matching vehicle `HmiMain3D`, and the vehicle tests that
remain gated. Nothing was placed on, run on, or read from the car; the private BMW
binaries were examined with `strings`/`grep`/XML parsing only, never executed or
loaded.

Legend: **[P]** proven from a saved artifact · **[O]** owner on-car observation
(prior) · **[I]** inference · **[?]** open / needs a vehicle test or a binary not on
this VM.

## Status

- **DONE** — Located and confirmed the three saved artifacts on the VM:
  - `/home/rob/starter.cfg` — XML `DynamicConfig version="30"`, variant `HU`.
  - `/home/rob/OnOffHuOmapApp` — ELF 32-bit ARM, QNX, stripped (Process 0,
    `/opt/core/bin/OnOffHuOmapApp`).
  - `/home/rob/HmiMain3D-car` — ELF 32-bit ARM, QNX, stripped, 58,795,504 B;
    matches the `027cf939…` build cited across the docs.
- **DONE** — Extracted the exact HmiMain3D process entry and its package (below),
  verified by parsing `starter.cfg`.
- **DONE** — Characterised the `<Shutdown>` field domain and its peers across all
  124 process entries.
- **DONE** — Mapped the OnOff state machine / reset tiers from `OnOffHuOmapApp`
  strings (static only).
- **IN PROGRESS / BLOCKED** — The headline question (does `Shutdown=IGNORE` fire on
  package-stop, whole-unit shutdown, or both?) cannot be closed from the three
  artifacts; see Blockers.
- **NOT STARTED** — Any vehicle test. HMI loading stays paused per standing rules.

## Key facts (proven from the artifacts)

**HmiMain3D process entry [P]** — `starter.cfg`, Process 17, hosted by Package 14
`HMI` (`RequestState=STOP`, `HostsProcess=17`, `RequiresPackage=13`; all four of its
`Start/Stop Entry/Exit` actions are `NO_ACTION`):

```
<Number>17</Number>  <Name>/opt/hmi/bin/zipped/HmiMain3D</Name>
<StartParam>BACKGROUND_SILENCE</StartParam>
<OnTerminate>IGNORE_ALL</OnTerminate>
<Shutdown>IGNORE</Shutdown>
<ShutdownThread>-1</ShutdownThread>
<KeepInterface>false</KeepInterface>
<MaxProcessRestarts>0</MaxProcessRestarts>
<FinalAction>IGNORE</FinalAction>
```

`OnOffHuOmapApp` (Process 0, Package 1 `ONOFF`, `RequestState=RUN`) carries the same
`Shutdown=IGNORE` / `OnTerminate=IGNORE_ALL` / `FinalAction=IGNORE` /
`MaxProcessRestarts=0`.

**Field domains across all 124 processes [P]:**
- `<Shutdown>`: `IGNORE` ×120, `SIGTERM` ×4. The only `SIGTERM` users are
  flush-sensitive services: `trace-recorder-app` (P9, P10), `ziploader` (P43),
  `srv-hddmgr2` (P60).
- `<FinalAction>`: `IGNORE` ×122, `SHUTDOWN_SYSTEM` ×1 (`TunerAppSdars` P23),
  `EXTERNAL_RECOVERY` ×1 (`start_screen.sh` P120).
- Package `<Action>`: `NO_ACTION` ×319, `GOTO_BACKGROUND` ×1.

**OnOff state machine (from `OnOffHuOmapApp` strings) [I]:** package start/stop is
`triggerUnloaded2Run` / `triggerRun2Stop`; system shutdown is a *separate* edge,
`triggerFullyOperable2Shutdown` → `triggerShutdown2Unloaded`. Reset tiers present as
distinct strings: `ApplicationReset` / `ApplicationErrorReset`, `ECUReset`,
`SystemReset`, `BIOSReset`, `BootLoaderReset`, plus `_preReset*` power-down states
(`_preResetReadyForShutdown`, `_preResetPowerDown`, `_preResetPrePointOfNoReturn`, …).

## Decisions / conclusions

1. **`Shutdown=IGNORE` scope is not decidable from these artifacts.** The field is a
   distinct per-process directive (separate from the package `Stop*Action`, from
   `OnTerminate`, and from `FinalAction`). Its name + the SIGTERM peer-set (data-flush
   services only) make "signal sent during a controlled *shutdown* sequence" the most
   plausible reading [I], and the OnOff strings show package-stop and shutdown are
   different edges [I] — but whether `starter` also consults `<Shutdown>` on an HMI
   package `Run→Stop` is **[?]**. The dispatch logic lives in `/opt/sys/bin/starter`
   + `libnbt_starter_plugin-omap.so` (named in
   `docs/2026-12-04-recovery-observations.md:147`), **neither of which is on this VM**.
   Do not assert a package-stop vs shutdown answer without one of them.
2. **No `starter.cfg` knob on Process 17 restarts HmiMain3D [P/I].** With
   `OnTerminate=IGNORE_ALL` + `MaxProcessRestarts=0` + `Shutdown=IGNORE`, starter will
   neither relaunch it after death nor actively SIGTERM it on shutdown. Any restart
   that re-runs the plugin scanner must come from outside this entry (an OnOff
   transition / reset tier, or a full reboot).
3. **The only verified stock action that restarts HmiMain3D and reaches the scanner
   on this 1903 M140i is the knob restart — but it is a full reboot, not an HMI-only
   trigger.** The plugin scan is start-up-only [P]
   (`docs/2026-12-08-discovery-scan-and-trial-plan.md:13–35`:
   `0x100de2c`→`0x21cff4`→`0x2439f5c`→`0x2439ee0`→`0x2439860`). The 4 Dec knob restart
   replaced the PID (278582→274486) [O]
   (`docs/2026-11-30-xml-only-observation-recovery-plan.md:254–263`) but cleared RAM
   on both processors and advanced the boot counter
   (`docs/2026-12-04-recovery-observations.md:36–47`) — so it reaches the scanner yet
   destroys any RAM-only backing.
4. **`appreset` is a lead, not documented 1903 behaviour [?].** The `ApplicationReset`
   tier in `OnOffHuOmapApp` is consistent with an app-scoped reset existing [I], but
   nothing proves it restarts Process 17 or runs the scanner, and `OnOffDSICommander`
   is not on this VM. Keep it unverified; see the drafted test in
   `docs/2026-12-08-discovery-scan-and-trial-plan.md:431–449`.
5. **MINI report stays scoped to its build.** No MINI-specific report file exists in
   this repo. Per the owner's framing, a MINI observation of only a *package-state
   change* does not establish an HmiMain3D process replacement or a scanner run and
   must not be generalised to the 1903 M140i.

## Changes / verification

- Branch `main` at `4147f64` (= `origin/main`); **git tree clean, no commit made**.
- This handover note is the only new file; it is a review record, not a code change.
- Verification method: `starter.cfg` parsed with Python `re`; `OnOffHuOmapApp`
  inspected with `strings -n`; `HmiMain3D-car` identity by `file` + the `027cf939…`
  hash already recorded in the docs. **UNVERIFIED:** everything marked `[?]` below —
  no on-car observation and no `starter`/plugin binary analysis this session.

## Blockers (each with what unblocks it)

- **Q1 (`Shutdown` scope).** Unblocked by: owner placing `/opt/sys/bin/starter` +
  `libnbt_starter_plugin-omap.so` on the VM for offline static analysis (preferred),
  **or** a scoped on-car observation of an HMI package stop vs a shutdown.
- **`appreset` scope on 1903.** Unblocked by: the drafted `appreset` stock-only test
  (`docs/2026-12-08-…:431–449`) — confirm the executable path/host, run once with
  plain-text RAM markers on both nodes and an empty writable plugin root, capture
  before/after HMI PID, lifecycle counter, SSH continuity and the markers.
- **OMAP-only HMI restart vs full knob reboot.** Unblocked by: a vehicle observation
  of whether an OMAP-only restart clears `/dev/shmem` / advances the boot counter
  (open in `docs/2026-12-04-recovery-observations.md:63`).

## Next action

If the owner can supply the starter binary + plugin, static-trace whether `<Shutdown>`
is read on `Run→Stop` vs the Shutdown state:

```
# once /home/rob/starter and /home/rob/libnbt_starter_plugin-omap.so exist, offline:
file /home/rob/starter /home/rob/libnbt_starter_plugin-omap.so
strings -n 6 /home/rob/libnbt_starter_plugin-omap.so | grep -iE 'shutdown|sigterm|run2stop|package|finalaction'
# then disassemble the Shutdown/FinalAction dispatch (static only; never run it)
```

Otherwise the next on-car step is the already-drafted `appreset` stock-only test —
it stays gated pending owner/Codex approval.

## Skills Review

- ✅ **working-rules (memory)**: offline-only, read-only, static-analysis-only on the
  private binaries, evidence levels kept separate — all honoured.
- ⚠️ **git-sync**: nothing to push; tree clean on `main`. This note is uncommitted —
  commit it if it should be the durable Codex-facing record (owner's call; not
  committed without a request).
- ✅ **source-driven-development**: every claim cited to an exact config entry, byte
  offset, or doc line; inferences labelled `[I]` and unknowns `[?]`.

### Environment review
- **Navigation**: the three saved artifacts live in `/home/rob/` (not the repo) and
  aren't referenced by path in any doc; finding them needed a `find`. A one-line
  pointer in the repo (e.g. in a checkpoint) to where the vehicle captures sit would
  save that step next time.
- **Information access**: the `starter` executable + `libnbt_starter_plugin-omap.so`
  are the missing pieces for the Q1 answer and are not on the VM — the single highest-
  value thing to stage for the next offline session.
