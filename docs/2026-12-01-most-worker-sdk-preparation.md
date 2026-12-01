# MOST worker SDK/interface preparation — 1 December 2026

Following the [verified owner host model run](2026-12-01-most-rpm-host-ubuntu-results.md),
the next Ubuntu package captures public QNX C interfaces and a proposed
standalone-worker ownership boundary. It is not a worker or vehicle package.
Source is in [tools/most-worker-sdk](../tools/most-worker-sdk/README.md).

## Capture and limits

The C translation unit has no main or private DSI declarations. It checks
22 public function-pointer signatures and four basic ARM32 ABI assertions,
and emits 39 named sizes/offsets/constants. Three wrappers capture poll,
nonblocking fcntl and sigevent member access. Threads/trylock, clocks/timers,
pipe I/O, child ownership and loader declarations support future design work.

The helper invokes the owner's existing QNX GCC Docker image with source
read-only and container networking disabled. Commands are version capture,
assembly, preprocessing and macros only. There is no object/link step, target
execution, library load, BMW connection or milestone-7 modification. The
generated review includes source pins, compiler/environment information,
compile plan, stderr and textual SDK outputs; it refuses ELF review files.

All **14 capture-helper host tests** pass with no skips, including from a
fresh packaged extraction. Tests verify source integrity, compile-only command
boundaries and output/archive rejection. Synthetic SDK text in those tests
exercises the helper; it is not actual QNX evidence. Actual SDK compilation
is **pending the owner's Ubuntu run**. No complete native build is claimed.

The [design](../tools/most-worker-sdk/DESIGN.md) proposes an owning launcher,
bounded callback copies, a serialized request owner, process containment and
join-before-free. It explicitly leaves private DSI storage/event semantics,
actual receive correlation, native deadlines/quiescence and remote cleanup
open. A compiler declaration does not prove any of these runtime properties.
The earlier fixed host model cannot simply be cross-compiled into a worker.
HMI/plugin loading remains paused independently of this diagnostic path.

## Frozen owner delivery

Archive `nbt-most-worker-sdk-prep.tar.gz`, **11312 bytes**, SHA-256:

```text
0396db7a65c50d39c8010add51338b7354efa0c5dd3605fea8dcc452746ced7e
```

Seven ordinary files plus one directory, no links or ELFs. All six source
pins and fresh-extraction bytes verify. The [derived audit](evidence/2026-12-01-most-worker-sdk-preparation-audit.json)
records delivery and scope. Run `python3 -B review_sdk.py` from the extracted
folder on Ubuntu; upload the unique review archive it prints. Stop and share
the preserved compile error if the actual SDK rejects an interface. No car
connection or repeat of the previous 32 host tests is requested.

These findings remain local for the requested end-of-day GitHub update.

## Subsequent owner result

The [uploaded original Ubuntu SDK capture](2026-12-01-most-worker-sdk-ubuntu-results.md)
now verifies all source/output pins, all fourteen helper tests, successful
QNX GCC 4.9.4 compilation and the emitted signatures/constants. The pending
statements above describe the original handoff. No repeat capture is needed;
private DSI ABI and runtime boundaries remain unresolved.
