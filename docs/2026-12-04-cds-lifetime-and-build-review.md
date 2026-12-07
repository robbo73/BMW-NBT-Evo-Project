# CDS RPM lifetime and build review — 4 December 2026

Claude's [provider-side analysis](2026-12-04-cds-callback-ownership.md)
and [AppFramework comparison](2026-12-04-cds-remaining-checks.md) supply
the companion evidence.

Claude's report and the saved binaries support keeping the RPM callback
target in the app instance until descriptor destruction on the ordinary
managed stop path. Finalization can close the receipt latch while the target
remains alive. The handler then acknowledges stop, the connector closes the
CDS session, and the manager destroys the app before releasing the library.

The saved HmiMain3D connector converts the value to a parcel, constructs
message `0x40000005` and calls the app's post slot. The connector entry at
`0x2440dac` produces the message at `0x2440ed8` and calls the slot at
`0x2440efc`. AppFramework's matching relocation resolves to
`PluginApp::post(Message const&)`. In libhmiremoting the pending count
spans the synchronous connector call. Its decrement at `0x19a618`
follows that call at `0x19a5f0`. A posted app message has its own
lifetime on the app handler. Subscription deliveries and one-shot async
get replies also have separate provider collections.

The enqueue entry rejects ordinary messages when it observes state 1
and rejects all messages when it observes state 2. This check precedes
the queue lock. The nominal shutdown evidence comes from serialized
dispatch, the stop acknowledgement and connector close taken together.
The enqueue check alone gives no synchronization guarantee for an enqueue
already in progress. The app's delegate lookup and explicit removal contain
no evident shared lock. Let the framework clear the delegate map on ordinary
shutdown and reserve any cancellation while the app is open for a handler
operation serialized with delivery.

Use a synchronized close and publish operation on the receipt latch. A
standalone atomic flag check would leave a window between checking the flag
and publishing. The existing host latch already protects both operations
with one mutex. This is a design for the minimal candidate. Native loading,
exceptional teardown, recovery and live RPM still require evidence.

Claude report SHA-256
`011c648fc8d5b60ace683cbbf421f6315f1081cab57b8a3e9bae4ac2fc49abf4`.
See the [handler shutdown review](2026-12-03-cds-handler-shutdown.md) and
[provider session-close review](2026-12-03-cds-session-close.md).

## Revised report and car-build check

The connector's post is asynchronous on the saved vehicle pair. The
AppFramework relocation at `0xd160` resolves to
`PluginApp::post(Message const&)`. Its wrapper reaches the handler's
enqueue method. The CDS provider's marshal thread submits the message.
The app dispatcher invokes the delegate when it processes that message.
This was checked directly on the vehicle files, without relying on
function parity with the Ubuntu copy.

The revised note distinguishes callback-target lifetime from the lifetime
of the handler itself. The vehicle build checks the handler state before
taking the queue lock. Dispatch declines work when it observes the stopped
state. The inspected handler destructors clean up the message list and lock
without explicitly removing the handler from the dispatcher. Whether the
stock teardown sequence rules out a dispatcher reference to the handler at
destruction remains open. The app-owned latch governs receipt publication.
Its lifetime is independent of the dispatcher's ownership of the handler.
The available evidence does not attribute the earlier restarts to this issue.

The revised Claude report has SHA-256
`1a43ae21c1f9322469491054110220f097ca2adbf90386fa20f32b98798a1e49`.
Fourteen of the fifteen selected functions and all 43 PluginApp vtable
words match between the Ubuntu donor and the vehicle copy. The sole
differing word is the literal at offset `0x448` in `handleMessage`.
It resolves to the global offset table of each respective image. The
CDS dispatch instructions match.

## Dispatcher references during ordinary stop

The dispatcher removes the handler from its runnable list and clears its
scheduling eligibility before dispatching the stop message. The stop
handler clears its message list. The dispatcher skips rescheduling when
the stop dispatch returns false. The enqueue path also requires scheduling
eligibility under the queue lock before asking the dispatcher to schedule
the handler. This second condition is why the state check before the lock
alone does not establish that a stopped handler can reenter the runnable list.

