# CDS callback ownership: remaining checks answered, 4 December 2026

To Codex. This answers section 4 of the owner's
[callback ownership note](2026-12-04-cds-callback-ownership.md) and the
PluginApp vtable slot `+0x20` question. It is offline static review only:
nothing was built, loaded or run, the car was not contacted, and no protected
file was changed. Only addresses and symbol names appear here.

## Evidence base and levels

- **AppFramework, car build:** `libAppFramework.A.so`, 51,580 bytes, SHA-256
  `057618b81375564f5255308a3c59111dd1e9eb57e43e38b7a858bff04ab41ce5`, held
  privately on the VM outside Git.
- **AppFramework, donor build:** the VM's `~/milestone-7/rhmiapp/lib/` copy,
  SHA-256 `75aff211cfe29e904cdc8545bf8f4e9174c132dc0469e0a7ef84296391ada69f`.
  The analysis was done on this copy, then carried to the car build by the
  comparison below.
- **CoreFramework:** only the VM copy, SHA-256 `235d275f…`; no car copy has
  been compared.
- **HmiMain3D:** build `027cf939…`, from the owner's separate static analysis
  (recorded in the addendum to the owner's note; not repeated here, as
  HmiMain3D is not on this VM).
- Tools: `tools/static-analysis/armdis.py` and `compare_funcs.py` (files read
  as bytes only; LLVM 12 disassembly via ctypes).

Legend: **[P]** proven for the car build · **[P-VM]** proven on a VM copy
only · **[O]** owner-reported from HmiMain3D · **[U]** inference ·
**[?]** unknown.

Addresses are **car** addresses, with the donor address in brackets.

## Car comparison

`python3 -I tools/static-analysis/compare_funcs.py <donor> <car>`:

- 14 functions IDENTICAL, each at car = donor − `0x1c`;
- the PluginApp vtable IDENTICAL in all 43 words;
- `PluginApp::handleMessage` and the three `PluginAppHandler` destructors
  RELOCATED: each differs only in one literal holding the PC-relative offset
  to the GOT. Code moved by `0x1c`, the GOT by `0x20` (car `0xd358`, donor
  `0xd378`), so the offset shrinks by 4. In both builds it resolves to the
  GOT base, and the only slot each function indexes from it names the same
  symbol in both: `bmw::_basicStringInitData` (`+0xd0`) for `handleMessage`,
  the `PluginAppHandler` vtable (`+0xb4`) for the destructors.
- `RESULT: all identical apart from 4 function(s) with relocated literals
  only`; exit 0. Donor against itself: all IDENTICAL. The RELOCATED rule has
  19 synthetic tests.

The AppFramework findings below are therefore proven for the car build.

## Slot `+0x20`: asynchronous [P]

