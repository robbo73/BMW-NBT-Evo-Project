# When the stock app manager waits for a CDS callback

On the ordinary managed stop path, a CDS delegate already executing synchronously on the app's own handler returns before that handler can acknowledge stop. The manager reaches the app descriptor's destroy function and releases its library reference later. The app's finalization hook runs **before** the wait. A caller that removes the RPM delegate from that hook still needs to establish how removal is ordered against an ongoing delegate lookup.

| Step | Evidence in the saved vehicle binaries |
| --- | --- |
| Deliver one app message | CoreFramework's `Dispatcher::dispatch` removes the handler from its queue and calls `unschedule` before invoking the handler. This clears bit 0 of the handler's scheduling flags under its lock. AppFramework's `PluginAppHandler::enqueue` can set bit 1 for new work, but only schedules from the prior low-bit state 1. CoreFramework restores bit 0 in `AbstractHandler::reschedule` after the handler returns. Other handlers can run during this interval. |
| Deliver RPM | The stock CDS message route calls `invokeCDSUpdate`, looks up the delegate and calls its stub synchronously. Another message enqueued for that handler during this call must wait for the handler to become schedulable again. |
| Stop the app | On the stock stop path for app states 1–3, finalization precedes posting the stop message and waiting on the app semaphore. The handler clears queued work when it handles stop. Its completion runnable signals the waiter. The stop message returns false from dispatch, which skips rescheduling this handler. Queued RPM messages can therefore be discarded, even though an earlier running callback had time to finish. |
| Destroy and release | The manager calls deactivate and stop through the app's stock vtable slots. On the descriptor-owned path it then calls the descriptor's destroy function, followed by library release if loaded. During manager destruction the shared dispatcher's thread joins come **after** record cleanup. The per-app ordering comes from the stop message. |

The Ubuntu integration fixture explicitly calls `detach()` from a serialized caller. The native implementation still needs an owner for that operation. Neither the ordering above nor the provider's pending-request count establishes that the finalization thread can erase the delegate map entry while the app handler is looking it up. The finding covers the stock handler route and ordinary stop. Direct callbacks, work handed to another thread, and early returns from stop require their own lifetime evidence. Library release establishes the ordering of the loader call only.

## Shutdown while waiting for the first RPM

A Linux host check used the pinned integration source and a silent CDS stub.
Initialization, subscription and initial get ran once. With both requests
still unanswered, the fixture's `Lifecycle::finalize()` returned false and
skipped the base finalizer. Calling `detach()` once allowed finalization to
proceed. A second detach was refused. This reproduces a limitation of the
fixture's caller contract. Native delivery and shutdown were outside this test.

For an app-lifetime RPM subscription, the next Ubuntu test should allow the
finalizer to run once while the initial get is pending. Model stock handler
stop and session close separately so the finalizer can return without
waiting for RPM or editing the delegate map. For an explicit cancellation
while the app stays open, exercise removal as a separate message on the same
handler and check delivery after removal. Neither case requires an engine
sample to finish.

A follow-up Linux prototype used the existing dashboard preview's `RpmLatch`
as the callback target and closed it before calling the base finalizer. The
original fixture first reproduced its expected log. Four separate prototype
runs covered silence, a valid 600 RPM receipt before close, a receipt during
the base finalizer and a receipt after it returned. Each called the base
finalizer once across two attempts. The pre-close receipt advanced the sample
sequence once. Closing cleared its visible value. Both late receipts left
the sequence unchanged. The host delivered these callbacks synchronously and
kept the latch alive until after the checks. Actual QNX handler stop, connector
close and destruction require separate evidence.

## Evidence locations

| Saved image | SHA-256 | Selected locations |
| --- | --- | --- |
| HmiMain3D | `027cf939eb503cb55048fba575b4155d28acfaec62020d40d6ea1caa3204b8cf` | Per-record cleanup at `0x243843c`, app stop call at `0x243a550`, descriptor destroy at `0x243ac20`, library release at `0x243afe8`, dispatcher shutdown at `0x2438cd0` |
| libAppFramework.A.so | `057618b81375564f5255308a3c59111dd1e9eb57e43e38b7a858bff04ab41ce5` | Stock stop vtable relocation at `0xd14c`, delegate call at `0x581c`, handler stop and semaphore wait at `0x6740` and `0x6748`, handler dispatch at `0xa5f4`, enqueue scheduling decision at `0xa770` |
| libCoreFramework.A.so | `7c6ad2a7134adf8385435487301c88a192a0e8e3bf1bf5ae5c858eb4f92d8202` | Handler flag transitions at `0xf448` and `0xf498`, dispatch and conditional rescheduling at `0xfb24–0xfb5c`, shutdown join at `0xf8d8` |

The [session-close review](2026-12-03-cds-session-close.md) covers the separate provider-side wait. The [stop-order review](2026-12-03-cds-candidate-lifecycle-review.md) identifies the completion runnable. All results here come from offline inspection.
