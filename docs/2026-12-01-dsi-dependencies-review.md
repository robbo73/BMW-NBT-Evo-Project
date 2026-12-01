# DSI broker/runtime dependency review — 1 December 2026

The new archive closes the named-dependency/export gap for both supplied DSI
variants, provided a future worker explicitly retains or loads the captured
socket provider. No additional library collection is needed for this focused
check. This is static coverage, not a library-load test, ABI certification,
MOST registration, RPM response or permission to activate HMI.

## Original archive verification

`nbt-dsi-deps.XUDmu7.tar.gz`: 137333 bytes, SHA-256
`0d77444da0d1dd540bc5d02a9bb7523e7a9c1593788176084413bf3b6427d66f`.
Exactly three expected libraries, their SHA256SUMS and one directory; no links,
unsafe paths or unexpected members. All three owner-generated hashes match.
The two broker lengths match the owner's read-only listing.

| File | Bytes | SHA-256 |
| --- | ---: | --- |
| libsys_dsi_servicebroker.cpp-ne.so.4 | 16112 | `500266be0e43305eb7904335daab78ee5ecac3ab8f59ebb3561de09ac030f011` |
| libsys_dsi_servicebroker.gpp.so.4 | 16700 | `d8ff360c85590788f64a6e9eaffd0749a66bc2c338b8b6585d940d5148980e4d` |
| libcpp-ne.so.4 | 325780 | `5c8aea895d865499899e6f45242e8ac03fa95757f9cc2c22862969fef2b578b3` |

All are ELF32 little-endian ARM ET_DYN. The original files remain private;
only derived metadata is retained in Git. No file was loaded or executed.

## Declared dependencies and the unlisted socket edge

The cpp-ne broker directly needs libcpp-ne.so.4 and libc.so.3; the gpp broker
needs GNU libstdc++.so.6, libm.so.2 and libc.so.3. The supplied full libcpp
runtime directly needs only libc.so.3. This confirms that it is a separate
runtime from the earlier libecpp-ne dependency of BMWOTFapi.

Each matching broker exports all nine SB names required by its DSI base.
However, each broker also imports these five names without declaring a socket
library in DT_NEEDED:

```text
freeifaddrs
getifaddrs
if_indextoname
recv
socket
```

The existing captured OMAP libsocket.so.3 exports all five. Its own required
imports are also covered by the captured libc. This confirms the otherwise
unproven comment in the cached upstream binder about retaining a socket
provider. Merely finding the DSI base/broker files is not enough.

A future worker must explicitly retain a socket DT_NEEDED edge or otherwise
load the exact provider with the required visibility before resolving DSI.
Compiled-output review must check that an as-needed linker has not discarded
it. No target link flags or dynamic-loader sequence are tested by this note.

## Separate coherent runtime families

| Family | Audited set including explicit socket | Required import entries | Missing strong import names |
| --- | --- | ---: | ---: |
| cpp-ne | DSI base, matching broker, libcpp-ne, libsocket, libc (5 files) | 300 | 0 |
| gpp | DSI base, matching broker, GNU libstdc++, libm, libsocket, libc (6 files) | 357 | 0 |

Every DT_NEEDED basename in those sets is supplied. Coverage was checked for
each library's GLOBAL undefined symbols against eligible named exports in its
coherent set, not just the fourteen public DSI names. Optional weak frame/Jv
entries remain absent; libc's weak main can be supplied by a future executable.
Those are recorded separately from required imports.

Do not mix cpp-ne and gpp base/broker/runtime families or infer that both
should load into one worker. No family has yet been selected for execution.
The earlier [primary ABI review](2026-12-01-diagnostic-primary-review.md) still
applies: callback slots have selected static support, Stop queues an event,
Free requires lifecycle care, full client size/event semantics and real server
version behavior remain open. Named coverage does not establish relocations,
C++ symbol binding order, safe stream initialization or any runtime behavior.

## Next offline design work

The missing-library inventory step is complete. Next is a bounded standalone
worker design and host-only protocol/lifecycle fixtures, outside HmiMain3D,
before a future Ubuntu SDK/build review. Scope the first measurement to one
DME OBD 01 0C request, retain its raw reply and decoded value, and stop with
an explicit outcome. Review the outer MOST tunnel/registration sequence as
well as the inner read; do not describe it as routine-free.

Host fixtures need malformed/truncated/oversized and wrong-session replies,
pending/error/refusal handling, server absence/disconnect, monotonic deadlines,
blocked output and orderly stop/join. They must not load these libraries or
count synthetic RPM as a car measurement. A target package can only follow
compiled/import/ABI and lifecycle review; no such package or active BMW
command is produced here.

Actual saved diagnostic responses/pcaps remain absent. The memory script's
hash mismatch from the earlier report remains unresolved. No re-run is
requested to replace historical evidence. The existing native execution/HMI
pause remains, and live head-unit/adapter-free RPM is still unverified.
No worker was built or run, no milestone-7/Android Auto path was edited, and
no GitHub update was pushed during this review.

[Archive, graph and named-import audit](evidence/2026-12-01-dsi-dependencies-review.json)
