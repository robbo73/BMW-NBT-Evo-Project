# Standalone worker boundary proposal

This is a design and compile-only public-SDK capture, not a worker. The
earlier fixed protocol model deliberately refuses QNX compilation. Its owner
Ubuntu result (32 tests and ten synthetic replays) is already verified and
needs no repeat. No DSI declarations are made into SDK facts here.

## Process and callback ownership

Proposed topology: a C launcher parent owns one unreaped worker child. The
worker owns its DSI app, stream storage and DSI loop thread. Neither process
lives in HmiMain3D. No plugin, autostart, watchdog configuration or existing
diagnostic process is changed. The diagnostic route is separate from HMI
admission and does not solve the earlier restart investigation.

The parent must establish its own monotonic hard-stop mechanism before
forking. A startup clock/timer failure refuses the trial before a child or
DSI connection exists. A self-addressed kernel timer bounds the parent even
if a call or output blocks; software deadlines alone are insufficient. The
worker also needs an independent self-stop if the parent dies. Exact budgets
are not selected by this capture, and compile success does not demonstrate
timer delivery or recovery on QNX.

Use SIGCHLD's normal zombie retention and exact-PID waitpid. Never use
automatic/no-zombie reaping, wait-any, or signal after collection. Only an
exact successful wait ends owned-child status. ECHILD means ownership is
lost: never signal that PID again and fail acceptance. Other wait errors
retain ownership for bounded abort handling. These rules need implementation
and regression tests, including clock failure, late output and owner death.

Only the serialized worker owner can issue a request or transition lifecycle
state. A DSI callback must bounded-copy stack-backed data before return;
it must not retain an event/stream pointer or call drawing/model functions.
A fixed-capacity queue can use pthread_mutex_trylock: contention/full queue
must mark failure, never block or silently drop a potentially relevant event.
How to publish that failure without a data race remains an implementation
requirement; merely adding a volatile integer is insufficient. Queue lifetime
must exceed all callbacks, and a complete loop join must precede free/unload.

If initialization, send, stop or join hangs, the parent contains the entire
worker process using its retained ownership. It must not label a kill as
orderly DSI shutdown, nor assume remote service registration was cleaned up.
Do not free storage while the loop may still run. SDK pthread_join availability
does not make that call bounded, and this design does not rely on timed join
or pthread cancellation being safe inside vendor code.

## Wire and result boundary

The only proposed first measurement remains one DME OBD `01 0C` wrapped by
the upstream `31 01 0F0B` routine. Service registration and that outer routine
are active operations. No scanning, alternate ECU, arbitrary DID, memory
address or retry interface belongs in the first worker.

The fixed host policy requires matching context, exact lengths, DME/routine/
PID and bounded values. Its sample route/session/device/operation fields are
synthetic. Before a real adapter can use it, trace the actual event/header
and streamed fields from DSI through the MOST reply, including correlation,
and identify which values can be verified. If the native transport lacks a
proposed correlation field, redesign the policy explicitly rather than
inventing metadata. A guessed `operation=12` is not a deployment profile.

A candidate value is not success until send confirmation, actual loop stop/
join, local cleanup and complete bounded output all succeed. The parent must
capture bounded exact bytes through a nonblocking pipe and preserve child
exit status; a log alone cannot override failure. Reads, partial writes,
EINTR, EOF, pipe-full and clock failure must be tested. Parent output also
needs a bound. No file or pipe record automatically proves producer freshness.

## Library and ABI gates

Both coherent DSI families now have named import coverage. No family is
selected here. A future linked output must explicitly retain the socket
provider omitted by broker DT_NEEDED, and inspect dependencies/relocations
before any runtime test. Named exports do not prove successful relocation.

Previously checked library instructions support 64 cleared stream bytes,
224 cleared app bytes and callback slots CC/D0/D4/DC. They do not establish
that every native access fits an opaque holder, or that upstream's 460-byte
holder is a vendor sizeof. The 16-byte response event is stack-backed and
short reads can assert. Stop queues an event; it is not a thread join and
its second argument becomes a loop return value. All remain explicit adapter
review items, not claims settled by public SDK signatures.

## What this Ubuntu capture establishes

The source has no main function, private DSI declarations or library binding.
It captures public SDK headers, 22 function-pointer signatures, four small
ABI assertions and 39 named constants/layout values. Three wrappers typecheck
poll, nonblocking fcntl and sigevent member access. The compiler emits text
preprocessing, macros and ARM assembly only; there is no object/link/run step.

The capture includes dynamic-loader declarations because a future adapter
may use them, not because any library is opened now. Clock, timer, thread,
poll and process declarations establish SDK compatibility only. They do not
prove real deadlines, async-signal safety, callback quiescence, remote cleanup,
service availability, live MOST RPM or safe HMI loading.
