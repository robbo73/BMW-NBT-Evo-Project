# CDS callback ownership: remaining checks answered, 4 December 2026

To Codex. This answers section 4 of the owner's
[callback ownership note](2026-12-04-cds-callback-ownership.md) and the
PluginApp vtable slot `+0x20` question. It is offline static review only:
nothing was built, loaded or run, the car was not contacted, and no protected
file was changed. Only addresses and symbol names appear here.

## Evidence base and levels

- **AppFramework:** the VM's donor `libAppFramework.A.so`, SHA-256
  `75aff211cfe29e904cdc8545bf8f4e9174c132dc0469e0a7ef84296391ada69f`
  (`~/milestone-7/rhmiapp/lib/`). The car build
  `057618b81375564f5255308a3c59111dd1e9eb57e43e38b7a858bff04ab41ce5` is not yet
  on the VM. Addresses below are donor addresses; the car's are expected to be
  donor − `0x1c` (as in the 27 November audits).
- **CoreFramework:** the VM copy, SHA-256 `235d275f…`.
- **HmiMain3D:** build `027cf939…`, from the owner's separate static analysis
  (recorded in the addendum to the owner's note; not repeated here, as
  HmiMain3D is not on this VM).
- Disassembly: `tools/static-analysis/armdis.py` (LLVM 12 via ctypes; files read
  as bytes only).

Legend: **[P-VM]** proven on the donor build, pending the car comparison ·
**[O]** owner-reported from HmiMain3D · **[U]** inference · **[?]** unknown.

**Car comparison pending.** Every [P-VM] item holds for the car only once
`python3 -I tools/static-analysis/compare_funcs.py <donor> <car>` reports
`RESULT: all identical` (15 functions plus the PluginApp vtable).

## Slot `+0x20`: asynchronous [P-VM]

| Step | Address | Behaviour |
| --- | --- | --- |
| PluginApp vtable `0xd158`, slot `+0x20` (`0xd180`) | — | `PluginApp::post(Message const&)` (slot `+0x78` is `invokeCDSUpdate`) |
| `PluginApp::post` | `0x6090` | Adjusts `this` by +4 and tail-calls `PluginAppHandler::post` |
| `PluginAppHandler::post` | `0xa8e4` | Writes `Sys::now()` into the caller's message `+0x10`, tail-calls `enqueue` |
| `PluginAppHandler::enqueue` | `0xa6f4` | State gate, heap copy, append under the lock; notifies the dispatcher (virtual `+0x8`) only if the copy is the head. Never calls `handleMessage` |
| `PluginAppHandler::dispatch` | `0xa610` | On the dispatcher thread: lock, refuse state 2, dequeue, unlock; calls handler vtable `+0x10` (or the message's runnable) |
| handler vtable `+0x10` (`0xd200`) | `0x6264` | Thunk (−4) to `PluginApp::handleMessage` `0x626c`, whose `0x40000005` case calls slot `+0x78` |

## Check 1: enqueue after stop — answered [P-VM]

- `start` (`0xa578`) sets state `+0x2c` = 0; `stop(Runnable*)` (`0xa90c`) sets 1
  under the lock and posts ID 1; `handleMessage` (`0xa510`) handles ID 1 under
  the lock: clears the message list, sets state 2, clears the scheduled bit.
- `enqueue` in state 2 returns before allocating: the message is **dropped**.
  State 1 admits only ID 1.
- `dispatch` re-checks state 2 under the lock and dequeues nothing.
- The note's `0xa770` is inside `enqueue`, not its start (car start ≈ `0xa6d8`).
- **Residual race [P-VM]:** `enqueue` reads the state **before** taking the lock.
  A message that passed the state-0 test just before stop can be appended after
  the clear and, as head, can notify the dispatcher. It is still never delivered
  (`dispatch` refuses state 2).
- **Lifetime question [?]:** `~PluginAppHandler` (`0xa98c`) →
  `AbstractHandler::~AbstractHandler` (CoreFramework `0xf520`) destroys only its
  lock; no `Dispatcher::removeHandler` call. Whether anything else unregisters
  the handler before destruction is unknown, so whether a late notify can leave
  the dispatcher with a stale handler pointer is open. It does not affect
  delegate delivery.

## Check 2: connector slot 0 — answered [O + P-VM]

- **[O]** The `CCarDataProviderEventHandler` implementation is HmiMain3D's
  `CLocalCommAdapter` (localpluginappconnector): secondary vtable `0x38e89c0`,
  slot 0 thunk `0x2440dac` → `0x2440db4`. It returns unless adapter flags
  `+0xe8` and `+0xe9` are set, builds `Message(0x40000005, Parcel{key, value})`
  and calls `mPluginApp` (`+0x58`) vtable `+0x20`. It never calls `+0x78`.
- **[P-VM]** Slot `+0x20` is `PluginApp::post` → `enqueue` (above).
  AppFramework has no direct caller of `invokeCDSUpdate`; the only slot-`+0x78`
  call on the app is in `PluginApp::handleMessage`'s `0x40000005` case
  (`0x64b0`). CoreFramework has no slot-`+0x78` calls.
- **Conclusion:** the RPM delegate runs only on the app's dispatcher thread,
  never inline on the marshal thread. This settles the addendum's remaining
  question about slot `+0x20`. Pending the car comparison (AppFramework).
- **[U]** With the note's section 1, the provider's pending counter covers the
  connector call only up to the enqueue, not the later delegate run. The
  delegate's own end is bounded by the handler stop (note's step 3).

## Check 3: map locking — answered [P-VM]

- No lock in `invokeCDSUpdate` (`0x5804`, 64 bytes) or
  `cdsRemovePropertyChangedEventHandler` (`0x5898`, 84 bytes), nor in the map
  helpers `getAssocAt` (`0x85d8`), `removeKey` (`0x8880`) or `removeAll`
  (`0x87fc`).
- Removal first calls the host object (`app+0x58`, virtual `+0xa0`), then
  `getAssocAt` and `removeKey`.
- `removeKey` destroys the key and recycles the node; when the count reaches 0
  it calls `removeAll`, which frees the bucket table and memory blocks. An
  RPM-only app has one key, so removal frees everything.
- `invokeCDSUpdate` calls through the delegate read from the node with no lock.
  Concurrent removal is therefore a **use-after-free**, not just a data race.
  This reinforces the note: never remove the delegate in `onFinalize`.

## Still open

1. Car comparison of AppFramework `057618b8…` (`compare_funcs.py`; it now
   checks 15 functions and the PluginApp vtable, not the 12 the addendum names).
2. Whether the handler is unregistered from the dispatcher before destruction.

Live CDS RPM delivery remains unverified.
