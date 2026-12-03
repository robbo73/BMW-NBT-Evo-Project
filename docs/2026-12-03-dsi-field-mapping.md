# DSI callback and copied-message mapping — 3 December 2026

Offline review of the two captured DSI bases and the pinned upstream client
identifies a concrete gap in the upstream host fakes: their packed fields
and zero-returning Read do not exercise the car library's aligned, count-
returning Read. The new [copied-message host decoder](../tools/dsi-message-host/README.md)
passes **21 checks**, including an alignment regression. No library was loaded,
no BMW connection was made, and no native worker was built or executed.

## Primary library mechanics

The same two original library hashes as the [1 December review](2026-12-01-diagnostic-primary-review.md)
were rechecked. Forty-nine selected instruction patterns per variant support:

| Mechanic | Static evidence |
| --- | --- |
| Callback header and lifetime | DataResponse reads 16 bytes to its stack and checks returned count==16 before calling app+D4 with app, stream and stack pointer; short count reaches __assert |
| Callback word3 | Copied to app+C4 during callback and cleared after it returns; header/stream pointers cannot be retained |
| Outgoing cookie argument | SendRequest stores request ID, type 0x100 and third argument into separate header words; it returns the third word when the lower send result is not -1 |
| Scalar alignment | Read rounds the cursor at stream+C to the requested boundary; Write does likewise and starts scalar writes after a reserved 16-byte header |
| Read result | Successful Read returns copied count, with byte copying and no byte-order conversion |
| Available length | Read compares against stream+0 capacity, not +4 used length. Reset sets an exact capacity but later allocation growth rounds it; a future reader must establish real available bytes separately |
| Blocking send | DSISend supplies -1 to the timed wrapper, whose MsgSendv path retries EINTR. Plain Send is not a finite timeout mechanism |

The [derived static audit](evidence/2026-12-03-dsi-field-mapping-audit.json)
contains input/source hashes and selected instruction sites, without vendor
binaries or full disassembly. These observations do not certify all stream
states, complete ABI or any target runtime behavior.

## Logical schema and physical alignment

The upstream's `dsi_client.c` logical message reads are transport, kind,
conditional flags, target/source, FBlock/instance/function/operation, a
client-labelled word, length and payload. Given those reads and the primary
alignment rules, kind 1/2 records have the following **body-relative** offsets:

```text
00 transport:u32       04 kind:u32          08 flags:u32
12 target:u16          14 source:u16        16 FBlock:u8
17 instance:u8         18 function:u16      20 operation:u8
21..23 opaque padding
24 message-client-word:u32                 28 length:u32
32 payload
```

The callback has already consumed sixteen bytes, preserving the same four-
byte body alignment. Header words are decoded separately; word0 stays opaque
and is not used to authorize a length. The message prefix is 32 bytes under
this schema; thirteen bounded payload bytes give a 45-byte body.

In upstream `fake_dsi.c`, Read ignores alignment and returns zero. In
`fake_dme.c`, p32 appends directly after operation, giving a 29-byte prefix.
Those simplifications agree with each other in upstream tests. They do not
exercise the primary library layout/count behavior. The new test rejects
that specific packed fixture and checks successful copied-byte returns.
Previous source, passing suites and recorded results are preserved unchanged.

The generic DSI base does not define the MOST service's scalar schema. Event
IDs, type 0x200, operation 12, flags 0, address roles and message-client meaning
remain upstream/fixture assumptions until the actual service contract,
stock callers or suitable live evidence confirms them. The decoder is guarded
against QNX builds and cannot be treated as a verified native profile.

## Correlation and queue boundary

The callback header's cookie, message-client word and requested cookie are
different fields. The primary code does not establish that a registered
informationProcessMessage echoes the cookie of a separate one-shot request.
The upstream registers event IDs and creates per-send IDs, then its reduced
report callback forwards only function, operation and payload. It discards
context needed by our stricter boundary.

Consequently, no live bridge populates the old mr_profile.session from a
guessed equivalent field. The new decoder preserves all metadata in an owned
record. Its routing check can match a supplied host fixture but never claims
request identity, freshness or an RPM measurement. The earlier reduced queue
event must be extended explicitly before it can retain this envelope in a
native adapter; its existing host test results remain valid for its stated
scope. Actual DSI stop/join and remote cleanup remain unverified.

## Host preparation and next owner step

The new package runs 21 tests with no skips: aligned byte counts, exact header/
body boundaries, nonzero padding, misaligned addresses, copied-data lifetime,
truncation/appending/length substitutions, routing fields, cookie separation,
500 seeded records, target-compilation refusal and absence of transport/
loader imports. Four synthetic mapping fixtures explicitly deny native/live
results and cookie-echo proof. The decoder does not calculate RPM.

The complete helper passed from source and from a fresh frozen extraction;
all four fixture outputs match exactly. Owner Ubuntu reproduction is next.
Use ordinary Python/cc/nm, without Docker, SDK or a BMW connection. Upload the
generated review archive. Do not repeat the prior 32/14/26 suites or copy this
host preparation to the car. HMI/custom-library loading remains paused.

Frozen preparation: `nbt-dsi-message-host-prep.tar.gz`, **13207 bytes**, SHA-256:

```text
c6dac05af4b295bc8171e06d79f8d6cd39700de5522ca89f43891be9078b3d24
```

Nine ordinary files plus a directory, eight source pins, no links/ELFs. The
[delivery audit](evidence/2026-12-03-dsi-message-host-preparation-audit.json)
records source/delivery/read-back hashes. No milestone-7 or earlier tool was
edited, and findings remain local for the requested end-of-day publication.

## Subsequent owner Ubuntu result

The [uploaded original review](2026-12-03-dsi-message-host-ubuntu-results.md)
now verifies all eight source pins, fourteen output hashes, 21 passing tests
without skips and identical four-fixture bytes under Python 3.8.10 / GCC 9.4.0.
The pending owner step above describes the original handoff. No repeat is
needed, and none of the native schema/correlation or execution gates changes.
