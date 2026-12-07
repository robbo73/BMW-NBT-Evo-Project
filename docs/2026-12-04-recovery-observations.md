# Recovery-related observations — 4 December 2026

Read-only observations made by the owner on the vehicle today, recorded for
the [XML-only observation/recovery plan](2026-11-30-xml-only-observation-recovery-plan.md).
Nothing was written, started, stopped or restarted by a project tool. The one
restart below was the owner's ordinary knob restart. The raw outputs are not
in Git and were not re-checked by Claude, who has no car access.

Legend: **[O]** observed by the owner · **[I]** inference · **[?]** open.

## Observations [O]

- **Process placement.**
  - Jacinto runs SSH (`inetd` → `sshd -i`) and the `NBTPathology` watchdog.
  - The OMAP runs HMI and its watchdog, `CSI_NBT`.
- **Crash dump location.** OMAP crash dumps go to `/fs/sda1/dump`, because
  `/var` → `/fs/sda1`. This is consistent with the dump directories in the
  [16 November checkpoint](2026-11-16-checkpoint.md):
  - OMAP `/var/dump`;
  - Jacinto `/net/hu-omap/fs/sda1/dump/jacinto`.
- **Watchdog behaviour (2022 log).** The saved `CSI_NBT` log from 2022 shows
  the watchdog taking a CPU report, a full thread snapshot and core dumps of
  the stuck processes.
- **Boot counter.** `dump/save/Lifecycle.log` went from 4753 to 4754 across
  one knob restart.
- **Shared memory.** The knob restart cleared `/dev/shmem` on both processors.
- **PIDs.** Early-boot PIDs were unchanged after the restart, and later PIDs
  shifted slightly.
- **App RAM log.** `/dev/shmem/nbt-aad-app.log` does not survive a restart.
- **No new core.** The 16 November core is the one already analysed in the
  [17 November checkpoint](2026-11-17-checkpoint.md) (SHA-256 `6b1fdf56…`);
  there is no new finding.

## Inferences [I]

- **Full reboot (strong).** The knob restart fully rebooted both processors.
  This rests on three observations:
  - `/dev/shmem` was cleared on both;
  - the boot counter advanced;
  - the early-boot PID pattern repeated.
- **A knob restart is a reset, not a scan trigger.**
  - It ends every RAM-held provider, endpoint, staged file and log. That is
    what the plan expected: a full restart can destroy a RAM provider before
    HMI scans.
  - So a knob restart can clear RAM-only trial state.
  - It is not an HMI-only scan trigger.
  - It does not undo anything written to persistent storage (`/fs/sda1`).
- **SSH and HMI faults.** SSH is served on Jacinto, so an HMI fault confined
  to the OMAP need not end the SSH session. A watchdog-driven or full reboot
  would end it.
- **Evidence after a restart.**
  - Watchdog evidence (thread snapshots, cores) and the boot counter persist
    on `/fs/sda1`, so a restart can be detected and investigated afterwards.
  - The app's RAM log is lost, so it must be copied off before any restart.

## Open [?]

- What `CSI_NBT` does after taking its snapshot: restart HMI only, or reboot
  the unit. The 2022 log, as summarised here, shows evidence collection, not
  the action that follows.
- What `NBTPathology` monitors on Jacinto, and whether it can reboot the OMAP.
- Whether an OMAP-only HMI restart (as opposed to a knob restart) clears
  `/dev/shmem` or advances the boot counter.
- How a lost SSH session behaves with an OMAP fault in progress. The plan's
  lost-SSH gate stands: no real SSH drop has been tested
  ([RAM-lease limits](2026-11-23-ram-lease-vehicle-results.md)).
- Neither gate is closed by these observations:
  - a supported XML-only discovery trigger;
  - recovery without SSH.

Live CDS/MOST RPM remains unverified. HMI exposure and loading stay paused.

## 7 December 2026 — CSI_NBT watchdog-log review [O]/[?]

The owner supplied the raw watchdog logs (`fileArchive.log`, `save/Lifecycle.log`,
`save/dumperResetHist.txt`, `wd_err_omap_442452.log`,
`wd_err_omap_442452_Systemload.log`), read offline and read-only. The raw
files stay out of Git; only names, line numbers and the incident/lifecycle
numbers are recorded here.

- **[O] The strike was on Connectivity, not the HMI.**
  `wd_err_omap_442452_Systemload.log` records `WD ERROR … Process
  opt/conn/bin/Connectivity PID 442452 CODE 1` (a CPU overrun — `procnto`
  consuming 72.3 % / 67.2 % in the last 1000 ms), at `Lifecycle Count: 3368`.
- **[O] The big log is the snapshot itself.** `wd_err_omap_442452.log` is a
  1155-line `pidin` process/thread table that captures `CSI_NBT` (PID 184355)
  mid-collection: its collector thread `GravediggerWorkerSM_Gravedigger`
  (line 239) and its two `dumper` children (PID 184356 ppid 184355, line 240;
  PID 6471786 ppid 184355, line 1153), with `bin/pidin` (line 1155) producing
  the table. The flagged process is already gone — Connectivity / `442452`
  does not appear in the table (grep count 0). `HmiMain3D` is present and
  ordinary (PID 278582, line 450).
- **[O] The four incident artifacts group together.** `fileArchive.log`
  lists `wd_err_omap_442452.log`, `wd_err_omap_442452_Systemload.log`,
  `scp.core` and `Connectivity.core` with the same archive date pair
  (2022-12-29 → 2022-12-30), lifecycle column `3175` and adjacent sequence
  `76:782`/`76:781`.
