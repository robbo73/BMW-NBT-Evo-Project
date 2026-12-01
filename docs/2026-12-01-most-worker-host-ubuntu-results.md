# Callback/containment host code: verified Ubuntu result — 1 December 2026

The owner completed the [Linux-only callback/containment preparation](2026-12-01-most-worker-host-preparation.md).
The uploaded original archive verifies **26 passing tests, no skips**, all
source/output hashes and three fixture results equal to the cloud bytes.
This establishes host reproducibility on Ubuntu GCC 9.4.0 and Python 3.8.10.
It does not establish QNX behavior or a live DSI worker.

## Original evidence verification

`nbt-most-worker-host-review.i2zazm80.tar.gz`, 21239 bytes, SHA-256:

```text
7d680d0de2bc25c0507fba1c7cd7b6394216fe43353d0181037478c2e07666ec
```

The archive contains eighteen ordinary files plus one directory, no links or
ELFs. All seventeen output-manifest entries verify. All eleven source files
and the source manifest equal the frozen preparation. The test log contains
26 individual `ok` results and a complete `Ran 26 tests in 3.599s` / `OK`
conclusion, matching the terminal output and review JSON. Compiler/environment
records agree. Uploaded files were read as data, not executed during this
inspection; no further host rerun is needed.

All three saved fixture records match the cloud fixture-results file exactly:

| Fixture | Process exit | Completed fixture | RPM | Child collected | Owned-child kill |
| --- | ---: | --- | ---: | --- | --- |
| good | 0 | true | 668, synthetic | true | false |
| queue-full | 1 | false | unavailable | true | false |
| stuck | 1 | false | unavailable | true | true |

The latter two nonzero exits are the expected failure outcomes. They do not
represent failed test assertions. Every record explicitly marks synthetic
packets, native_execution=false and live_RPM_verified=false. The synthetic
668 must not be presented as a measurement or native MOST response.

## What is now supported

The owner's Linux tools reproduce bounded callback copies, FIFO/full/trylock
failure, sticky atomic flags, concurrent copies or failure, actual producer
join before destruction, exact owned-child status handling, malformed result
rejection, stuck-child termination, output bounds, clock-failure refusal and
independent timer stop with a frozen clock. Parent-death tests observe orphan
stop through its lifetime pipe, not reaping by init or signalling an orphan.
These results require neither root/namespaces nor /proc access.

The unchanged fixed protocol model and its route/session/device values are
fixtures. No DSI library, QNX executable, network connection or BMW operation
is involved. Native callback lifetime, atomic lowering, private app/stream
bounds, real DSI event correlation, native timing and remote cleanup remain
unverified. HMI/plugin loading remains paused independently of this work.

Next is offline mapping of actual DSI callback/event/stream fields into the
tested queue/protocol boundary, followed by review of the native port and its
containment before any target build/test package. Stay on Ubuntu; no repeat
host tests or BMW connection is requested now. The [derived audit](evidence/2026-12-01-most-worker-host-ubuntu-audit.json)
retains hashes, source pins, exact fixture outcomes and scope. Raw review
files remain outside Git, and publication waits for the end-of-day request.
