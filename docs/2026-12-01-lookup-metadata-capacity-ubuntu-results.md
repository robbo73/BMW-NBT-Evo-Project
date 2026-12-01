# Verified metadata revision-2 Ubuntu build — 1 December 2026

The owner archive `nbt-lookup-metadata-review.h5DNOJ.tar.gz` is now verified
against the frozen capacity preparation and current source bytes. SHA-256
`1719469ecaa3035c455bd70021d1dc680f6e3110982f70684bd29f498bb5d87d`,
98013 bytes, 51 ordinary files and ten directories. No unexpected members,
links or unsafe paths. All 33 source pins and 50 output pins agree.

Original logs match source test names and the owner terminal report: 12
operation-policy cases (0.093s), 19 frame/context (0.046s), 46 metadata cases
(5.371s), all 77 passed with no skips. Python 3.8.10 and QNX ARM GCC 4.9.4.
The exact source preparation was built; no repeated owner build is needed.

The new executable is 21416 bytes, SHA-256
`28cdb11b7289749644e40be2fe165a759fecd6bef5c4602153d284e0fec8b50a`.
It is ELF32 little-endian ARM ET_EXEC, EABI flags 0x5000002, interpreter
`/usr/lib/ldqnx.so.2`, with only `libc.so.3` in NEEDED and no RPATH/RUNPATH,
TEXTREL or version requirement. All 58 strong import names are exported by
the captured car libc; the import set is identical to revision 1. The errno
COPY object is four bytes at 0x1047c8; two optional frame-registration weak
imports remain absent. Export-name coverage is not runtime ABI certification.

The linked policy now loads 0x808 (2056) and compares the unsigned context
capacity against it. The exact 56-byte received count, spare-capacity guard,
path offset 40, operation offset 48 and eight-byte tail are retained.
The SDK constant table has 27 words; its final four values are 8,84,92,8,
confirming the added IOV/context/resource layout assertions. Wrapper field
loads still use offsets 32,52,68,76, never unconfigured srcmsglen.

The callback has the same six call targets (identity/lstat, policies, memcpy,
reply), no stdout call, an unchanged 128-byte snapshot cap, and the 41-byte
ordinary-open profile. The wrapper shifted four bytes to 0x102f64 after the
new cap instruction. LINK reply status/IOV writes remain 0x80010000 and
context offsets 72/84/88. Both parent stat calls remain present. Preprocessing
confirms revision 2, native 15/25-second alarms, ten-second lease and one-second
absence bound. Test-only hooks and unsupported mode strings are absent.
No QNX shared library was loaded and no ARM code was executed by review.

The old failed native result remains REJECT. Revision-2 metadata forwarding,
emergency paths, HMI integration and live RPM remain unverified. A separate
[pinned Chromebook package](2026-12-01-lookup-metadata-r2-chromebook-package.md)
is prepared for RAM-copy/help checks before one dummy trial. GitHub remains
unchanged pending the owner's end-of-day update.

[Archive, source, tests and ELF audit](evidence/2026-12-01-lookup-metadata-capacity-ubuntu-audit.json)
