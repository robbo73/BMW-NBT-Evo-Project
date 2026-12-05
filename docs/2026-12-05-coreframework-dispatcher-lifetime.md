# CoreFramework comparison and dispatcher lifetime — 5 December 2026

To Codex. This closes the open dispatcher-lifetime question from the
[4 December remaining checks](2026-12-04-cds-remaining-checks.md) for the
ordinary stop path, and corrects one item there. It agrees with the
dispatcher section of Codex's
[lifetime and build review](2026-12-04-cds-lifetime-and-build-review.md),
reached independently from the car files.

This was offline static review only: both files were read as bytes; nothing
was loaded, run or sent to the car, and no protected file was changed. Only
addresses and symbol names appear here.

Legend: **[P]** proven from the car files · **[I]** inference · **[?]** open.
Addresses are car addresses unless marked.

## Inputs

| File | Path (outside Git) | Bytes | SHA-256 |
| --- | --- | --- | --- |
| Car `libCoreFramework.A.so` | `~/libCoreFramework.A.so` | 95,400 | `7c6ad2a7134adf8385435487301c88a192a0e8e3bf1bf5ae5c858eb4f92d8202` |
| Donor `libCoreFramework.A.so` | `~/milestone-7/rhmiapp/lib/` | 95,456 | `235d275fbf7eeebaa955641202f971c260be2e49d9addda1227f5eb0316a2156` |
| Car `libAppFramework.A.so` | `~/libAppFramework.A.so` | 51,580 | `057618b81375564f5255308a3c59111dd1e9eb57e43e38b7a858bff04ab41ce5` |

## CoreFramework comparison [P]

`python3 -I tools/static-analysis/compare_funcs.py --set core <donor> <car>`
compares every `AbstractHandler`, `Dispatcher`, `IDispatcher` and `Looper`
function (38) and those four vtables. Car = donor − `0x20` throughout.

| Result | Functions |
| --- | --- |
| IDENTICAL | `Dispatcher::removeHandler` (`0xf658`), `scheduleHandler` (`0xfa34`), `insertHandler` (`0xf6c0`), `dispatch(Looper&)` (`0xfa98`), `reschedule`, `calcNextExecTime`, `containsHandler`, `containsLooper`, `shutdown` (`0xf874`), `getNextTimeout`, `unsafePopLooper`, `pushLooper`, `removeLooper`; `AbstractHandler::schedule` (`0xf4c8`), `unschedule` (`0xf498`), `reschedule` (`0xf448`); `Looper::signal`, `getNextLooper`, `setNextLooper` |
| RELOCATED | `AbstractHandler` destructors (D0/D1/D2, D1 at `0xf500`) and constructors; `Dispatcher` destructors; `IDispatcher` destructors; `Looper` destructors. Each differs only in its GOT-base literal, and every GOT slot it indexes names the same symbol in both builds |
| DIFFERENT (tool) | `Dispatcher` constructors (2), `Dispatcher::popLooper`, `Looper::run` (`0x120a8`), `Looper` constructors (2) |
| Vtables | `AbstractHandler`, `Dispatcher`, `IDispatcher`, `Looper`: all IDENTICAL |

**These six were resolved by hand, not by the tool.** The tool reports them
as DIFFERENT, and its rule is unchanged. They differ only in literals that its
strict rule does not cover. The manual check [P] found:

- No instruction word differs in any of the six; every differing word is a
  literal.
- 17 literals are GOT-relative string offsets: the string's address is the
  function's GOT-base register plus the literal. Each use was confirmed as an
  `ADD` of the loaded literal to that register (`r5`, or `r6` where `r6` is a
  copy of `r5` or holds the GOT base). In `Looper::run` `+0x2ac`, the literal
  is first saved to the stack and reloaded.
- 4 literals are GOT-base offsets. Their `ADD …, PC` comes five instructions
  after the load, one past the tool's window. They reach each build's own GOT
  start: car `0x17350`, donor `0x17388`.

Literals compared, so they can be re-checked. Columns: the word's offset in
the function; the address it resolves to (car, then donor); the text found
there in the car build; whether the donor text matches.

