# CDS RPM callback ownership: offline review, 4 December 2026

This review is offline only. Nothing was built, loaded or run, the car was not contacted,
and no protected file was changed. It builds on Codex's
`2026-12-03-cds-handler-shutdown.md`, `-cds-candidate-lifecycle-review.md` and
`-cds-session-close.md` (repo `362cce3`). The new evidence comes from the owner's
`libhmiremoting.so` (SHA-256 `f5e0c7e78bc7054b96817064b7cd9cc6502e103759bab63a56a0320693aa1d37`).
The binary was disassembled read-only, on a copy with one bad symbol index repaired.

Legend: **[P]** proven from disassembly · **[C]** taken from Codex's 3 December
AppFramework/HmiMain3D findings · **[U]** inference · **[?]** unknown.

## 1. How an RPM value reaches the app, provider side [P]

| Step | Where | What it does |
| --- | --- | --- |
| a | `CCarDataProvider2::onPropertyValueChanged` `0x198344` | Takes the provider lock (`+0x28` mutex). Looks up the property's subscriber list; RPM is only delivered while a subscription exists. Calls `fireOnValueChanged` per handler. Releases the lock |
| b | `fireOnValueChanged` `0x1968c0` | Calls `CCarDataMainProvider` (provider `+0x4c`) virtual `+0x50`, which resolves by relocation to `handleValueChangedProperty` |
| c | `handleValueChangedProperty` `0x19c5e8` | **`incPendingRequests()` first.** Copies the payload, binds virtual slot `+0x54` (`_handleValueChangedProperty`; member pointer `{0x54, 1}`), and posts it with `CHmiMarshal<…MarshalEventR>::marshal` |
| d | `_handleValueChangedProperty` `0x19a5a8`, on the marshal thread | Calls the subscriber's handler, `CCarDataProviderEventHandler` vtable slot 0, **synchronously**. **Only then** calls `decPendingRequests()` |

Pending counter (`+0xbc`, under the `+0x28` lock) [P]:
- A 0→1 increment takes the session semaphore (`+0x34`); a decrement to 0 gives it back.
- `waitForPendingRequests` (`0x196c70`) takes and then gives that semaphore.

So `closeSession` → `waitForPendingRequests` **returns only after every delivery already
posted has finished its call into the app-side handler** [P]. That makes Codex's "the
counter covers marshalled work" exact: the count spans the handler call itself.

The provider never calls the app's RPM delegate directly. It calls the app-side
`CCarDataProviderEventHandler`, which per [C] is the connector that queues message
`0x40000005` to the app's `PluginAppHandler`. The delegate itself is invoked only by
`invokeCDSUpdate` on the app handler thread [C].

## 2. Full shutdown timeline (combining [P] and [C])

| # | Thread | Event | Can the RPM delegate still run? |
| --- | --- | --- | --- |
| 1 | stop caller | `PluginApp::stop` → finalize → **custom `onFinalize`** [C] | **Yes.** The handler is still live; a queued `0x40000005` can be dispatched concurrently |
| 2 | stop caller | `PluginAppHandler::stop` posts stop msg (ID 1) [C] | Yes, until the stop msg is handled |
| 3 | app handler | Handles ID 1: clears pending messages, state 2, no reschedule [C] | **No.** A running delegate has already returned, because the stop msg is handled on the same handler after it |
| 4 | stop caller | Semaphore wait returns; connector virtual `+0xc` [C] → provider `closeSession` → `unbindAll` + `waitForPendingRequests` [P] | No. Any provider delivery in this window only reaches the connector, which can only enqueue to a stopped handler [C/U] |
| 5 | manager | `deactivate`/`stop` slots, descriptor destroy: clears CDS map `app+0x128`, destroys handler [C] | No |
| 6 | manager | Library release [C] | No |

**The stop caller can't be the app handler's own thread** [U, strong]. Step 2 waits for
the handler to process its stop message, so on the same thread it would deadlock. Step 1
therefore runs **concurrently** with the app handler.

## 3. Answer to the ownership question

- **The callback target must stay valid until step 3** (stop acknowledged), not merely
  until `onFinalize` returns.
- An object owned by the app instance and destroyed in its destructor (step 5) meets that
  with margin. The code stays mapped until step 6.
- A target freed in `onFinalize` does not.

**Don't remove the delegate in `onFinalize`.** Removal (`0x587c` [C]) erases a key from
the `std::map` at `app+0x128` on the stop caller's thread. Meanwhile `invokeCDSUpdate` may
be searching that same map on the handler thread. No lock is evidenced on either side
[C, no lock found], so that's a data race on the map itself, not just a late callback.
Step 5's destruction already clears the map after the handler has stopped [C].

### Recommended pattern for the RPM-only build [U: design, from the above]

1. **Callback target:** a member of the app object (or a static in the app library),
   never freed before the app's destructor.
