# Complete stat-frame preparation — 30 November 2026

The next Ubuntu step validates the complete stat request boundary and its
SDK context binding. The previous eight-byte operation policy and reviewed
ordinary-open binary remain unchanged. No metadata forwarding or native
test is included in this preparation.

## Captured framing evidence

Twenty-two instruction assertions pass against the exact captured car
libc. Client construction sends a 40-byte connect header and pathname,
adds eight-byte-alignment padding when extra data is present, then sends
the declared extra length. The resource-manager's combined-message path
locates the operation at `message + ((path_len + 47) & ~7)` at
0x4492c..0x44938. For the fixed empty path this derives:

| Part | Offset / size |
| --- | --- |
| Connect header | 0 / 40 |
| Empty NUL pathname | 40 / 1 |
| Opaque alignment padding | 41 / 7 |
| One stat operation | 48 / 8 |
| Complete candidate frame | 56 bytes |

The combined callback setup stores header+path length into context+80.
That field is not used as the full received-message length. The new SDK
binding uses the valid copied msglen at +32, allocated capacity at +68,
message pointer at +52 and offset at +76. It never reads srcmsglen.

These facts derive a candidate profile from captured implementation. The
actual received native stat frame has not been observed. The
[framing audit](evidence/2026-11-30-lookup-stat-frame-static-audit.json)
records the exact instruction assertions; original libc/disassembly stay
private. No library was loaded or ARM code executed by the review.

## Parser and context checks

The [new pure parser](../tools/lookup-stat-frame/README.md) requires exactly
56 copied bytes and a strictly larger allocated capacity no greater than
2048. A full receive buffer is refused because a copied prefix cannot
establish that the sender supplied no extra bytes. Capacity and counts
must truthfully describe the actual buffer/receive operation; this is not
validation of arbitrary caller-provided addresses.

Header type, metadata fields, fixed empty path, exact subtype/flags/extra
fields and the eight-byte non-chained stat operation are checked. Path
length is bounded before alignment arithmetic. No additional bytes or
operation can follow the accepted tail. Reply limits, route key and handle
are opaque transport fields, and the seven padding bytes are not interpreted
as operations or required to be zero. Neither category grants authorization.
Every parsed integer is loaded bytewise little endian.

The context layer additionally requires a matching dispatcher message
pointer, offset zero and nonnegative copied count. Twenty-three SDK compile
checks are prepared for the header/context offsets and interface constants.
The source supplies a typed wrapper, not a registered callback or service.

## Verification and Ubuntu handoff

Seventeen new host cases pass: every truncation, added bytes, full/invalid
buffers, counts, header/path/policy changes, all operation-byte substitutions,
chained mutations, opaque fields/padding, unaligned messages, context mismatch
and a seeded independent mutation oracle. All 12 unchanged operation-policy
cases also pass. These are synthetic bytes and temporary Linux shared
objects, not QNX dispatch/IPC emulation.

The frozen Ubuntu preparation runs both suites, then emits policy/parser/SDK
assembly plus SDK preprocessing and constants using the existing GCC 4.9.4
image. There is no target link or ELF. Only the preparation is mounted
read-only, with fresh separate output; milestone-7 is not mounted or edited.
The owner should return the printed review archive for assembly inspection.

No BMW connection, new manifest, HMI call/restart, CDS subscription or RPM
request is needed. Native metadata forwarding, supported scan/recovery,
forced-death/emergency behavior and actual XML/resource admission remain
unverified. This preparation does not expose a plugin. All changes remain
local until the end-of-day GitHub consolidation.

## Frozen delivery

`nbt-lookup-stat-frame-prep.tar.gz`, 10069 bytes, SHA-256:

```text
1791cb9d7310d698d0d3bf6080b0dd7b366690d8b22fd3bdd0c91e238c86fc00
```

The archive has 12 ordinary files and four directories, no ELF or SDK
output. All 11 source pins and fresh extracted bytes match. Fresh-archive
checks pass all 17 frame/context and 12 unchanged operation-policy tests
without skips; Bash syntax checking also passes.
[Preparation metadata](evidence/2026-11-30-lookup-stat-frame-preparation.json)
records source hashes. The owner SDK assembly review remains pending.

## Owner build follow-up

The [owner Ubuntu archive](2026-11-30-lookup-stat-frame-ubuntu-results.md)
now passes all source/output pins, 29 host-test results, 23 SDK constants
and generated frame/context/wrapper assembly checks. No repeat build is
needed for this version. A separate inert metadata integration and capture
are next; actual native stat framing/forwarding remain unverified.