| Function (car address) | Word | Car → | Donor → | Car text | Donor text |
| --- | --- | --- | --- | --- | --- |
| `Dispatcher::Dispatcher` C1 (`0x100dc`) | `+0x178` | `0x17350` | `0x17388` | GOT base (ADD PC at `+0x18`) | GOT base |
| | `+0x184` | `0x13558` | `0x13580` | `popLooper` | same |
| | `+0x188` | `0x13585` | `0x135ad` | `looper != NULL` | same |
| | `+0x18c` | `0x13594` | `0x135bc` | `../../../../../../../framework/lib/rhmicoreframework/Versions/A/src/Dispatcher/Dispatcher.cpp` | **differs:** `…/../src/framework/lib/rhmicoreframework/…/Dispatcher.cpp` |
| `Dispatcher::Dispatcher` C2 (`0x10270`) | `+0x178` | `0x17350` | `0x17388` | GOT base (ADD PC at `+0x18`) | GOT base |
| | `+0x184` | `0x13558` | `0x13580` | `popLooper` | same |
| | `+0x188` | `0x13585` | `0x135ad` | `looper != NULL` | same |
| | `+0x18c` | `0x13594` | `0x135bc` | `…/framework/lib/rhmicoreframework/Versions/A/src/Dispatcher/Dispatcher.cpp` | **differs:** `…/src/framework/…` |
| `Dispatcher::popLooper` (`0xff4c`) | `+0x184` | `0x13584` | `0x135ac` | `nlooper != NULL` | same |
| | `+0x188` | `0x13594` | `0x135bc` | `…/framework/lib/rhmicoreframework/Versions/A/src/Dispatcher/Dispatcher.cpp` | **differs:** `…/src/framework/…` |
| | `+0x18c` | `0x13558` | `0x13580` | `popLooper` | same |
| `Looper::run` (`0x120a8`) | `+0x2ac` | `0x136c4` | `0x136f4` | `mNumSignals > 0` | same |
| | `+0x2b4` | `0x13644` | `0x13670` | `false` | same |
| | `+0x2b8` | `0x136d4` | `0x13704` | `../../../../../../../framework/lib/rhmicoreframework/Versions/A/src/Dispatcher/POSIX/Looper.cpp` | **differs:** `…/../src/framework/lib/rhmicoreframework/…/POSIX/Looper.cpp` |
| | `+0x2bc` | `0x136b0` | `0x136e0` | `run` | same |
| | `+0x2c0` | `0x13759` | `0x1378d` | `Error in pthread_cond_timedwait: %s` | same |
| | `+0x2c8` | `0x13734` | `0x13768` | `mNumSignals not > 0 with timeout %ld` | same |
| `Looper::Looper` C1 (`0x12548`) | `+0x0d0` | `0x17350` | `0x17388` | GOT base (ADD PC at `+0x1c`) | GOT base |
| | `+0x0d4` | `0x1377d` | `0x137b1` | `bmw::Looper` | same |
| `Looper::Looper` C2 (`0x12624`) | `+0x0d0` | `0x17350` | `0x17388` | GOT base (ADD PC at `+0x1c`) | GOT base |
| | `+0x0d4` | `0x1377d` | `0x137b1` | `bmw::Looper` | same |

The only text difference is the assertion source path: the donor has an
extra `src/` component before `framework/`. This points to a different
build tree [I], and it changes only the message text, not code.

## Slot `+0x78` in CoreFramework [P]

The car CoreFramework contains no load from `[reg, #0x78]`, so it cannot call
through slot `+0x78`. The donor copy is the same.

The same scan of the car AppFramework finds four such calls:

- `0x6494` in `PluginApp::handleMessage`: through the app's own vtable;
- `setProperty`, `validateComponent` and `invalidateComponent`: each through
  the host object at `app+0x58`, not the app.

So the 4 December statement stands: the only call through the app's slot
`+0x78` is in `handleMessage`'s `0x40000005` case.

## Who calls `Dispatcher::removeHandler` [P]

- **CoreFramework:** one call, at `0xfa60` inside `Dispatcher::scheduleHandler`.
  That function removes and then re-inserts the handler to re-sort the
  runnable list, so it is not a teardown step.
- **AppFramework:** no import of, call to or relocation for it. Its
  `PluginApp::removeHandler` overloads are unrelated per-event handler
  functions.
- **Not a virtual function:** `IDispatcher`'s only non-destructor slot is
  `scheduleHandler`. That slot is the dispatcher virtual `+0x8` that
  `enqueue` calls.
