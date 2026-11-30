# Isolated lookup trial: owner Ubuntu build — 30 November 2026

The uploaded owner archive passes source, test and ELF inspection. All 31
host tests pass; the new C-only executable links only libc.so.3, with all
57 strong undefined import names and its four-byte errno COPY object covered
by the actual captured car libc. Host fixture markers are absent. No
native execution, redirect or handle-survival result is established.

## Exact artifacts

Archive `nbt-lookup-trial-review.2hyPfj.tar.gz`, 64860 bytes, SHA-256:

```text
b9baa2b49e9ab706a4c06eec7d8b2408f389a78bba84de278e88cc1bf53f665b
```

It contains exactly 35 ordinary files and eight directories, with no links
or unexpected members. All 34 output hashes and 21 preparation source pins
agree. Source files match the frozen delivered preparation and repository
bytes. The source manifest itself matches the delivered root manifest.

The native executable is 19047 bytes, SHA-256:

```text
90e742cc796d54da2d07f23fec9cd4481291cf43bde3d19867fa9e50099396ae
```

| Owner check | Result |
| --- | --- |
| Python | 3.8.10 |
| Existing reply/policy suite | 9 passed, no skips, 0.027 seconds |
| New callback/control suite | 22 passed, no skips, 5.021 seconds |
| Test-name correspondence | All logged names match pinned source |
| Compiler | arm-unknown-nto-qnx6.5.0eabi-gcc (GCC) 4.9.4 |
| ELF | 32-bit little-endian ARM executable, flags 0x5000002 |
| Interpreter | /usr/lib/ldqnx.so.2 |
| NEEDED | libc.so.3 only |
| RPATH/RUNPATH/TEXTREL/version requirements | None |

Host logs report execution; this review verifies saved outputs and their
consistency rather than independently watching or repeating the VM build.
No uploaded executable or QNX library is loaded by the review.

## Runtime-name and binary checks

The captured libc is 490310 bytes, SHA-256
`7d1199d75bd1187dc3e1842fa89320e9eb82d7215ccf4ce251edcf033cf46baf`.
All 57 strong undefined imports have defined visible exports in that file.
The executable's errno COPY relocation is checked separately: both target
and captured provider declare a four-byte object. The two weak frame-info
imports, __register_frame_info and __deregister_frame_info, have no captured
provider; they are not strong unresolved dependencies. Named coverage is
not proof of runtime binding, full ABI behavior or timer/IPC semantics.

Linked ARM disassembly confirms the SDK reply wrapper stores status bits
0x80010000 at +72, IOV base/length at +84/+88, and returns -1 with no call.
The callback accesses the message pointer at +52, offset field at +76,
kernel msglen/srcmsglen at +32/+36 and buffer capacity at +68, then calls
the reviewed bounded SDK extractor. These match the actual captured SDK
layout. No SETIOV dependency remains.

Preprocessing selects the native 25-second parent alarm, 15-second helper
alarm, 10000-ms service lease and 1000-ms absence observation. Fixed dummy
RAM and /dev paths are present. Host stand-in, environment/fault markers
and their helper branches are absent from the target binary. No framework,
C++ runtime, socket, CDS or diagnostic dependency is added.

## Next scope and limits

No repeat Ubuntu build is needed for this version. The next preparation is
a pinned RAM copy/help check and capture for the first normal-expiry dummy
trial. A vehicle execution/capture package has not yet been supplied.
Forced death is a separate explicit mode and must not be inferred from a
normal result. This build does not request a car connection or an HMI load.

Native namespace registration, actual connect-request fields, redirect
acceptance, new-open refusal and raw/unbuffered stdio survival remain
untested. The 31 Linux tests include stand-ins and fixture types, not a
QNX IPC emulator. The old framework-related restarts, HMI directory scan,
recovery, resource/UI safety and live CDS/RPM remain separate unresolved
work. No milestone-7 input, hidden stage or real XML proposal changed.

The original ELF, SDK preprocessing and raw outputs remain outside Git.
Only this interpretation and [derived audit metadata](evidence/2026-11-30-lookup-trial-ubuntu-audit.json)
are committed. The [preparation note](2026-11-30-lookup-trial-preparation.md)
describes the ownership, alarm and fixture boundaries.

Revision-2 follow-up: the [external review and independent channel trace](2026-11-30-lookup-trial-review-followup.md)
identified three corrections before any car run. Revised source and the
completion gate pass 44 host checks; the [revision-2 owner build](2026-11-30-lookup-trial-r2-ubuntu-results.md)
is now verified, including compiled corrections and import coverage.
The revision-1 executable is historical and superseded for vehicle use.
