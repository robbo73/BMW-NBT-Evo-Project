# Standalone callback/containment host preparation — 1 December 2026

Following the [verified QNX SDK capture](2026-12-01-most-worker-sdk-ubuntu-results.md),
the next owner Ubuntu package implements and tests a Linux-only callback
queue, owned-child helpers and integrated process fixture. Source is in
[tools/most-worker-host](../tools/most-worker-host/README.md). It has no DSI
binding, network access or QNX adapter; headers deliberately refuse QNX builds.

## Implementation and verification

The callback queue copies eight bounded events, including up to thirteen
packet bytes. Stack input is not retained. Trylock contention, overflow and
invalid events atomically latch failure. Stop alone is not quiescence: the
integrated fixture actually joins its producer before fault recheck and
mutex destruction. Atomic builtins are host-tested; their native lowering
and DSI callback lifetime remain unverified.

The fixture forks before creating producer threads. A parent owns the
unreaped child, signals only while owned and collects that exact PID. ECHILD
forbids further signalling; other wait errors retain ownership and fail the
result. The child arms an independent self-stop before its test readiness
notification. A nonblocking parent pipe caps exact result bytes. Neither a
positive-looking fragment nor a child exit without the exact record can pass.

Linux-only budgets are 400 ms for the child phase, 800 ms for output, a
1200 ms parent kernel self-stop and a 900 ms orphan child self-stop. These are
fixture timing values, not selected QNX budgets. Time is rechecked after
writes. Broken/backwards clocks suppress timed output success; a frozen clock
and blocked stdout are contained by the independent kernel timer. Actual
target behavior and remote registration cleanup are not established.

All **26 host tests pass with no skips**, including a complete helper run
from a fresh packaged extraction. Tests exercise real Linux threads, joins,
forked children, timers and signals, with synthetic packets/lifecycle events.
They require no root, namespaces or /proc. The parent-death test uses a
child-held lifetime pipe to establish stop/descriptor closure, not host-init
reaping, and never signals an orphan PID.

Coverage includes stack copying, FIFO/wrap, full/contended queues, sticky
failure, stop/join contracts, concurrent copies or failure, owned PID rules,
clock faults, exact/short/extra/NUL/flooded records, abnormal child exits,
stuck child containment, blocked output, frozen-clock hard stop and external
cancellation. Import checks find no network/loader/DSI functions. The prior
fixed model sources are copied unchanged with their original pins and MIT
notice; no repeat of the earlier 32-test run is requested.

The helper also saves three complete fixtures: good, queue-full and stuck.
Their JSON bytes match between the source and fresh-extraction runs. The
good fixture's **668 RPM is built-in synthetic data**, never a measurement.
Each report explicitly excludes native execution and live RPM.

## Frozen owner delivery

`nbt-most-worker-host-prep.tar.gz`, **19296 bytes**, SHA-256:

```text
0d38aba9ce49868d1dbca8930153e608bd4f9de07dc96d22a9476b2ede50eb17
```

Twelve ordinary files plus one directory, no links or ELFs; eleven source
pins. Fresh-extraction byte equality, full helper results and review hashes
are recorded in the [derived audit](evidence/2026-12-01-most-worker-host-preparation-audit.json).
The helper uses ordinary Linux cc/pthread/librt and Python, not Docker/SDK,
and excludes compiled host executables from the review archive. It neither
edits milestone-7 nor connects to the BMW. Owner Ubuntu execution is pending.

Run `python3 -B review_host.py` in the extracted folder and upload the unique
review archive it prints. Before a native worker/build, remaining gates
include actual DSI event/stream correlation, object bounds, library-family
selection, callback quiescence and native timing. Linux queue/containment
tests do not prove those properties or resolve earlier HMI restarts. HMI/
plugin activation remains paused. Findings stay local for the requested
end-of-day GitHub update.

## Subsequent owner Ubuntu result

The [uploaded original host review](2026-12-01-most-worker-host-ubuntu-results.md)
now verifies all eleven source pins, seventeen output hashes, 26 passing
tests and identical fixture-result bytes. The pending statements above
describe the original handoff. No repeat is needed; QNX/private DSI and
native lifetime/timing gates remain unchanged.