- **Destructors:** `~PluginAppHandler` calls only the message-list destructor
  and `~AbstractHandler`, and `~AbstractHandler` (`0xf500`) only resets the
  vtable and destroys the lock.

**Nothing explicitly unregisters a `PluginAppHandler` from the dispatcher**:
not `PluginApp::stop`, not the handler's stop path, and not its destructors.

## What the dispatcher does instead [P]

The handler flags word is at `+0x10`, guarded by the handler lock at `+0x14`:

- **bit 0 = may be scheduled.** It is set to 1 by the constructor (`0xf5e0`)
  and set again by `AbstractHandler::reschedule` (`0xf468`). It is cleared
  by `AbstractHandler::unschedule`. AppFramework never sets it: a scan of
  both car libraries finds no other `ORR #1` stored to `+0x10` or `+0x14`.
- **bit 1 = schedule requested.** `enqueue` and `dispatch` set it;
  `PluginAppHandler::handleMessage` (stop) and `AbstractHandler::schedule`
  clear it.

In `Dispatcher::dispatch(Looper&)` (`0xfa98`), under the dispatcher lock:

1. It takes the due head of the runnable list and unlinks it inline
   (`0xfb04–0xfb20`).
2. It clears bit 0 with `unschedule` (`0xfb24`, under the handler lock).
3. It unlocks and calls the handler's `dispatch` (handler vtable `+0xc`).
4. Only if that returns non-zero does it call `AbstractHandler::reschedule`
   (`0xfb50–0xfb5c`). That sets bit 0 again and, if bit 1 is set, calls
   `scheduleHandler`.
5. It then loops from the list head. It does not use the handler pointer
   again.

`PluginAppHandler::dispatch` (`0xa5f4`) returns 0 when:

- it finds state 2;
- the message it processed was ID 1, the stop message (`0xa688–0xa694`).

It runs that message's done callback, the stop acknowledgement, at `0xa6bc`.
From there to its return it touches only registers, not handler memory.

`PluginAppHandler::enqueue` (`0xa6d8`) appends under the handler lock. It
calls `scheduleHandler` only when the new message is the head **and**
`(flags & 3) == 1`, that is, the handler may be scheduled and no request is
outstanding (`0xa770–0xa788`). It sets bit 1 either way.

## Answer: ordinary stop path

**[P] After the stop message has been dispatched, the dispatcher does not
hold the handler, and a late enqueue cannot put it back.**

- The dispatcher unlinked the handler before running the stop message.
- It cleared bit 0 under the handler lock.
- The stop dispatch returned 0, so `reschedule` was not called.
- Nothing else sets bit 0 again.
- A late `enqueue` arriving after that point:
  - may append to the cleared list;
  - can only set bit 1;
  - fails the `(flags & 3) == 1` test, so it makes no `scheduleHandler` call.
- A late enqueue arriving before the stop message is dispatched is not the
  list head (the stop message is queued), so it makes no call either. Any
  such message is cleared by the stop handling.
- After the stop acknowledgement, the dispatcher thread touches no handler
  memory.

**Correction to 4 December:** the "residual race" item there said a late
enqueue "can notify the dispatcher". That was wrong. It omitted the bit-0
eligibility test. The rest of that item stands: `enqueue` reads the state
before taking the lock, and `dispatch` refuses state 2.

## Inferences and open points

- **[I] Teardown without a dispatched stop.** If a handler were destroyed
  while still in the runnable list, the dispatcher would keep a dangling
  pointer, because nothing removes it. Examples: stop never posted, its
  acknowledgement not awaited, or an exception path.
  - Safety therefore rests on the manager waiting for the stop
    acknowledgement before destruction. Codex's
    [handler shutdown review](2026-12-03-cds-handler-shutdown.md) supplies
    that order for the ordinary path.
  - Whether that wait is unconditional, or can time out, is **[?]**.
- **[I] A late message left in the list is freed with the handler**, by the
  message-list destructor. It is never delivered.
- **[?] Restart of the same handler object.** `PluginAppHandler::start`
  (`0xa55c`) resets the state word only, not bit 0. Whether a stopped handler
  is ever restarted, rather than the app being recreated, is not established.
  Nothing here depends on it.
- The earlier head-unit restarts are not explained by this path.

Live CDS RPM delivery remains unverified.