- **[O] No post-snapshot action is recorded.** No reset/reboot/shutdown line
  appears in any of the five files; the only keyword hits in the big log are
  unrelated thread names (`mcbspResetThread` line 481,
  `WaitTerminateJobWorker_OnOffNavigation` line 558, `dev-omappowermgmt`
  line 1139). The big log ends at the process table.

- **[?] The record ends at diagnostics collection.** These files are
  `CSI_NBT`'s gravedigger output for the 442452 strike and stop there. They
  do **not** establish whether iDrive restarted, the unit rebooted, or nothing
  followed. The counters cannot bridge the gap: `save/Lifecycle.log` and the
  `fileArchive.log` header both read `Current Lifecycle: 4753` and
  `save/dumperResetHist.txt` reads `5158`/`0` — current-state values at copy
  time, not incident values. The strike was at lifecycle 3368, roughly a
  thousand power cycles before the current 4753, so no counter isolates this
  incident's aftermath.
- **[O] Same incident vs context.** The two `wd_err_omap_442452*` logs (and,
  by the `fileArchive.log` grouping, `Connectivity.core` and `scp.core`)
  describe one 2022 incident. `save/Lifecycle.log`, `save/dumperResetHist.txt`
  and `fileArchive.log` are current counters/index captured at copy time, not
  records of that incident's aftermath; `fileArchive.log` also lists unrelated
  files such as the 16 November 2026 `nbt_load_probe…core` (lifecycle 4698).
- **Separate from the knob restart.** This strike is a 2022 event
  (lifecycle 3368), distinct from the 4 December 2026 knob restart
  (4753 → 4754). The matching HMI PID 278582 here and before that restart is
  not read as continuity: a recurring PID across boots is expected on QNX.

This answers "what the 2022 log shows" (evidence collection only) but leaves
the first open item — the action `CSI_NBT` takes after its snapshot — open.
Closing it needs a log that spans the incident boundary: a
`Lifecycle.log`/`dumperResetHist.txt` reading taken at lifecycle 3368–3369,
or a slog/NM trace from that cycle.

## 7 December 2026 — HMI file descriptors and starter configuration [O]/[P]/[I]

The owner read these on the car today, read-only. Nothing was started,
stopped or changed. The raw outputs are not in Git and were not re-checked by
Claude. In this section, **[P]** means proven by these owner observations.

### Observations [O]

- **`pidin fds` for `HmiMain3D` (PID 290871):**

  | FD | Target | Note |
  | --- | --- | --- |
  | 0, 1 | kernel | likely `/dev/null` [I] |
  | 2 | `/dev/ser1` | serial UART |
  | 3 | `/dev/slog` | opened for writing |
  | 11 | `/dev/biomgr/HBWATCHDOG2` | watchdog heartbeat |

- **Starter command line:** `-c /opt/sys/etc/starter.cfg`, with plugin
  `libnbt_starter_plugin-omap.so`.
- **`HmiMain3D` entry in `starter.cfg`:**
  - `Process 17`;
  - `StartParam BACKGROUND_SILENCE`;
  - `OnTerminate IGNORE_ALL`;
  - `MaxProcessRestarts 0`;
  - `FinalAction IGNORE`;
  - arguments `-c=DSI,MOSTSubSystem …`.
- **Parent in the 2022 snapshot.** `wd_err_omap_442452.log` shows
  `opt/sys/bin/starter` as PID 8197 (line 29) and lists it as the parent of
  `HmiMain3D` PID 278582 (line 450). Claude checked this against the raw log
  offline.

### Conclusions

- **[P] HMI stderr goes to the serial port, not to slogger.** FD 2 is
  `/dev/ser1`, so anything the review code writes to FD 2 cannot be seen over
  SSH.
  - **Recommendation:** log through `slogf` instead.
  - **Caveat:** the boot `libc.so.3` does not export `slogf`, and an earlier
    candidate's hard import failed with `unknown symbol: slogf`
    ([16 November checkpoint](2026-11-16-checkpoint.md)). So `slogf` must stay
    an optional symbol resolved with `dlsym`, as in the current candidate
    ([17 November checkpoint](2026-11-17-checkpoint.md)), not a required
    import.
  - HMI already holds `/dev/slog` open for writing (FD 3).
- **[P] Starter does not restart the HMI.** Starter's entry for the HMI sets
  `MaxProcessRestarts 0`, `OnTerminate IGNORE_ALL` and `FinalAction IGNORE`.
  This reading takes those keys at their plain meaning.
  - That starter is the HMI's parent rests on the 2022 snapshot only. Today's
    parent of PID 290871 was not observed.
  - **Pending for the next connected session:** a `pidin -p 290871` family
    check, to confirm that starter is still the parent.
- **[I] HMI recovery after a crash rests on the watchdog heartbeat.** HMI
  holds `/dev/biomgr/HBWATCHDOG2` open (FD 11), and starter takes no action
  when it ends. So a crashed HMI would stop sending heartbeats, and any
  recovery would come from the watchdog side.
  - Whether that recovery restarts only HMI or reboots the unit is still the
    open `CSI_NBT` question above.
  - Which component watches `HBWATCHDOG2`, and what its timeout is, are
    **[?]**.

Live CDS/MOST RPM remains unverified. HMI exposure and loading stay paused.
