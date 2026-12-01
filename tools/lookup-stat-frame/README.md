# Complete stat-frame policy: offline preparation

This adds complete-message validation around the already reviewed stat-tail
policy. It is a **candidate for one fixed empty-path stat profile**, not a
generic QNX connect parser. The proven ordinary-open executable is unchanged.
There is no registered callback, redirect reply or target executable here.

Run from a frozen preparation's root on Ubuntu:

```sh
bash tools/lookup-stat-frame/build_review.sh
```

The build verifies all pinned inputs, runs 12 unchanged tail-policy tests
plus 19 frame/context tests, then emits QNX assembly and preprocessing.
Twenty-seven SDK compile-time checks cover header/context field offsets,
alignment and type/subtype values. The SDK wrapper reads msglen, allocated
capacity, message pointer and context offset; it never reads srcmsglen.
Neither wrapper nor parser is registered with dispatch.

The Docker image is the existing qnx65-armv7-toolchain:4.9. Only this frozen
preparation is mounted read-only, with a separate fresh output directory.
No milestone-7 path, old stage, existing binary or Docker image is changed.
Upload the `~/nbt-lookup-stat-frame-review.*.tar.gz` printed at the end for
assembly inspection. SDK outputs remain private and outside Git.

## Candidate frame and bounds

The captured client and resource-manager code align the operation after
the connect pathname to an eight-byte boundary. For the fixed empty path,
the candidate received frame is exactly:

- 40 bytes of connect header;
- one NUL path byte;
- seven opaque padding bytes;
- the eight-byte stat operation, with no chained/appended operation.

The parser requires exactly 56 copied bytes, a strictly larger allocated
capacity of at most 2056 bytes, and a nonnull message. A full buffer is
refused: its copied prefix cannot establish absence of unseen trailing
bytes. The caller must supply truthful receive/capacity values and a buffer
valid for those values. No arbitrary local pointer becomes safe just by
passing a count.

It checks connect type 0x100, subtype 1, file_type/mode/access/zero fields 0,
sflag 0x40, flags 0x880, path_len 1, NUL path, eflag/extra_type 0 and
extra_len 8, then validates exactly `04 01 08 00 00 00 00 00` at offset 48.
Path length is constrained before alignment arithmetic. All field reads
are bytewise little endian. The operation count comes from the actual
complete frame, not from accepting an eight-byte prefix.

Header bytes +8..+19 hold reply limits, a routing key and a handle. They are
opaque transport fields and do not grant policy authorization. Padding
+41..+47 is also opaque and need not be zero. It cannot reposition the
operation. Context validation requires that the supplied message equal the
dispatcher message pointer, offset be zero and copied count nonnegative.

The first metadata trial observed this 56-byte profile with capacity 2056,
but the old 2048 bound refused it before forwarding. Captured libc allocation
arithmetic explains 2056 from the requested size of 2048; the corrected cap
is bounded to that value. The complete-frame and operation requirements are
unchanged. The [clean dummy metadata result](../../docs/2026-12-01-lookup-metadata-auth-vehicle-results.md) now records accepted normal-path forwarding and lifetime controls. HMI integration remains unverified. Unexpected
native layout must refuse; it is not permission to weaken checks until a
request passes. Directory enumeration and HMI scan triggering are separate.

## Checks and remaining scope

Nineteen host cases cover every truncation, added bytes, full receive
buffers, huge counts, header fields, path traversal/suffixes, exact policy,
all tail-byte substitutions, chained mutations, opaque padding/routing
fields, unaligned messages, context mismatch and a seeded mutation oracle.
The unchanged 12 tail checks also run. Tests use a temporary Linux shared
object, synthetic bytes and input snapshots; no network or QNX/ARM executes.

Assembly review is required after the owner build. Even a successful review
would establish only this parser and its typed SDK boundary. Metadata
forwarding, actual stat success, emergency/forced-death behavior, XML/HMI
admission and RPM remain unverified. No BMW test command is supplied.
