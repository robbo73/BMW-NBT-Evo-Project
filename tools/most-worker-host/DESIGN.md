# Host callback and containment preparation

This implements a Linux-only callback queue, ownership/clock helpers and an
integrated child-process fixture. It is **not** a native worker or a fake DSI
ABI. Both the new header and unchanged protocol header refuse QNX compilation.
There is no networking, library loader, service registration or vehicle call.

## Real code exercised here

The queue stores eight bounded events, each containing a copied fixture
profile, receipt timestamp and up to thirteen packet bytes. Neither callback
input pointer survives return. The callback uses mutex trylock, never blocking
lock. Full, contended, invalid or failed-mutex operations atomically latch a
permanent failure. All accesses to the shared fault/accepting words use GCC
atomic builtins; volatile is not used for cross-thread publication. The owner
also uses trylock and treats contention as failure. This favors failure over
losing a possibly relevant event. It is not a throughput-tuned production queue.

Stop prevents new enqueue attempts. An already entered producer may still
finish; stop is not quiescence. The owner must actually join all producers,
recheck the sticky fault and only then destroy the mutex/storage. The API's
joined argument is a caller contract, not evidence that a vendor thread ended.
The integrated fixture performs a real pthread_join before model STOP_OK and
queue destruction. Native callback threading and GCC atomic lowering still
require separate review. No code is made target-ready by defining away a guard.

The fixture starts with no threads, arms parent timers, then forks one child.
The child arms its own self-kill timer before its test readiness notification,
and only then creates a producer thread. This avoids forking a threaded DSI
process. The callback invalidates its stack data after enqueue; the consumer
still sees the original copy. Setup, send and packet metadata fed into the
unchanged protocol model are **synthetic**. Actual Linux threads/processes/
timer operations must not be confused with a real DSI connection.

## Owned child, deadlines and exact output

The parent explicitly retains normal SIGCHLD zombie semantics and collects
only the exact child PID. Signals require owned, uncollected, non-lost status.
EINTR preserves ownership, unexpected wait errors latch failure and preserve
ownership, and ECHILD ends ownership without a status and forbids signalling.
Only an exact successful collection permits normal result acceptance. Tests
cover these rules with function injection, without killing a synthetic PID.

Fixed Linux fixture budgets: child phase 400 ms; parent output 800 ms; parent
self-addressed kernel SIGKILL at 1200 ms; child self-stop at 900 ms if orphaned.
A periodic 20 ms signal interrupts ordinary blocked output without SA_RESTART.
Clock failure/backwards time is permanent and suppresses timed success. The
parent rechecks time after writes, including partial writes, and keeps its hard
timer armed through child cleanup and output. A frozen clock with a blocked
stdout is stopped by the independent kernel timer; no accepted log is possible.
These short budgets are host fault fixtures, not selected QNX trial timings.

The private result pipe is nonblocking in the parent and capped at 64 bytes.
Only the exact ten-byte `MWF1 2672\n` record, EOF, child exit 0, successful
collection and deadline checks can yield the synthetic completed result.
Extra, NUL, short, absent and flooded records, abnormal child exits and queue
faults fail. A positive-looking output fragment cannot override nonzero process
status; a caller must require both the complete result and exit 0. The explicit
blocked-output fixture always exits nonzero, even if its output is drained.

The optional inherited observation descriptor is a host-test lifetime pipe.
The child sends its PID only after its timer is armed and leaves that descriptor
open until exit. Tests kill/cancel only their owned parent process, then observe
pipe closure. They never signal an orphan PID or depend on /proc, namespaces,
root or init reaping. Parent-death tests establish child stop/descriptor closure,
not successful reaping by the host's init. Observation is not a native interface.

## Scope of the result

The good fixture's 668 RPM is decoded from built-in bytes. Its route/device/
session and lifecycle events are fixtures and no measurement is requested.
The inner request remains OBD 01 0C inside the candidate outer 31 01 0F0B tunnel;
only the bytes are built, never sent. Fixed model sources retain their original
pins and MIT notice. The prior 32 tests need no repeat.

The tests exercise real Linux behavior for queue copies, concurrency, joining,
owned-child termination, orphan self-stop, blocked output and kernel timers.
They do not establish QNX behavior, complete async-signal safety in a native
worker, DSI callback quiescence, native storage bounds, service availability,
receive metadata extraction/correlation, remote cleanup or live RPM. HMI and
plugin loading remain paused. A native adapter/build requires those separate
gates; this source is deliberately not a car-test package.
