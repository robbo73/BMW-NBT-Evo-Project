# MOST RPM host preparation: verified Ubuntu results — 1 December 2026

The owner ran the [frozen host preparation](2026-12-01-most-rpm-host-preparation.md)
on Ubuntu and uploaded its original review archive. Independent archive
inspection verifies the terminal report: **32 host tests passed, no skips**,
and all ten synthetic replay results equal the cloud results byte-for-byte.
This establishes reproducibility on Python 3.8.10 and Ubuntu GCC 9.4.0.

## Original archive verification

`nbt-most-rpm-host-review.qeax4upw.tar.gz`, 18048 bytes, SHA-256:

```text
2f503c83050ac51a4978de0535e301ccd39e8f485a2fe3d88254bf5281cdb57a
```

The archive contains sixteen ordinary files and one directory, with no links
or ELF files. All fifteen output-manifest hashes verify. Its source manifest
equals the frozen preparation manifest; all nine pinned source files are
byte-identical to that preparation. The test log contains 32 individual `ok`
results and a complete `Ran 32 tests in 0.149s` / `OK` conclusion, matching
the review JSON and pasted output. Environment and compiler reports agree.

The exact replay file SHA-256 is
`3c8d989a5d3a812f1905c78e1a4893301cc8beabbd7a0cd036f761958ea3323a`.
Its ten explicitly synthetic records match the cloud replay file exactly.
This inspection reads uploaded files as data; it does not execute uploaded
code or load a captured BMW library. The [derived audit](evidence/2026-12-01-most-rpm-host-ubuntu-audit.json)
records the hashes and scope. Original files remain outside Git.

## Meaning and next step

The owner host run is complete; no repeat is requested. The fixed request
policy, malformed/context response handling and desired lifecycle tests are
reproducible on the owner's existing host tools. No QNX executable, DSI ABI,
real callback queue/quiescence, OS watchdog or native RPM result is established.
The outer routine tunnel and synthetic receive metadata remain review gates.

Continue on Ubuntu for offline SDK/interface and standalone worker design
review, including bounded native calls, callback copying, stop/join ordering
and independent process containment. The host model itself explicitly refuses
QNX compilation and should not simply be cross-compiled as a worker. No BMW
connection, HMI/plugin activation or repeat dummy vehicle trial is requested.
Findings remain local for the requested end-of-day GitHub update.