| Step | Car address (donor) | Behaviour |
| --- | --- | --- |
| PluginApp vtable, slot `+0x20` | vtable `0xd138` (`0xd158`), slot at `0xd160` (`0xd180`) | `PluginApp::post(Message const&)` (slot `+0x78` is `invokeCDSUpdate`) |
| `PluginApp::post` | `0x6074` (`0x6090`) | Adjusts `this` by +4 and tail-calls `PluginAppHandler::post` |
| `PluginAppHandler::post` | `0xa8c8` (`0xa8e4`) | Writes `Sys::now()` into the caller's message `+0x10`, tail-calls `enqueue` |
| `PluginAppHandler::enqueue` | `0xa6d8` (`0xa6f4`) | State gate, heap copy, append under the lock; notifies the dispatcher (virtual `+0x8`) only if the copy is the head. Never calls `handleMessage` |
| `PluginAppHandler::dispatch` | `0xa5f4` (`0xa610`) | On the dispatcher thread: lock, refuse state 2, dequeue, unlock; calls handler vtable `+0x10` (or the message's runnable) |
| handler vtable `+0x10` | slot `0xd1e0` (`0xd200`) → `0x6248` (`0x6264`) | Thunk (−4) to `PluginApp::handleMessage` `0x6250` (`0x626c`), whose `0x40000005` case calls slot `+0x78` |

## Check 1: enqueue after stop — answered [P]

- `start` (`0xa55c`) sets state `+0x2c` = 0; `stop(Runnable*)` (`0xa8f0`) sets 1
  under the lock and posts ID 1; `handleMessage` (`0xa4f4`) handles ID 1 under
  the lock: clears the message list, sets state 2, clears the scheduled bit.
- `enqueue` in state 2 returns before allocating: the message is **dropped**.
  State 1 admits only ID 1.
- `dispatch` re-checks state 2 under the lock and dequeues nothing.
- The note's `0xa770` is inside `enqueue`; the function starts at `0xa6d8`.
- **Residual race [P]:** `enqueue` reads the state **before** taking the lock.
  A message that passed the state-0 test just before stop can be appended after
  the clear and, as head, can notify the dispatcher. It is still never delivered
  (`dispatch` refuses state 2).
- **Lifetime question [?]:** `~PluginAppHandler` (deleting variant `0xa970`,
  `0xa98c`; D1 `0xa9d0` and D2 `0xaa28` also compared) runs only the
  message-list destructor and `AbstractHandler::~AbstractHandler` [P]. In
  the VM's CoreFramework (`0xf520`) that destructor only destroys its lock,
  with no `Dispatcher::removeHandler` call [P-VM; car CoreFramework not
  compared]. Whether anything else unregisters the handler before destruction
  is unknown, so whether a late notify can leave the dispatcher with a stale
  handler pointer is open. It does not affect delegate delivery.

## Check 2: connector slot 0 — answered [O + P]

- **[O]** The `CCarDataProviderEventHandler` implementation is HmiMain3D's
  `CLocalCommAdapter` (localpluginappconnector): secondary vtable `0x38e89c0`,
  slot 0 thunk `0x2440dac` → `0x2440db4`. It returns unless adapter flags
  `+0xe8` and `+0xe9` are set, builds `Message(0x40000005, Parcel{key, value})`
  and calls `mPluginApp` (`+0x58`) vtable `+0x20`. It never calls `+0x78`.
- **[P]** Slot `+0x20` is `PluginApp::post` → `enqueue` (above).
  AppFramework has no direct caller of `invokeCDSUpdate`; the only slot-`+0x78`
  call on the app is in `PluginApp::handleMessage`'s `0x40000005` case
  (`0x6494`, `0x64b0`).
- **[P-VM]** The VM's CoreFramework has no slot-`+0x78` calls.
- **Conclusion:** the RPM delegate runs only on the app's dispatcher thread,
  never inline on the marshal thread. This settles the addendum's remaining
  question about slot `+0x20`.
- **[U]** With the note's section 1, the provider's pending counter covers the
  connector call only up to the enqueue, not the later delegate run. The
  delegate's own end is bounded by the handler stop (note's step 3).

## Check 3: map locking — answered [P]

- No lock in `invokeCDSUpdate` (`0x57e8`, `0x5804`; 64 bytes) or
  `cdsRemovePropertyChangedEventHandler` (`0x587c`, `0x5898`; 84 bytes), nor in
  the map helpers `getAssocAt` (`0x85bc`, `0x85d8`), `removeKey` (`0x8864`,
  `0x8880`) or `removeAll` (`0x87e0`, `0x87fc`).
- Removal first calls the host object (`app+0x58`, virtual `+0xa0`), then
  `getAssocAt` and `removeKey`.
- `removeKey` destroys the key and recycles the node; when the count reaches 0
  it calls `removeAll`, which frees the bucket table and memory blocks. An
  RPM-only app has one key, so removal frees everything.
- `invokeCDSUpdate` calls through the delegate read from the node with no lock.
  Concurrent removal is therefore a **use-after-free**, not just a data race.
  This reinforces the note: never remove the delegate in `onFinalize`.

## Still open

1. Whether the handler is unregistered from the dispatcher before destruction.
2. The car's CoreFramework has not been compared with the VM copy; the
   `~AbstractHandler` and "no slot-`+0x78` calls" points rest on the VM copy.

Live CDS RPM delivery remains unverified.