2. **`onFinalize`:** only set an atomic `closing` flag. It must not free anything the
   callback reads, must not edit the delegate map, and must not call
   `cdsRemovePropertyChangedEventHandler`.
3. **Callback:** check `closing` first and return without side effects if set. It must
   not use the global app pointer that the existing finalizer clears.
4. **Cancelling while the app stays open** (if ever needed): post a runnable to the
   app's own handler and remove the delegate there. That serialises it with
   `invokeCDSUpdate`.
5. **Session cleanup:** leave it to the stock path (step 4). `closeSession` already
   unbinds and waits for in-flight deliveries [P].

This avoids every ordering question that still needs evidence. The callback runs only on
the handler thread, the target outlives the last possible call, and the code outlives the
target.

## 4. Remaining checks (all offline, need `libAppFramework.A.so` `057618b8…`)

1. **Enqueue after stop:** in `PluginAppHandler::enqueue` (`0xa770` [C]), does a message
   arriving in state 2 get dropped, or queued and never dispatched? Either way it isn't
   delivered, but confirm there's no path that reschedules a stopped handler.
2. **The connector's `CCarDataProviderEventHandler` slot 0:** confirm it only enqueues
   `0x40000005` and never calls the delegate inline on the marshal thread. This is the one
   path that would break "delegate only on handler thread".
3. **Map locking:** confirm there's no lock in `invokeCDSUpdate` (`0x57e8`) or removal
   (`0x587c`). This only matters if anyone still wants removal outside the handler thread.

Not needed for the pattern above: the timing of the base finalizer, or any car test.

## Addendum (same day): results of the three checks

Checks 1 and 3 were run by Claude Code on the Ubuntu VM against a **non-car** copy of
`libAppFramework.A.so` (`75aff211…`). Its addresses sit `0x1c` above the car build's.
These results hold for the car build only once `compare_funcs.py` reports all 12
functions IDENTICAL against `057618b8…`.

1. **Enqueue after stop** [P on the VM copy]:
   - State 2 drops every message, and `dispatch` refuses state 2.
   - **New hazard:** `enqueue` reads the state *before* taking the lock. A message that
     passes the check just before stop can be appended after the list was cleared, and
     can reschedule the stopped handler with the dispatcher.
   - `dispatch` still refuses it, so the **delegate is never called**.
   - But `~PluginAppHandler`/`~AbstractHandler` don't call `Dispatcher::removeHandler`.
     Whether a late reschedule can leave the dispatcher holding a destroyed handler is [?].
   - This is stock behaviour affecting every app. A high-rate subscription like RPM makes
     a delivery inside that window more likely. **For Codex to assess.**
2. **Connector** [P, HmiMain3D `027cf939…`]: my earlier note was wrong to say this needs
   AppFramework. The `CCarDataProviderEventHandler` implementation is HmiMain3D's
   `CLocalCommAdapter` (`localpluginappconnector`; typeinfo `0x38e89c8`; base at `+0x104`;
   secondary vtable `0x38e89c0`, slot 0 thunk `0x2440dac` → `0x2440db4`). It:
   - returns unless two adapter flags (`+0xe8`, `+0xe9`) are set;
   - asserts `mPluginApp` (`+0x58`) is non-null;
   - builds `Parcel{key, value}` and `Message(0x40000005, parcel)`;
   - calls **`mPluginApp` vtable `+0x20`**.

   It never calls the delegate or app slot `+0x78` inline. **Remaining [?]:** confirm in
   AppFramework that PluginApp vtable `+0x20` is an asynchronous post (handler `enqueue`),
   not a synchronous `handleMessage`. If it were synchronous, the delegate would run on the
   provider's marshal thread.
3. **Map locking** [P on the VM copy]: there are no locks on either path, and removal
   **frees** the entry. With one key, `removeAll` frees the whole table. A concurrent
   lookup is a **use-after-free**, not just a data race. That strengthens rule 2 of the
   pattern. Removal also calls a host-object method first (`app+0x58` virtual `+0xa0`).

## Boundaries

Static review only. Live CDS RPM delivery on the M140i remains unverified. The owner's
binaries stay private. Only addresses and symbol names appear here.

## Correction (5 December 2026)

The addendum's check 1 above says a late enqueue "can reschedule the stopped
handler with the dispatcher". That is wrong; the original text is left
unchanged for the record.

`enqueue` asks the dispatcher to schedule the handler only when the handler's
may-be-scheduled bit is set. The dispatcher clears that bit, and unlinks the
handler, before it runs the stop message. It does not set the bit again,
because the stop dispatch returns 0. So after the stop message is handled, a
late enqueue can append a message but cannot reschedule the handler, and the
dispatcher holds no reference to it.

This is proven on the car `libAppFramework.A.so` (`057618b8…`) and
`libCoreFramework.A.so` (`7c6ad2a7…`). See the
[CoreFramework and dispatcher-lifetime note](2026-12-05-coreframework-dispatcher-lifetime.md).
The remaining open point is destruction without a dispatched stop.