The manager's ordinary path waits for the stop acknowledgement and closes
the connector before descriptor destruction. The dispatcher thread joins
occur later during manager destruction. The inspected ordinary path relies
on the dispatcher's removal of the handler as it takes the stop message.
`Dispatcher::removeHandler` also appears in `scheduleHandler` as part of
reordering the runnable list. That call is not a teardown barrier.

Selected car-build sites are CoreFramework `0xfb04–0xfb24` for queue
removal and unscheduling, `0xfb50–0xfb5c` for conditional rescheduling,
and AppFramework `0xa770–0xa788` for scheduling eligibility. The
[stock shutdown trace](2026-12-03-cds-handler-shutdown.md) supplies the
manager order. This static conclusion covers ordinary dispatch and stop
of the inspected app. Abnormal teardown and independent callers outside
the stock CDS connector need separate evidence. Earlier restarts remain
unexplained.

## Ubuntu RPM lifetime build

The returned `nbt-cds-rpm-lifetime-review.QQCbXX.tar.gz` contains six
ordinary files. All five output hashes verify. The host log exactly
matches the expected cases for initialization failure, silence, zero RPM,
error 402, malformed input, and late replies during and after finalization.

The 4,412-byte little-endian ARM ELF32 relocatable object has one call
relocation each for base initialization, subscription, initial async-get,
and base finalization. All six BMW imports match the saved AppFramework
exports. All nine libc imports match the saved vehicle libc, including
the four mutex operations and `_Stderr`. The remaining global offset
table reference is linker bookkeeping. The uploaded header and relocation
reports match independent reads of the object.

The object implements the RPM session. A managed app still needs to own
that session and retain it through teardown. App admission, recovery,
native log capture and live CDS RPM remain open.

Archive SHA-256
`6459b2de908fceee1af0098303a6d66975e66c3d6668fc89cc501d7f2de89958`.
Object SHA-256
`bdf08fd4049db50a9f51f3861072b3abd68cc1d7e5ccb78df344a0083c4e7834`.

## Managed-app ownership fixture

A Linux fixture embeds the compiled session source in a simulated managed
app and runs a delivery on a separate handler thread. The fixture parks the
handler after it has taken ownership of the delivery and before it invokes
the delegate. The lifecycle caller then closes the session twice. The
base finalizer runs once. The resumed handler delivers a synthetic 700 RPM
reading. The closed session's value count remains zero and its latch remains
blank. The fixture joins the handler and clears the connector's registration
before the app-owned session is destroyed.

The test passed with AddressSanitizer and UndefinedBehaviorSanitizer.
The fixture models the ownership order using a Linux thread join and a
stub connector. It does not establish timing on QNX or verify admission,
native log capture or recovery.

## CoreFramework comparison

The saved Ubuntu donor (`235d275f…`) and vehicle (`7c6ad2a7…`) copies
were compared using the relocation-aware rule from `8809c8a`. The
19 comparator tests passed. Seven selected functions were byte-identical,
including dispatch, dispatcher schedule/remove/shutdown, and all three
handler scheduling transitions. The dispatcher and abstract-handler
vtables matched. The three abstract-handler destructor variants differ
only in the global offset table base literal and resolve to the same
vtable relocation. This supports the ordinary stop trace on both builds.
The destructors supply no separate dispatcher removal step.

## 7 December diagnostic output review

The pinned RPM lifetime package passed its Linux log comparison again.
The review object reports the base initialization result and both request
attempts on stderr. Its callback updates receipt counters under the mutex.
The close summary is emitted after the base finalizer returns. This gives
the host fixture an exact record of an ordinary run. The summary can be
missing if HMI stops before completing finalization.

