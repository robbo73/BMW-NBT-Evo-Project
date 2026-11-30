# Lookup-only redirect: focused SDK capture — 30 November 2026

The [original-file-verified native baseline](2026-11-30-managed-record-vehicle-baseline.md)
completed with an empty manager vector. Further work can be offline. The
next preparation checks selected QNX redirect interfaces before building
any isolated dummy implementation. It changes no milestone-7 input and
provides no vehicle executable or exposure command.

## Why this capture

The existing captured SDK includes `_io_connect_link_reply`, a LINK return
bit, combined-open subtypes and `_IO_SET_CONNECT_RET`. That macro adds
the high `_IO_CONNECT_RET_FLAG` as well as the selected return kind. A
reply's type cannot be inferred safely from the LINK bit alone.

The [source-only helper](../tools/lookup-redirect-review/README.md) checks
twelve ARM layout/constant assertions, the connect-open handler signature,
context status and reply-vector macro expressions. It emits preprocessed
declarations, macros and assembly for the actual installed compiler. There
is no main(), link step or object/executable output. Its illustrative macro
functions are compiled only; nothing calls them or sends a redirect reply.

## Local validation and owner action

- Bash syntax check passed.
- A 32-bit Linux GCC syntax-only check using the previous exact captured
  QNX declarations/macros passed, including all twelve assertions and type
  assignments. This is a host surrogate, not a fresh QNX compiler result
  or verification of ARM runtime behavior.
- The final source manifest and frozen archive are checked for exact
  membership and hashes. SDK-derived files are excluded from the source
  preparation and Git.

Run capture_review.sh on Ubuntu using the existing Docker toolchain. It
mounts sources read-only, writes a fresh HOME review directory and preserves
earlier runs. The archive it prints contains private SDK-derived output
for offline inspection. No BMW connection, native execution, source edit
or activation occurs. A real QNX capture remains pending at preparation.

## What remains before a prototype

The [design note](../tools/lookup-redirect-review/DESIGN.md) separates a
process-owned lookup name from ordinary immutable RAM backing data. Exact
client reply/path semantics, combined requests, registration exclusivity,
metadata behavior and completed-descriptor ownership remain open. Interface
availability is not a successful redirect.

A later dummy test must show that new opens fail after namespace-owner
expiry/death while already-open raw and stdio handles continue to read,
seek and close through the backing filesystem. It must be independently
bounded and outside plugin roots. Such a test would not settle HMI scan,
recovery, UI-ID safety, custom-plugin crashes or live CDS/RPM. The real XML
proposal remains local under the existing observation/recovery gates.

Follow-up: the [uploaded owner QNX capture](2026-11-30-lookup-redirect-ubuntu-results.md)
now verifies all source/output hashes, twelve compile-time checks and the
27-word ARM constants table. Redirect protocol and runtime behavior remain
unverified; this supplies no executable or vehicle operation.
