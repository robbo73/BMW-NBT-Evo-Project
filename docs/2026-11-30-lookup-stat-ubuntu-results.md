# Stat policy: owner Ubuntu assembly review — 30 November 2026

The uploaded owner review passes all source/hash, host-log and QNX assembly
checks. All 12 host tests passed with no skips, and the SDK output confirms
the 14 expected layout/constant checks. This completes the pending owner
assembly review. No repeat build is needed for this prototype.

## Exact input and source correspondence

Archive `nbt-lookup-stat-review.4DnGJK.tar.gz`, 46661 bytes, SHA-256:

```text
ebd2a83db14813853d95cbd9530949f6d6c58c11a4df39cdc13f7ee16132a76d
```

It contains exactly 17 ordinary files and one directory, without links or
unexpected members. All eight source pins and 16 output pins match. Source
bytes and the source manifest match the frozen delivered preparation and
current local repository files. Test names in the saved log correspond
exactly to the pinned test source: 12 passed, no skips, 0.032 seconds.
Python was 3.8.10 and the target compiler was QNX ARM GCC 4.9.4.

The review checks saved outputs and their consistency; it did not observe
or repeat the owner's build. No target ELF is present. No QNX library or
ARM code was executed by this review. The original preprocessing, macros
and assembly stay outside Git; only this note and
[derived audit metadata](evidence/2026-11-30-lookup-stat-ubuntu-audit.json)
are recorded locally for the end-of-day update.

## SDK and generated policy

The emitted 14-word table confirms:

| Field or constant | Value |
| --- | --- |
| _IO_STAT / operation size | 0x104 / 8 bytes |
| type / combine_len / zero offsets | 0 / 2 / 4 |
| COMBINE_CLOSE / ordinary OPEN | 1 / 2 |
| Connect path / extra_len offsets | 40 / 38 |
| QNX message alignment / chain flag | 8 / 0x8000 |
| O_NOCTTY / O_NONBLOCK / their union | 0x800 / 0x80 / 0x880 |

The SDK-typed struct example emits exactly eight little-endian bytes:

```text
04 01 08 00 00 00 00 00
```

These agree with the [captured-libc constructor trace](2026-11-30-xml-discovery-metadata-followup.md).
This is the operation body, not a complete connect message or a native
dispatcher capture.

Generated ARMv7-a/VFPv3 policy assembly has no function calls or input-buffer
writes. It compares subtype to exactly 1 and flags to exactly 0x880, requires
zero eflag/extra_type and extra length 8, checks path length 1 before reading
its NUL, and checks operation length 8 before reading operation offsets 0–7.
All operation accesses are byte loads, matching the intended unaligned-safe
comparison. The only store is the function's own saved return address on
the stack. There is no metadata service, forwarding or namespace handler.

## Remaining boundary

The function still consumes already-bounded fields and an operation slice.
It does not establish where that slice begins in a real combined message,
whether the dispatcher rewrites/pads its path, or whether additional bytes
contain another operation. Complete-message framing and native metadata
behavior remain unimplemented/unverified. A future parser must check those
boundaries before calling this policy; accepting a valid eight-byte prefix
of a larger message would be insufficient.

The next offline work is that complete-message framing/validation review,
before any native metadata trial. The proven ordinary-open redirect binary
and its successful normal-expiry result remain unchanged. No XML, HMI scan,
restart, custom library load or RPM/CDS operation follows from this assembly
result. Milestone-7 and hidden candidates remain untouched. GitHub has not
been updated during this review.

Follow-up: the [complete-frame preparation](2026-11-30-lookup-stat-frame-preparation.md)
now supplies the candidate parser and typed SDK wrapper, with 29 combined
host checks passing. Owner assembly review and native frame observation
remain pending. The previously verified operation-policy source is unchanged.
