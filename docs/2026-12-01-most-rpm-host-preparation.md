# MOST RPM protocol and lifecycle host preparation — 1 December 2026

The next owner step is an Ubuntu host review of
[tools/most-rpm-host](../tools/most-rpm-host/README.md). The frozen preparation
contains source, tests and a review helper, with no target executable or BMW
library. It does not edit milestone-7, use Docker/SDK, connect to the car or
load the captured DSI libraries. The source explicitly refuses QNX builds.

## Verified locally

All **32 host tests** pass: ten protocol, eighteen lifecycle and four scope/
runner checks, with no skips. The complete helper passed once from the source
and again from a fresh extraction. The ten synthetic replay results match
byte-for-byte between those runs. All fresh review-manifest hashes verify.

The fixed request candidate is `63 F0 31 01 0F 0B 12 00 02 01 0C`:
one DME OBD RPM request inside the upstream tunnel. This uses the outer
`31 01 0F0B` routine and must not be described as passive or routine-free.
The validator requires exact lengths, matching request context, DME/routine/
PID fields and a bounded positive value; malformed/error responses cannot
become zero RPM. Pending responses cannot extend the hard model deadline.
The receive route, session, device and operation examples are synthetic;
mapping these to actual DSI metadata remains unverified.

The lifecycle model withholds a candidate until send, stop and cleanup
confirmations have arrived in order. Tests cover failure/backwards clocks,
timeouts, wrong context, cancellation, late events and failed cleanup. Those
are checks of supplied events and synthetic time. The model implements no
real watchdog, callback queue, thread join, containment or protection against
a blocked native call/output. Future adapter-side stop/join confirmation must
be real; an action flag is not an implementation or quiescence proof.

## Frozen delivery

Preparation archive: `nbt-most-rpm-host-prep.tar.gz`, **15998 bytes**, SHA-256:

```text
41e5ea7fd9d3f7def884a874af85b3200a73b3d6e31ef906249a53e3496e7037
```

It contains ten ordinary files and one directory, with no links or ELF files.
The source manifest pins nine payload files. The Ubuntu helper requires only
Python 3.8+, a Linux C compiler and binutils `nm`; it creates a unique review
directory/archive under the owner's home. The generated review contains
source, compiler/environment information, host tests and explicit synthetic
replays, with no compiled executable. Upload that review archive for the next
offline inspection. Owner execution is pending.

The [derived audit](evidence/2026-12-01-most-rpm-host-preparation-audit.json)
records delivery/read-back hashes and the limits. MIT upstream protocol
provenance and its notice are retained with the source. A successful owner
run will establish host reproducibility, not native RPM or DSI ABI correctness.
The [subsequent original Ubuntu archive](2026-12-01-most-rpm-host-ubuntu-results.md)
now verifies all source pins, 32 passing tests and identical replay bytes;
the owner-pending statements above describe the preparation handoff.
Worker implementation/SDK review comes later. HMI/library-loading trials
remain paused. These changes stay local until the requested end-of-day
GitHub update.
