# Lookup redirect interfaces: Ubuntu QNX capture — 30 November 2026

The uploaded owner capture matches the delivered source exactly and contains
valid QNX ARM compiler output for all twelve selected compile-time checks.
It confirms layouts, constants, handler typing and macro expressions. It
does not implement a redirect or establish its runtime behavior.

## Integrity and compiler

`nbt-lookup-api-review.bePjxO.tar.gz` is 43080 bytes, SHA-256:

```text
6f93b8acc115395cd4e61d82354ff102f137d47588e3eccc6f4f0a4015699d66
```

The archive has exactly one directory and ten ordinary files. All nine
output-manifest entries and four source pins match. The four source files
and source manifest equal the delivered frozen preparation. No links,
unexpected entries or ELF files are present.

The reported compiler is arm-unknown-nto-qnx6.5.0eabi-gcc (GCC) 4.9.4. The
assembly specifies ARMv7-A and VFPv3. The preprocessed source retains all
twelve assertions; emitted functions and the 27-word constants table match
their expected declarations and expressions. This is inspection of the
owner's saved build artifacts, not an independently repeated QNX build.

## Confirmed interface details

| Item | Captured ARM value |
| --- | --- |
| Pointer size | 4 bytes |
| `_io_connect_link_reply` size | 20 bytes |
| Reply field offsets | reserved1=0, file_type=4, eflag=8, reserved2=9, chroot_len=10, umask=12, nentries=16, path_len=18 |
| `_io_connect` size / path offset | 44 / 40 bytes; struct size includes the one-element path field and padding |
| Connect subtype / ioflag / path_len / eflag offsets | 2 / 20 / 34 / 36 |
| Context status / first IOV offsets | 72 / 84 |
| COMBINE / COMBINE_CLOSE / OPEN / READLINK | 0 / 1 / 2 / 6 |
| RD / WR flags | 1 / 2 |
| O_CREAT / O_TRUNC / O_EXCL | 0x100 / 0x200 / 0x400 |
| `_IO_CONNECT_RET_FLAG` / LINK / MSG | 0x80000000 / 0x00010000 / 0x00100000 |
| `_IO_SET_CONNECT_RET(context, LINK)` | Writes status bits 0x80010000 |
| `_RESMGR_PTR(context, buffer, length)` | Stores IOV base/length at 84/88; returns -1 for one reply part |

The high return flag is part of the macro's status expression. The -1
resource-manager callback return above is a reply-part convention, not a
failed client syscall. Status bits and callback return values are separate.
The assembly contains only the three requested type/macro-check functions
and constant table, with no main() or target executable.

## Remaining work

The [design questions](../tools/lookup-redirect-review/DESIGN.md) still require
review of the client-side redirect reply protocol: complete header/path
serialization, combined operations, suffix handling, metadata semantics
and refusal policy. The header's C struct size alone must not be used as
proof of a wire reply's length or path placement.

After that review, a separate isolated dummy prototype can be designed and
host-tested. Native testing would then have to show that completed raw and
stdio opens belong to the backing RAM filesystem and survive namespace-owner
expiry/death, while new opens through the revoked name fail. None of those
behaviors follows from this capture. No car test is requested now.

The real XML proposal, plugin loading, HMI scan/recovery path and live CDS/RPM
remain under the existing gates. No milestone-7 input changed. Raw SDK-derived
preprocessed files remain private; Git contains only source helper files,
this interpretation and [derived audit metadata](evidence/2026-11-30-lookup-redirect-ubuntu-audit.json).

Follow-up: the [captured-libc protocol trace and pure prototype](2026-11-30-lookup-redirect-protocol-review.md)
now check the selected link branch and pass nine host tests. Its SDK bindings
are prepared for a new Ubuntu assembly-only review. Native redirect behavior
and opened-file lifetime remain untested.
