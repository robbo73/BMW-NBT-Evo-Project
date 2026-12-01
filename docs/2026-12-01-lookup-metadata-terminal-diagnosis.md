# Metadata trial refusal — 1 December 2026

Owner terminal output reports the first metadata trial rejected with program
and SSH status 1, empty stderr, and STOP at metadata-control. The exact saved
archive is still requested; these are pasted observations, not yet an archive
verification. Capture folder: `nbt-metadata-run-e81mne8b`.

The recorded request has 56 copied bytes and receive capacity 2056, offset 0,
policy 7, captured 56 and clipped 0. The helper refused its first request:
accepted 0, opens 0, stats 0, refused 1, backing preserved. There is no
STAT_BEFORE/HELD or successful forwarding/expiry/cleanup result.

The source caps accepted capacity at 2048 and returns bounds code 7 before
parsing. It requests resource.msg_max_size=2048, but the reported context
capacity is 2056. Treating requested size as a maximum context capacity was
an incorrect assumption in this test. Why QNX reports eight additional bytes
requires SDK/runtime-source review; do not guess that all extra sizes are safe.

An offline reproduction compiled the unchanged pure C policy and replayed the
exact pasted 56 bytes in an allocated 2056-byte host buffer. With capacity
2056 it returns 7; changing only that argument to 2048 returns 0. This confirms
the immediate refusal condition and shows the captured header/path/stat-tail
otherwise match the existing policy. It does not prove native forwarding.
The stat tail is `04 01 08 00 00 00 00 00`; subtype 1, flags 2176 (0x880).

Preserve the rejected capture and fixtures; do not retry the unchanged binary
or reinterpret the failed gate as success. Next: verify the original archive,
review actual SDK context sizing, and add the observed-capacity regression
before preparing any corrected target build. No native source, binary, gate
or package was changed during this diagnosis; no GitHub update was pushed.

[Derived diagnosis](evidence/2026-12-01-lookup-metadata-terminal-diagnosis.json)

## Subsequent original-file verification

The [uploaded archive review](2026-12-01-lookup-metadata-vehicle-results.md) now verifies the original capture and reproduces REJECT. The captured libc allocation path explains 2056 with 27 instruction checks and two PLT bindings. The provisional limitations above describe the earlier terminal-only stage; native forwarding remains unverified.