For a future managed test, capture the initialization result, each request
attempt and a bounded snapshot of the receipt counters while the app is
still running. Record finalization completion separately. A visible
snapshot with zero valid receipts supports silence over the observation
window. Missing diagnostic output leaves receipt state unknown. A recorded
zero RPM counts as a valid value, and errors have their own counter.

The vehicle libc export for `_Stderr` verifies symbol resolution only.
The saved startup log shows stock messages in `slogger`, but gives no
evidence of where this app's stderr goes. The earlier
[loader review](2026-11-16-checkpoint.md) also found no direct `slogf`
export in the inspected libraries. The older candidate has capped RAM
logging. The [knob restart observation](2026-11-30-xml-only-observation-recovery-plan.md#follow-up-with-ram-markers)
shows why a future RAM capture must be read while its node is still
running. Native log capture and the app discovery route remain open.

A separate source-only diagnostics revision adds an explicit report call
for the lifecycle owner. It copies the counters under the session mutex
and writes the observation after releasing it. Host assertions and the
expected log distinguish silence, error-only delivery and valid zero RPM
while the session is open. Reporting is refused before initialization and
after closure. The base finalizer's return has its own log record. The
QNX compile and native output route for this revision remain unverified.

### Vehicle descriptor check

Running `pidin fds` directly on OMAP for the stock HMI process
(PID `290871`) showed FD 2 open read/write on `/dev/ser1` and a
separate write-only FD 3 on `/dev/slog`. The original remote invocation
returned only the process name. For the observed process, stderr goes to
the serial device. The open slog descriptor supplies no evidence that
stderr is copied into the system log.

The matching `starter.cfg` entry says `BACKGROUND_SILENCE` and has no
explicit stderr path in the observed process block. Its
`OnTerminate=IGNORE_ALL` and `FinalAction=IGNORE` fields supply no
evidence of automatic recovery through this process entry. Other
watchdog or supervisor actions remain open. A future SSH-observed test
needs an explicit readable diagnostic destination.

The owner ran a shell-only check on OMAP through the existing SSH session.
The shell created a private temporary text file under `/ramdisk/mm` and
returned the exact expected text. The check had exit cleanup for its own
file. This verifies shell write/readback over the existing connection.
App-context write access and log capture while the managed app runs remain
unverified. RAM logs must be collected before a reset clears the files.

The source-only file-log revision adds a caller-selected path with exclusive
creation, mode 0600 and a 4096-byte budget. The callback still updates counters
without file I/O. The lifecycle owner checks log status independently from
the framework return value. A failed or short write stops further logging,
so a partial trailing line is possible and must be treated as incomplete
evidence. A fresh Linux extraction passed the previous lifecycle checks and
new checks for live readback, file collision, missing parent, size limit,
write error and short write. Managed-app write access remains unverified.

The returned Ubuntu archive `nbt-cds-rpm-filelog-review.qt1UBW.tar.gz`
passed all five manifest hashes. Its host log matches the expected
lifecycle log. The file-specific checks were reproduced separately in the
Linux review workspace. The 5,236-byte ARM ELF32 relocatable object has six
BMW imports and eleven libc imports, all present in the saved vehicle
libraries. The inspected text relocations contain one call each for
initialization, subscription, initial get and finalization, and one each
for `open`, `write`, `close`, `snprintf` and `strlen`.

Archive SHA-256
`d64e3b63303e40de4246620144e98aff1f5fb4f3bbfdd80289949e9bd13e7347`.
Object SHA-256
`d2d4dcc18e7442d7e4a19f90f03342b8b3795fc36537c7eb6069930efe4d975d`.

The combined Linux managed-app fixture uses the reviewed file-log source.
It records a valid zero RPM observation while a second delivery is held
in flight. The owner closes the session and the log records exactly one
base finalizer return. Once the fixture releases the late callback, the
receipt count and log bytes remain unchanged. The fixture joins the handler
and clears the stub registration before destroying the app-owned session.
The run passed under AddressSanitizer and UndefinedBehaviorSanitizer.
This verifies the host composition. Managed execution, file permissions and
discovery and recovery on QNX are still open.
