# Diagnostic scripts and DSI libraries — primary-file review, 1 December 2026

The owner supplied both diagnostic scripts and both DSI base libraries after
the [initial Claude report assessment](2026-12-01-diagnostic-reads-vehicle-results.md).
This review verifies the supplied source and ELF bytes. It does not execute
Python, import either script, load a QNX library or connect to the vehicle.
The actual diagnostic console responses/pcaps are still absent, so vehicle
values and ROM identity remain reported rather than independently verified.
No new worker build, HMI action or GitHub push is performed.

## Integrity

| File | Bytes | SHA-256 | Match to earlier report |
| --- | ---: | --- | --- |
| libsys_dsi_base.cpp-ne.so.4 | 38776 | `70f2182907599850094b013cd5794853cbc6517be4c24203659b73ec46d20896` | Yes |
| libsys_dsi_base.gpp.so.4 | 38792 | `6a25bdb99fdfabccf5a8189c1fc21b5f74083229d8db179110357f64300871ed` | Yes |
| b58_did_check.py | 4073 | `3a5963e8ec315a084ba5468d55b2572c61d15f5e14ce87804b2a27ed3fc5f8c2` | Yes |
| bm3_read_test.py | 2530 | `795bc5aa4ddf39639bed606ab39607f2a25ead6961ceeaa3dbd5dfd26f929e85` | **No** |

The report claimed `d46436a3263922330da6af31eb78fdf1fbc2ced4dea44a96aa0af32209e73a99`
for the memory script. No original version with that hash was supplied, so
this is not explained as a formatting-only change. The uploaded source uses
LF line endings. Its current request list still agrees with the five stated
addresses; historical byte identity and its response output remain unverified.
An early commentary saying all four hashes matched was corrected after the
explicit script-hash check; only three match.

## Static request and decoding review

AST/source inspection finds exactly one sendall site in each script, inside
its request function. The normal main paths construct these fixed reads:

- Memory script: tester F4 to DME 12, five single-byte `23 14 <address> 01`
  requests at 4005E006, 4005E096, 4005E140, 4005E14A and 4005E141.
- DID script: tester F4, DME 12 and EGS 18; thirteen requests per round:
  nine UDS 22 reads and four OBD 01 reads. EGS is used for `22 DA12`.
  There are no normal-path writes, routines, session changes or DDID definitions.

The signal script validates the positive response prefix (including DID/PID)
and exact payload length before decoding. Its formulas match the reported
candidate conventions: ambient /256, absolute pressure /128, lambda *16/65535,
signed timing /10 with FFFF unavailable, intake *.75-48, rail /50, oil pressure
/1000, DID oil temperature /10-273.15, EGS -48, OBD RPM /4, OBD temperatures
-40 and OBD voltage /1000. This confirms code and addressing, not actual ECU
responses or physical sensor calibration. Lambda/AFR, pressure location and
ROM-specific memory meanings retain the prior qualifications.

These are exploratory laptop scripts, not a ready native worker:

- Received HSFZ lengths have no explicit cap before allocation/collection.
- Request deadlines use wall clock. Per-socket timeouts can restart across
  partial reads and do not impose a hard whole-process deadline.
- The memory reader accepts any payload length after positive service 63;
  an empty or oversized value could still be labelled OK.
- The memory reader does not identify the ROM before reading fixed addresses.
- The signal round count is user-controlled, without a fixed whole-trial bound.
- Neither script itself writes a retained structured response file.

Do not run them again to supply missing historical evidence or transplant
their framing/timeouts unchanged into a native worker.

## Actual DSI dependencies and exports

Both libraries are ELF32 little-endian ARM ET_DYN, flags 0x5000002. Each
exports all fourteen function names used by the cached upstream binder.
This is now verified from the actual supplied libraries, rather than merely
reported. Direct NEEDED entries are:

