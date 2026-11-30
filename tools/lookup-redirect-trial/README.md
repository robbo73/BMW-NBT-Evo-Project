# Isolated lookup redirect trial: offline build preparation

This is one C-only executable containing a lookup helper child and its
parent client. It uses the separately reviewed reply builder/policy and
corrected SDK binding. This preparation runs host tests and cross-builds
the binary for offline inspection. It supplies no car execution commands.

Run the standalone preparation from its root on Ubuntu:

```sh
bash tools/lookup-redirect-trial/build_review.sh
```

The script verifies the complete source manifest, runs 9 codec/policy
tests and 35 callback/control/gate tests, and uses the existing QNX Docker toolchain with
warnings treated as errors. It never executes the resulting ARM ELF. Each
run creates a fresh HOME review directory/archive. Upload the archive it
prints; it contains private SDK-derived preprocessing and a target binary,
which must stay out of Git. No milestone-7 path or BMW connection is used.

## Intended native behavior, not yet tested on QNX

Default/help and invalid arguments create nothing. The explicit normal
expiry or forced-death mode would start one helper child. The helper
creates a private PID-named directory and a fixed 586-byte ordinary RAM
file, closes its writer and sets its mode to 0444. A process-owned exact
lookup name under /dev redirects to that file. No plugin roots, XML,
libraries, HMI operations or telemetry requests are involved.

The parent first checks the direct file bytes and the helper-supplied
device/inode identities. It opens raw and unbuffered stdio handles through
the redirect, confirms their backing identity and reads control data.
Only after those controls does it wait for normal helper exit, or kill
its own unreaped helper child. It requires the expected wait status,
absent lookup name (with at most one second of bounded observation) and
ENOENT from a new open before post-exit probes.

Both held handles must still seek/read all 586 bytes exactly and close
successfully; stdio must also report ftell==586. The parent rechecks the
ordinary backing file and deletes only the checked file/directory after
all held handles close. Errors preserve remaining fixtures for inspection.
Path checks are best effort, not atomic protection against another root
process replacing files. A live name is never removed using unlink in
the native implementation; detachment uses the helper's own attachment ID.

## Bounds and ownership

The active native parent installs default, unblocked SIGALRM before I/O
and keeps a 25-second alarm across output, reads, wait and cleanup. Its
helper has an independent 15-second termination alarm and a normal
10-second service lease, polled using the previously exercised dispatch
timeout pattern. Clock failure/backwards time aborts. Parent death leaves
the helper to expire independently and the RAM backing file for inspection.
These signal/expiry paths remain untested for this new binary on QNX.

The parent signals only the one child it created. SIGCHLD is reset to its
default without automatic reaping. Only an exact successful wait or ECHILD
ends ownership; other wait errors retain ownership for bounded abort.
All output remains under the active alarm. The program emits a provisional
RESULT record, not PASS, and retains its post-write deadline check. The pure
assess_trial.py gate requires all native revision-2 normal-expiry records,
empty stderr and actual program/transport exit 0. A candidate followed by
STOP or signal termination cannot pass. A vehicle transport/capture package
is not supplied by this build preparation.

## Callback and host-test limits

The native callback accepts ordinary read-only OPEN only, with a matching
backing-file identity/mode. It bounds parsing by the minimum of valid kernel
msglen and allocated message-buffer size, checks the connect
message pointer and offset, and uses the reviewed SDK field extractor.
The helper has one dispatch loop and a stable reply buffer; it never
creates an OCB or supplies data-read handlers. It does no stdout I/O; counters
are printed after detachment. SIGTERM requests graceful helper shutdown,
while the independent SIGALRM keeps its default terminating action.
Combined requests and all mutation handlers are excluded. srcmsglen is not
read: the captured libc's default channel flags omit SENDER_LEN.
Actual QNX context values, registration/metadata semantics and
redirect acceptance remain runtime questions. Existing names are refused
before attachment; no atomic namespace-exclusivity guarantee is claimed.

Fifteen Linux control-flow tests use private fixture roots and a short
lease. Their symlink stand-in is explicitly different from a QNX
process-owned name. A normal stand-in run passes; killing it leaves the
ordinary symlink alive, which the client correctly rejects. Other tests
cover wrong bytes, wrong exit, surviving names, missing readiness, linked
roots, closed/blocked output, parent death, ECHILD/EIO ownership and clock
failure after the provisional result.

Ten callback tests exercise the actual callback and SDK wrapper using
host fixture types, with SETIOV deliberately absent. They cover complete
reply bytes/status/IOV, truncated lengths, invalid contexts, malformed
requests, saturation, changed backing metadata, arbitrary srcmsglen values
and a completely full stdout pipe. Ten pure gate tests use explicitly
synthetic native-looking logs and reject omissions, duplication, reordering,
truncation, hidden bytes, wrong statuses and contradictory completion.
Helper lookup counts are reported separately, without inventing an exactly-two
requirement. Both held descriptor identities are checked by the C client
independently of the count. These fixture types are not QNX headers or an
ABI/IPC emulator. No native behavior, XML/HMI integration, crash fix or live
RPM is established by host tests or a build.
