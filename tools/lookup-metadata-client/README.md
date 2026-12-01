# Chromebook metadata capture client — authentication update

This is client `metadata-capture-auth-1`, in the new folder
`nbt-lookup-metadata-auth-ready`. Native revision 2 and its strict assessor
are unchanged. No Ubuntu rebuild or BMW connection is needed to install and
check this package locally. Preserve the old ready folders and captures.

The earlier trial reported all thirteen native checks completed in 10021 ms,
but its capture remains REJECT because two SSH password-retry messages were
in stderr. That original result has not been changed or sanitised.

## What changed

Each SSH connection now permits one password prompt only and uses password
authentication without falling back to keyboard-interactive/public-key
methods. Shared connections are disabled and connection attempts are one.
OpenSSH authenticates before executing the remote command: a wrong password
ends that connection before remote execution, rather than succeeding after
retries and mixing retry messages into a completed trial capture.

This is one prompt per connection, not one prompt for the entire action.
RAM/help checks still use separate connections, so several consecutive
password prompts during an action can be normal. No password is stored or
passed as a command argument. Host-key settings and the BMW password are
unchanged. There is no automatic retry after any failure.

The capture records the client revision independently of the native revision.
SSH status is now retained even if stdout lacks a complete program trailer.
All stderr still causes rejection. Nothing strips, ignores or whitelists
password warnings, and the strict assessor's bytes remain unchanged.

## Install and test offline — Chromebook Linux

Save `nbt-lookup-metadata-auth-ready.tar.gz` in `~/bmw-idrive`, verify its outer
checksum against the supplied value, then run in `robbo73@penguin`, not BMW SSH:

```sh
cd ~/bmw-idrive &&
tar -xzkf nbt-lookup-metadata-auth-ready.tar.gz &&
cd nbt-lookup-metadata-auth-ready &&
sha256sum -c SHA256SUMS &&
python3 -B capture_metadata_trial.py check-local &&
python3 -B -m unittest -q test_client test_assess_metadata
```

All 44 checks should pass: 31 client and 13 unchanged assessor. No network,
ARM execution or target access is involved. One case runs the local OpenSSH
client with `-G` to inspect effective options against conflicting test
configuration; it does not connect or authenticate. If OpenSSH is absent,
that case is explicitly skipped rather than claimed as passing.

If extraction reports existing files, do not overwrite or re-extract. Run
the local checks in the existing auth-ready folder, or preserve that folder
and use a fresh extraction location if its checks fail. Do not mix scripts
or manifests from older packages. Python 3.8+ and OpenSSH are sufficient.
No GitHub pull or Python dependency installation is required.

## Exact unchanged native executable

`bin/nbt_lookup_metadata_trial`, 21416 bytes, SHA-256:
`28cdb11b7289749644e40be2fe165a759fecd6bef5c4602153d284e0fec8b50a`.
RAM destination: `/dev/shmem/nbt_lookup_metadata_trial_28cdb11b7289`.
Only the remote RAM copy is made executable. The local ARM file is data.
The assessor and binary must exactly match the reviewed revision-2 owner build.
The 56-byte frame, 2056 maximum capacity, identity, operation, expiry and
cleanup checks remain unchanged. No plugin, XML, HMI, CDS, ECU or RPM operation
is implemented. Earlier framework-related restarts remain unresolved.

## Later connection checks

Offline installation does not require another BMW trial. Do not rerun one
to repair or replace the historical rejected capture. A later distinct
capture, if requested, must keep its own original result and raw streams.

Once a later car session is requested, use a stationary car with stable
iDrive. Run all client commands from Chromebook Linux; the script opens its
own SSH connections to root@192.168.16.101 and invokes `on -f hu-omap`.
First check the existing RAM copy and unchanged help:

```sh
python3 -B capture_metadata_trial.py check-ram &&
python3 -B capture_metadata_trial.py help-only
```

If RAM was lost after sleep/reboot, copy from this verified package, then
repeat the help check:

```sh
python3 -B capture_metadata_trial.py copy-ram &&
python3 -B capture_metadata_trial.py help-only
```

Copying refuses linked or changed existing files and never overwrites them.
It verifies ordinary-file/execute status, size and an independent read-back
hash. It creates no directory in /dev/shmem and uses no shell printf/rmdir.
Help must report `lookup-metadata-2` and `NBT_METADATA_HELP_EXIT status=0`.
The original offline-build warning is preserved as part of exact output.
Share the help output before any separately requested active trial.

## Capture behavior, when separately requested

The explicit action remains `python3 -B capture_metadata_trial.py trial`.
It checks RAM/help first, then makes one active SSH invocation. The lease is
ten seconds after successful authentication, with unchanged native 15/25-second
child/parent alarms; emergency paths remain unverified. Each SSH call has a
90-second timeout including authentication; this is not a whole-native-trial
bound. No forced-death action exists.

A read-back/help failure stops before the active step. Any final-connection
failure or ambiguous capture must be preserved and reviewed before another
active invocation. Do not infer that an arbitrary timeout or disconnect
means the native program never started. Never retry a STOP/REJECT or strip
stderr toward ACCEPT. There is no automatic reconnect or resubmission.

New captures go beside the package in `nbt-metadata-auth-run-*`, preserving
exact `ssh.stdout.raw`, `ssh.stderr.raw`, `result.json`, and `capture.log`
when framing succeeds. The new client revision is saved in result.json.
Acceptance still requires complete ordered native records, genuine program
and SSH status 0, empty stderr, and the unchanged strict assessor accepting.
A successful dummy capture would not establish HMI integration or live RPM.

## Provenance and local packaging

The native ELF, gate and owner build audit are pinned to the already reviewed
revision-2 build. The packager refuses existing destinations and verifies the
owner inputs before bundling the new client. No SDK outputs or BMW shared
libraries are included. All current changes remain local until the owner's
end-of-day GitHub update.