| Variant | Direct dependencies |
| --- | --- |
| cpp-ne | libsys_dsi_servicebroker.cpp-ne.so.4, **libcpp-ne.so.4**, libc.so.3 |
| gpp | libsys_dsi_servicebroker.gpp.so.4, libstdc++.so.6, libm.so.2, libc.so.3 |

The full cpp runtime is distinct from libecpp already captured through
BMWOTFapi. The gpp variant uses GNU dependencies already in the earlier
collection, but needs its own matching service broker; it is not automatically
ABI-safe or interchangeable just because the exports match.

Each base library has 67 strong imports. The captured car libc contains named
exports for 58; the remaining nine are service-broker SB functions. Actual
broker/runtime files and their transitive dependencies have not been supplied.
Do not treat a basename, export list or named-provider coverage as successful
relocation, safe initialization or complete dependency closure. No variant
has been selected for execution.

## Selected ABI and lifecycle evidence

Static checks verify 26 instruction patterns per variant (52 total), using
actual symbol boundaries and ARM disassembly. They support:

- Connected callback at app+CC, disconnected at +D0, response at +D4, and
  loop-exit at +DC. This agrees with the reconstructed upstream slots.
- DSIOpen clears 64 bytes, supporting the proposed stream-storage allocation.
- DSIClientInit and DSIClientFree clear **224 bytes (0xE0)**. This does not
  establish that upstream's 460-byte allocation is a required native sizeof,
  nor justify replacing the holder without reviewing all access paths.
- Init stores major/minor arguments at +A0/+A4. That supports the argument
  convention, not the existence or compatibility of a live version-4.5 server.
- DataResponse reads a 16-byte header and passes a pointer to its stack copy
  to the callback. A short read reaches __assert. Do not retain that pointer
  after return or assume malformed input is a recoverable callback error.
- Stop queues an internal event; it is not a join. Its second argument is
  forwarded and becomes the loop's result at app+AC, so it is not actually
  unused. The caller still needs orderly loop termination/join before Free
  or unload. Existing upstream passing zero is consistent with this path.

Full object sizing, callback/event semantics, server availability, dependency
initialization and runtime behavior remain unverified. None of these static
checks is a live MOST request or a crash fix.

## Bounded-worker design gates

A future worker must be a separate process, outside HmiMain3D, with no plugin
activation, autostart change or existing diagnostic-process modification.
First close the selected variant's broker/runtime dependency graph and
review callback/stream ownership, shutdown and blocking behavior.

The smallest proposed measurement is one DME OBD `01 0C` request, recording
raw response plus decoded RPM and explicit outcome. Use exact request/reply
allowlists, size limits, correlation, pending/error handling and a monotonic
whole-trial deadline, including cleanup/output. No scan, broad DID enumeration,
ROM-memory polling or background retry loop belongs in that first design.

The cached upstream MOST transport wraps the inner diagnostic in
`31 01 0F 0B` and performs service registration/connection setup. This is
separate from bm3's reported 31 routines; it must be reviewed explicitly.
Calling only the inner OBD request read-only does not make the entire tunnel
setup passive or routine-free. No such sequence is implemented or executed
by this review. Host fixtures and compiled/SDK review must precede any new
concrete vehicle-test package; the existing execution pause remains.

For the next offline dependency review, the useful files are the matching
service-broker variant(s), plus libcpp-ne.so.4 if considering cpp-ne. Existing
saved response output would separately validate the reported ECU results.
No Ubuntu rebuild or BMW test is needed to interpret these four uploads.

[Derived source/ELF/ABI audit](evidence/2026-12-01-diagnostic-primary-review.json)


## Subsequent dependency archive

The [broker/runtime review](2026-12-01-dsi-dependencies-review.md) now verifies
both matching brokers and libcpp-ne. With the already-captured socket library
explicitly included, each coherent family has providers for every required
strong symbol name. The brokers omit that socket dependency from DT_NEEDED,
so a future worker must retain it explicitly. No further files are needed
for this focused closure; this does not change the ABI/runtime limits above.
No library was loaded and no MOST test was performed.
