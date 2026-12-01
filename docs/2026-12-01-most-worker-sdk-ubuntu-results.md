# MOST worker public SDK: verified Ubuntu results — 1 December 2026

The owner completed the [compile-only SDK preparation](2026-12-01-most-worker-sdk-preparation.md).
Inspection of the uploaded original archive verifies the source/output hashes,
four successful compiler steps, **14 helper host tests with no skips**, four
ARM32 compile-time assertions, 22 public signatures and 39 emitted constants.
This closes the public SDK declaration check; it does not establish a native
worker, private DSI ABI or real runtime bounds.

## Integrity and compiler evidence

`nbt-most-worker-sdk-review.c4bbm_dz.tar.gz`, 43655 bytes, SHA-256:

```text
fa9f55199b8acfd4e919fe66f26c98bc955034fcce8f91ab9effa95b3c52bef9
```

The archive contains twenty ordinary files and one directory, no links or
ELF files. All nineteen output-manifest hashes verify. All six source files
and the source manifest equal the frozen preparation bytes. Test output
contains fourteen individual `ok` results and a complete `Ran 14 tests in
0.058s` / `OK` conclusion, matching the terminal output and review JSON.

Compiler: `arm-unknown-nto-qnx6.5.0eabi-gcc (GCC) 4.9.4`; host Python 3.8.10,
Linux x86_64. Captured macros identify QNX 650, little-endian ARM and four-byte
pointers. The four compiler stderr streams are genuinely empty. The recorded
commands use source read-only and container networking disabled, and request
only version, ARM assembly, preprocessing and macros. No object or executable
was linked or run. Uploaded source was inspected as data, not executed here.

## Header and assembly agreement

The emitted 88-byte signature table contains exactly the expected 22 function
names in order. Their initializers compiled with `-Wall -Wextra -Werror`.
Four basic ABI assertions survive preprocessing and compilation. All 39
named assembly values agree with the inspected headers/macros/layouts.
The three wrapper bodies agree with poll's count/timeout, fcntl's get/set
flags and the two sigevent member assignments.

Selected **SDK values**, which must not be substituted with Linux constants:

| Item | Captured QNX value/layout |
| --- | --- |
| `pthread_t`, `timer_t`, `pid_t`, pointer | 4 bytes each |
| `pthread_mutex_t` | 8 bytes |
| `timespec` | 8 bytes, nanoseconds at +4 |
| `sigevent` | 16 bytes, notify at +0, signal at +4 |
| `itimerspec` | 16 bytes, `it_value` at +0, followed by interval |
| `pollfd` | 8 bytes, events at +4, revents at +6 |
| `CLOCK_MONOTONIC` / `CLOCK_REALTIME` | 2 / 0 |
| `WNOHANG` / `SIGCHLD` | 0x40 / 18 |
| `O_NONBLOCK` / `FD_CLOEXEC` | 0x80 / 1 |
| `POLLIN`, `POLLHUP`, `POLLERR`, `POLLNVAL` | 5, 0x40, 0x20, 0x1000 |
| `RTLD_NOW` / `RTLD_LOCAL` | 2 / 0x200 |

The future implementation should use the target headers and member names,
not hard-code this table. These are compiler/SDK observations, not successful
native timer, pipe, polling or thread operations.

A separate static check of the previously captured car libc's PT_DYNAMIC
symbols finds all **24 names** used by this capture (the 22 table entries plus
poll and fcntl), with no missing required names. That narrows a name-coverage
question only: no relocation, loading, behavior or full future dependency
closure is inferred. The matching DSI broker still needs its explicit socket
provider as recorded by the earlier dependency audit.

## Next work and limits

No repeat of this SDK capture or the prior 32 protocol-model tests is needed.
Continue offline on Ubuntu with the standalone adapter's callback/queue and
process-containment implementation and host fault tests. Actual DSI event/
stream metadata and correlation, storage bounds, library family selection,
stop/join-before-free and native timing remain gates before any worker build
or vehicle-test package. The public header capture does not close those gates.

The worker remains unimplemented, live MOST RPM is unverified, and HMI/plugin
loading remains paused. No BMW connection is requested. Original SDK outputs
stay outside Git; the [derived audit](evidence/2026-12-01-most-worker-sdk-ubuntu-audit.json)
records hashes, all constants, signatures, name coverage and exclusions.
Findings remain local for the requested end-of-day GitHub update.
