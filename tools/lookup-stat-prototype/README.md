# Read-only stat operation: offline policy prototype

The normal-expiry dummy lookup trial passed on the car. The HMI scanner,
however, calls stat before a manifest open, and the tested helper accepts
only ordinary OPEN with exactly RD. Captured libc builds stat as
COMBINE_CLOSE plus an eight-byte _IO_STAT operation. This separate prototype
checks that one operation's field/byte policy. It does not broaden the
tested helper's policy or forward any request.

On Ubuntu, from this source directory:

```sh
bash build_review.sh
```

It runs 12 host tests, then uses the existing qnx65-armv7-toolchain:4.9
Docker image for **assembly and preprocessing only**. Fourteen compile-time
SDK assertions check operation layout, constants and alignment. Saved
constants and a typed struct example allow the owner output to be checked
against the independent captured-libc trace. The build has no main(), no
link step and no target executable. Host tests compile/run only a temporary
Linux shared object containing the pure policy. No BMW connection is needed.

Upload the fresh `~/nbt-lookup-stat-review.*.tar.gz` printed at the end.
Original SDK-derived outputs remain private and outside Git. The mount is
read-only for this preparation's source, with a separate fresh output; it
does not mount or edit milestone-7. No existing binary, staging directory,
manifest, startup file, QNX runtime or Docker image is changed.

The candidate policy accepts only COMBINE_CLOSE=1, flags 0x880, eflag=0,
extra_type=0, extra_length=8, one empty-NUL path and exactly one little-endian
_IO_STAT request with length 8 and reserved word zero. Chmod/chown/devctl,
chain flags, extra operations, alternate flags and suffix paths refuse.

**These inputs must already be separately bounded by a future caller.**
This is not a parser for a complete connect message. Alignment, padding,
message boundaries after QNX pathname handling and actual dispatch fields
have not been verified for stat on the car. A future integration must check
them before supplying any tail pointer/length. It cannot assume that an
eight-byte prefix excludes a following operation in the actual message.
No SDK handler, namespace registration, redirect reply, resource-manager
OCB, metadata service, HMI call or diagnostic operation is included.

The host cases include every single-byte substitution of the independent
stat example, invalid lengths/pointers/flags/paths, forbidden operation kinds,
chained operations, unaligned input and a seeded random oracle sweep.
Inputs remain unchanged. These tests do not emulate QNX or show that any
native stat succeeds through the redirect.

The [design](DESIGN.md) separates the static evidence from the missing
framing/runtime evidence. Keep the proven ordinary-open executable intact.
The original custom-library restarts, HMI scan/recovery and actual XML
admission remain separate unresolved work. No RPM/CDS work runs here.
