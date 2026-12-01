# Chromebook package: revision-2 dummy lookup trial

This frozen package contains one reviewed C-only ARM executable, the unchanged
normal-expiry gate, a Python capture client, tests and derived build metadata.
Python uses only the standard library. Default/help creates nothing and opens
no connection. `check-local` works without the car.

Save `nbt-lookup-trial-ready.tar.gz` in Chromebook Linux `~/bmw-idrive`.
In the **Chromebook Linux terminal** (`robbo73@penguin`, not BMW SSH):

```sh
cd ~/bmw-idrive &&
tar -xzkf nbt-lookup-trial-ready.tar.gz &&
cd nbt-lookup-trial-ready &&
sha256sum -c SHA256SUMS &&
python3 -B capture_lookup_trial.py check-local
```

The archive checksum is supplied beside the download. `tar -k` preserves an
existing folder; if extraction says files exist, stop and use the already
verified folder or keep the older folder separately. Do not overwrite it.

## Copy and help only

With the stationary BMW accessible over SSH, run in the same Chromebook
terminal:

```sh
python3 -B capture_lookup_trial.py copy-ram &&
python3 -B capture_lookup_trial.py help-only
```

These are separate from the active trial. Copy writes only the fixed flat
file `/dev/shmem/nbt_lookup_redirect_trial_3ab588a80bb6` on **hu-omap**,
using `on -f hu-omap`. Existing files are never overwritten; a symlink,
nonmatching file, nonexecutable file or transfer/read-back error stops.
Existing exact bytes may be reused after independent hash verification.
Do not delete or replace a mismatched file to make this pass.

The helper uses the established ssh-rsa compatibility option and disables
SSH connection sharing. It asks for the existing root password as needed;
it stores no password/key and changes no SSH configuration. Bavarian may
still be needed to open access after the car sleeps. No authentication error
is bypassed; diagnostics cause a stop even if later authentication succeeds.

Expected: the exact executable hash is VERIFIED; help reports
`Revision: lookup-dummy-2` and `NBT_LOOKUP_HELP_EXIT status=0`.
The unchanged help text includes both binary modes and its original offline
review warning. This package exposes **normal expiry only**; do not invoke
the binary directly or select its forced-death mode.

## One explicit normal-expiry trial

After the copy and help checks pass and the iDrive screen is normal/stable,
run in Chromebook Linux:

```sh
python3 -B capture_lookup_trial.py trial
```

An engine-off test is sufficient. The native run normally takes about ten
seconds after authentication. The client rechecks RAM and help before its
single invocation. It performs no retries or background connection setup.
If SSH drops, iDrive restarts, the command reports STOP/REJECT, or the result
is incomplete, stop and share the capture; do not repeat the trial.

The executable creates its own PID-named dummy directory/backing file under
`/ramdisk/mm` and a process-owned lookup under `/dev`. It opens raw and
unbuffered stdio descriptors, confirms both match that ordinary file, then
waits for the ten-second helper lease to end. A new open must fail after
helper exit, while both held descriptors must still seek/read/close. Only
then does it remove its exact checked backing fixture. Aborts preserve
remaining fixtures for inspection. The native parent has a 25-second alarm
and helper a separate 15-second alarm; those paths remain unverified on QNX.

No plugin roots, XML, shared-library loading, HMI call, signal to HMI, restart,
CDS bind, ECU request or RPM query is included. This is a file-lifetime test.
It does not establish a crash fix or authorize HMI/plugin activation.

## Evidence and acceptance

The OMAP shell observes the program's actual `$?`, emits one final
`NBT_LOOKUP_PROGRAM_EXIT status=...` line and exits with that value. The
client captures SSH stdout/stderr separately as exact bytes. It strips only
that validated final trailer for the unchanged gate and also requires SSH
status to agree. It never substitutes a manually asserted success status.

ACCEPT requires all ten ordered revision-2 native normal-expiry records,
valid identities/counts/timing, empty stderr and program/SSH status 0.
NULs, repeated/truncated trailers, a provisional RESULT followed by STOP,
nonzero status or transport loss cannot pass. Counts are reported; exactly
two lookups is not invented as a prerequisite. The real descriptor-identity
checks are in the C executable.

A fresh local `../nbt-lookup-run-*` directory holds `ssh.stdout.raw`,
`ssh.stderr.raw`, `capture.log` when framing was complete, and `result.json`.
The metadata includes byte counts and raw stream hashes. Preserve the whole
directory. A timeout keeps available partial bytes and a REJECT result.
Authentication/transport have a separate 90-second local timeout; that is
not a proven native whole-trial deadline. The gate limits normal stdout to
16 KiB and rejects malformed/oversized captures after collection.

## Offline checks and provenance

The reviewed executable is 18923 bytes, SHA-256
`3ab588a80bb6db5b197b9b4af29d03d3933adf16ce88e094904726ee39073fe6`.
It comes unchanged from the owner archive
`nbt-lookup-trial-review.6W4a0L.tar.gz`, SHA-256
`cf3de83d180427e5ba64ccb3ef0c9fbdfa1dbe60d6e5d33cf5bf0b9f94a1ac9e`.
That build passed 44 owner host checks. Source/ELF/import inspection is
recorded in `audit.json`; named libc coverage is not full ABI/runtime proof.
No SDK preprocessing or car library is distributed here.

The package's 21 capture tests use mocked SSH and synthetic logs. The
unchanged gate has ten synthetic tests. To run those checks on Linux:

```sh
python3 -B -m unittest -v test_client test_assess_trial
```

These tests execute neither ARM nor QNX code. They do not establish redirect
acceptance, native request fields, namespace/signal behavior or file-handle
survival. The package has not been run on the BMW. Actual HMI activation
remains paused and live CDS/RPM remains unverified.
