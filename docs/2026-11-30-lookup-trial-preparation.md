# Isolated dummy lookup trial: Ubuntu preparation — 30 November 2026

The [verified reply/SDK build](2026-11-30-lookup-reply-ubuntu-results.md) is now
used by a separate C-only helper/client executable. This is an offline
build preparation, with no target execution or vehicle commands supplied.
The original app, hidden stages and milestone-7 inputs are untouched.

## Concrete implementation

The parent creates one helper child and receives backing-file identities
over its private pipe. The helper creates only a PID-named directory under
/ramdisk/mm, an ordinary fixed 586-byte file, and a lookup name under /dev.
Its stable reply buffer points clients at the ordinary backing path; it
does not create an OCB or provide data-read handlers. Other connect/IO
handlers are unset. Parsing is bounded by kernel msglen, srcmsglen and
buffer capacity before the reviewed SDK wrapper is called. Actual context
values and redirect acceptance remain native runtime questions.

The parent checks direct bytes and device/inode identities, opens both raw
and unbuffered stdio handles through the lookup, and verifies control reads.
It then waits for normal helper exit or kills only its own unreaped child
in explicit forced-death mode. The expected wait status, absent lookup name
and ENOENT from a new open precede any post-exit probes. Both held handles
must still read/seek/close successfully, and stdio must report length 586.
The direct backing file is checked again before cleanup.

Default/help and invalid arguments create nothing. No arbitrary PID or path
is accepted on the command line. Successful cleanup removes only the
identity-checked file and directory after readers close. Aborts preserve
remaining fixtures; discovery removal is never treated as permission to
delete a backing file while its lifetime is uncertain. Identity checks are
best effort, not an atomic defense against another root process changing
the filesystem. Namespace registration is PID-named and prechecks absence;
atomic registration exclusivity is not claimed.

## Bounds, ownership and output

The native parent uses an unblocked default-action 25-second SIGALRM across
all active I/O, child wait, output and cleanup. The helper has its own
15-second termination alarm and a normal 10-second dispatch lease. Clock
failure/backwards time aborts. The parent observes namespace disappearance
for at most one second, within its whole-trial alarm. Timer/detachment
behavior for this new executable is not yet verified on QNX.

SIGCHLD is default without automatic reaping. The parent retains child
ownership until an exact successful wait or ECHILD; other errors preserve
ownership for bounded abort. It never signals a reaped PID or an HMI PID.
Parent death leaves the helper to expire independently, with ordinary
backing data retained for inspection. A future capture must require exit 0
as well as complete expected records; a printed PASS alone is insufficient.

## Host checks and their limits

The exact frozen sources pass all 31 included host tests:

- Nine existing pure codec/policy checks remain unchanged.
- Eight callback checks compile the actual new callback and SDK wrapper
  against fixture types, without SETIOV. They check complete reply bytes,
  status/IOV, bounds, invalid contexts/requests, saturation and backing
  identity/mode/length refusals.
- Fourteen control-flow tests cover default/bad modes, successful normal
  stand-in read/seek/close and cleanup, provider errors, bad data, surviving
  names, no readiness, linked roots, blocked/closed output, parent death and
  ECHILD/EIO ownership. Blocked output is terminated by the default alarm.

The Linux stand-in uses a symlink, not a process-owned namespace. Killing it
leaves that ordinary name alive, and the client correctly refuses to pass.
Its normal success and retained file handles do not establish QNX redirect
or resource-manager behavior. Callback fixtures are neither an SDK nor an
ABI/IPC emulator. Host fixtures are excluded from the target build.

## Owner Ubuntu action

The source-only preparation includes these tools and the pinned reply
module. Run its build_review.sh to repeat the included host checks and
cross-build the new native ELF for inspection. The script also captures
full preprocessed source, assembly, ELF metadata and hashes. It checks that
host stand-in/fault markers are absent from the binary. It does not run
ARM code, install files, connect to the car or change milestone-7.

Upload the resulting private review archive. Actual QNX compilation and
the binary's dependency/import review remain pending at preparation. A
vehicle-ready capture/execution package is not supplied yet. This step
does not establish HMI directory enumeration, scan/recovery behavior,
custom-plugin stability, CDS delivery or live RPM.

Owner follow-up: the [uploaded Ubuntu build](2026-11-30-lookup-trial-ubuntu-results.md)
now verifies all 31 tests, exact source/output pins and the C-only ELF.
All 57 strong import names and the four-byte errno COPY object are covered
by the captured libc. This closes build/import inspection for this version;
native redirect/lifetime behavior and the vehicle capture package remain pending.

Revision-2 follow-up: the [external review and independent channel trace](2026-11-30-lookup-trial-review-followup.md)
identified three corrections before any car run. Revised source and the
completion gate pass 44 host checks; a new owner QNX build is required.
The revision-1 executable is historical and superseded for vehicle use.
