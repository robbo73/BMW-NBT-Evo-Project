# Dummy metadata trial: owner Ubuntu build review — 30 November 2026

The corrected owner build passes integrity, saved host-test and ARM ELF
inspection. All 71 host tests passed without skips. The native executable
links only libc.so.3; all 58 strong undefined import names are covered by
the captured car libc. The host stat-hook correction is absent from target
code. No repeat Ubuntu build is needed for this version.

## Exact artifacts

Archive `nbt-lookup-metadata-review.fziOyY.tar.gz`, 77822 bytes, SHA-256:

```text
e050ad0ff9705ad528c30bb52482158eb6501efc0c638b5dc570836a0122b3a3
```

It contains exactly 48 ordinary files and ten directories, no links or
unexpected members. All 33 source pins and 47 output hashes match. Sources
and metadata equal the corrected frozen preparation; tool sources also
match the local repository. Test names match the pinned source files.

The new `nbt_lookup_metadata_trial` executable is 21396 bytes, SHA-256:

```text
1f47372a6544f905997e39b015cf504c05bb87b5d271c4c528ba05ec4c4fd6e6
```

| Owner check | Result |
| --- | --- |
| Operation policy | 12 passed, no skips, 0.033 seconds |
| Frame/context policy | 17 passed, no skips, 0.044 seconds |
| Metadata integration/reply/gate | 42 passed, no skips, 5.361 seconds |
| Python / compiler | 3.8.10 / QNX ARM GCC 4.9.4 |
| ELF | 32-bit little-endian ARM EXEC, flags 0x5000002 |
| Interpreter | /usr/lib/ldqnx.so.2 |
| NEEDED | libc.so.3 only |
| RPATH/RUNPATH/TEXTREL/version requirements | None |

The archive contains saved build/test evidence; this review did not
independently observe or repeat the VM build. No uploaded executable or
QNX library was executed or loaded. The original ELF and SDK-derived
outputs remain outside Git. The [derived audit](evidence/2026-11-30-lookup-metadata-ubuntu-audit.json)
records artifact hashes and checks for the end-of-day update.

## Imports and compiled behavior

The captured libc is 490310 bytes, SHA-256
`7d1199d75bd1187dc3e1842fa89320e9eb82d7215ccf4ce251edcf033cf46baf`.
All 58 strong import names have visible defined exports. The sole added
strong import versus the proven ordinary-open executable is stat, whose
captured export is at 0x19d7c. The errno COPY relocation is checked
separately: target and provider are both four-byte objects. The two weak
frame-info references remain optional and absent from that captured libc.
Named coverage does not establish full ABI, startup, IPC or signal behavior.

Linked ARM checks confirm:

- The callback calls only the open extractor, stat SDK wrapper, backing
  lstat/identity checks, bounded memcpy and SDK reply wrapper. It does no
  stdout call and has no srcmsglen dependency.
- The ordinary-open size check is 41 bytes. The first-frame snapshot is
  capped at 128 bytes. Source pins retain printing only after detachment.
- The stat parser selects the 56-byte candidate frame, path at +40 and
  eight-byte operation at +48. Its linked 23-word SDK table matches the
  separately reviewed layout/constants, including context +32/+52/+68/+76.
- The reply stores status 0x80010000 at context +72 and IOV base/length at
  +84/+88, returning -1 without a call.
- The parent has two direct stat calls for pre-expiry identity control and
  post-expiry refusal. Native preprocessing selects alarms 25/15 seconds,
  lease 10000 ms and absence observation 1000 ms.
- Host shim/fault/forwarding symbols, environment markers, host-standin
  and unsupported forced-death mode strings are absent from the ELF.
  The preprocessed native source also contains no host stat shim.

## Next scope and limits

The failed original owner attempt is superseded by this completed corrected
build. Its two host fault-injection cases and the forced-forwarding
regression now pass in the saved owner log; no tests were bypassed. The
[host correction](2026-11-30-lookup-metadata-host-fix.md) changed no native
C/header inputs, parser or policy.

The next preparation is a pinned Chromebook RAM-copy/help check and exact
capture for this separate normal-expiry metadata trial. No vehicle
execution/capture package is supplied by this build review. The old working
ordinary-open executable remains unchanged and has its own prior result.

Actual native stat framing/forwarding, metadata identity and new-lookup
refusal still need the controlled dummy vehicle run. No success follows
from synthetic gate records or an ELF/import check. Directory enumeration,
HMI scan/recovery, forced-death/emergency behavior, real XML/resource
admission, custom-library stability and live CDS/RPM remain unverified.
Milestone-7 and hidden candidates are unchanged. No GitHub push occurred;
changes remain local until the requested end-of-day consolidation.
