# XML discovery follow-up: metadata and scan entry — 30 November 2026

The native dummy lookup result establishes held-file survival after normal
helper expiry. Offline follow-up identifies a separate prerequisite: HMI
uses stat before a manifest open, while the tested lookup helper accepts
only ordinary read-only OPEN. No change to that helper or its proven
executable is made. No XML or HMI operation is requested.

## Captured request construction

The original HMI checks candidate child directories with stat at
0x2439c2c and only accepts a directory mode. It also calls stat on the
candidate manifest at 0x2439678; a nonzero result branches to its skip path.
Thus the successful ordinary-open trial alone does not cover discovery.

In the actual captured car libc, stat at 0x19d7c supplies mode 0 and branches
to 0x19d10. That routine builds one eight-byte _IO_STAT: type 0x104, length
8, reserved word 0. Its call at 0x19d60 resolves through the relocation to
_connect_combine. That wrapper supplies COMBINE_CLOSE subtype 1 and access
0 to _connect. The constructor's O_NOCTTY|O_NONBLOCK flags are 0x880.
The request is metadata, not the ordinary OPEN=2/RD=1 profile observed in
the successful dummy run.

The source policy therefore correctly refuses this operation today. It
must not be relaxed to allow arbitrary combined requests. Chmod/chown and
other mutating operations can use the same combined transport. A future
complete parser must validate the entire message, path, alignment, exact
stat tail and absence of appended operations before considering forwarding.

[Derived static audit](evidence/2026-11-30-xml-discovery-metadata-audit.json):
34 exact instruction assertions and two relocation-resolved calls pass
against the unchanged original HMI and libc. The original binaries and
disassembly stay private, outside Git. This checks code construction, not
the actual received stat request or dispatcher framing on the car.

## Scan route: evidence without an external trigger

The selected direct-branch scan in HMI .text finds the startup registered-root
route 0x100e308 -> 0x2439f5c -> 0x2439ee0, then the per-root scanner at
0x2439860. An additional internal CHmiGenMain method at 0x100e8e0 calls
that scanner at 0x100e944. Its diagnostic literal identifies addPlugins.

This establishes another internal scan path, not a supported external
reload operation. The review has not identified a terminal command or
supported IPC request to invoke it, and a direct-branch search does not
exclude indirect callers. No injected call, raw manager-flag write, guessed
kill/restart or startup-file change is prescribed. A scan/recovery route
that preserves the needed helper/backing lifetime remains unresolved.

## Separate Ubuntu preparation

The [stat policy prototype](../tools/lookup-stat-prototype/README.md)
operates on already-bounded fields and one separately bounded operation.
It accepts only the expected COMBINE_CLOSE stat profile and exact eight
bytes. Twelve host tests pass, including every single-byte substitution,
wrong flags/paths/lengths, chained/mutating messages, unaligned bytes and
a seeded independent random oracle. Input buffers stay unchanged.

The Ubuntu build runs those tests, then emits QNX assembly, preprocessing,
14 compile-time SDK layout/constant checks and a typed example for review.
It does not link a target ELF or implement complete-message parsing,
namespace attachment, forwarding, a stat response or any HMI operation.
The actual owner's SDK build remains pending inspection. Existing SDK
captures support the proposed constants; this new compilation checks the
new source's use of those interfaces.

Framing/alignment and actual runtime metadata behavior remain unverified.
In particular, accepting an eight-byte slice does not establish that the
source message contained no hidden second operation; that must be proved
by future complete-message parsing. Directory enumeration is separate and
is not implemented by this policy. The successful ordinary-open binary,
milestone-7 inputs and all hidden candidates remain unchanged.

The owner's next action is the isolated Ubuntu host/assembly build and
upload of its review archive, with no BMW connection. End-of-day GitHub
consolidation is retained; nothing from this follow-up is pushed yet.

## Frozen source delivery

`nbt-lookup-stat-prep.tar.gz`, 7664 bytes, SHA-256:

```text
3f782cac8395ae18227c083ace998e4a98b6ad42a17dafc7735553442f3883f7
```

The archive contains nine ordinary source/document/manifest files and one
directory, no ELF or SDK output. All eight source pins match the repository
and fresh extracted bytes; all 12 policy tests pass again from that archive
with no skips (0.046 seconds). Bash syntax checking passes.
[Preparation evidence](evidence/2026-11-30-lookup-stat-preparation.json)
records the frozen source hashes. The owner QNX assembly review is pending.

## Owner assembly follow-up

The [uploaded Ubuntu results](2026-11-30-lookup-stat-ubuntu-results.md) now
verify all source/output pins, 12 passing host tests, the 14 SDK constants
and the generated policy/typed stat bytes. No repeat build is needed for
this prototype. Complete-message framing and native metadata support remain
unimplemented; no new vehicle command or HMI exposure is requested.
