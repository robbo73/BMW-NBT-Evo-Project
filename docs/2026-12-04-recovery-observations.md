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
