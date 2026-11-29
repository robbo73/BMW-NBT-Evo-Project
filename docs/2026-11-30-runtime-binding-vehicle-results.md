# Existing HMI runtime-binding snapshot — 30 November 2026

**The first owner-reported read-only binding observation completed:** 27
pointer slots and seven stream-storage first words, 78 reads / 808 aligned
bytes, with fingerprint checks and snapshot rechecks passing according to
the pinned observer's completed report. This measures part of the existing
HMI context; it is not plugin loading, a crash fix or a CDS/RPM test.

## Provenance and validation

The owner first obtained fresh HmiMain3D PID 278582 on hu-omap and completed
a mappings-only check with zero process-memory reads. Both local source
checksum manifests passed. The subsequent terminal-pasted bindings JSON
records the expected profile hash:

```text
1e583439ded361caccb409d0a3f68df89e0562fdc8a0be8bb9e3621a7151613c
```

Both reports show HMI bias zero, GNU C++ at 0x78977000, hmibase at
0x78fd6000 and QNX C++ at 0x79190000. The pasted bindings output is complete
and ends with `Saved: .../nbt-runtime-bindings.xOBhMu/bindings.json`.
The owner subsequently supplied both original JSON files in
`nbt-runtime-bindings.xOBhMu.tar.gz` (1730 bytes), SHA-256:

```text
84ae65202f8131c7d490160fed239f1a8987f7fa5b7ac557693ea9a2c85229da
```

The archive contains exactly two regular members. Strict JSON checks pass;
both files agree on the PID, profile and module mappings. The bindings.json
bytes exactly match the terminal JSON plus its trailing newline. The original
mappings file confirms zero process-memory reads. File sizes and SHA-256
values are preserved in the audit metadata. Original transport and target
memory bytes are not independently replayed/authenticated by these local
file checks.
Engine/ignition condition was not separately supplied for this pointer
observation, and it is not treated as a telemetry test.

Offline review rechecks the four source image hashes and verifies all 27
slot addresses/types and seven storage addresses/sizes against the frozen
profile. A local fake-memory replay populated with the pasted pointer values
and captured code fingerprint bytes reproduces the entire observation object,
including every address classification and the 78/808 counters. This is a
consistency check on the report, not a second vehicle reading or independent
verification of the original transport/memory bytes.

The [derived audit](evidence/2026-11-30-runtime-binding-vehicle-audit.json)
records the pasted attachment hash, original archive/file fingerprints, checks and offline annotations. Raw
terminal output and original vehicle files remain outside Git. The date is
this review's Australia/Sydney date; the report itself carries no capture
UTC timestamp.

## Observed bindings

| Reference | Observed target / limit |
| --- | --- |
| HMI InitC1 constructor slot | GNU libstdc++ function at 0x789cc224 |
| hmibase InitC1 constructor slot | Same GNU function |
| GNU array/scalar allocation slots already resolved | HMI operator new/delete functions at 0x2781ec / 0x2781ac / 0x2781cc / 0x27820c |
| QNX allocation GLOB_DAT slots and scalar-new PLT slot | HMI allocation functions |
| GNU cerr reference | HMI's 140-byte COPY storage at 0x3912600 |
| QNX cin/cout references | GNU cin/cout storage at 0x78a477bc / 0x78a47730 |
| InitD1 and several other function references | PLT-range targets; final callees not established |

Eighteen slots match the exact expected named symbol addresses. Nine point
inside a captured PLT range. A destructor function pointer can point to the
HMI's canonical PLT stub, while that stub's dispatch slot points to a resolver.
Do not label these as final GNU/QNX destructor bindings or invoke them to
force resolution. A trampoline pointer does not independently establish
call history.

## Stream storage and offline annotation

| Configured storage | Declared bytes | Observed first word |
| --- | ---: | --- |
| HMI cerr COPY | 140 | 0x78a44b24 |
| GNU original cerr | 140 | 0 |
| GNU clog | 140 | 0x78a44b24 |
| GNU cin | 144 | 0x78a4446c |
| GNU cout | 140 | 0x78a44b24 |
| QNX original cin | 56 | 0 |
| QNX original cout | 52 | 0 |

The shipped observer intentionally labels exact vtable-plus-eight matches
only. Its empty matches for the nonzero words are therefore not an error or
proof of corruption. Offline lookup in the captured GNU symbols identifies
0x78a44b24 as `_ZTVSo + 12` and 0x78a4446c as `_ZTVSi + 12`. These are the
GNU ostream/istream vtable ranges. No new target read or profile change was
needed for that annotation, and a first-word match is still not ABI/lifetime
validation.

The zero first word in original GNU cerr storage is consistent with its
reference resolving to HMI's COPY object. QNX's original cin/cout storage
being zero does not prove QNX constructors were skipped: its observed
references alias GNU objects, so initialization might use different storage.
The snapshot does not establish when those objects were written or which
registered cleanup callbacks will execute later.

## What this changes

The working HMI context is now partly measured rather than inferred from
executable symbols alone: GNU stream storage/COPY interposition and HMI
allocation targets are observed. The old C probe lacks HMI's executable
symbols and its existing core reconstructs a cross-runtime destructor fault.
That is a concrete context difference, not proof that the full HMI binding
state or ordering has been recovered.

The observation also shows why the presence of two runtimes or shared stream
names cannot alone diagnose the plugin fault: they already coexist in this
existing HMI. It gives no reason to swap runtimes, compiler versions, loader
flags or library paths. It does not establish safe shutdown, application
construction/admission or callback lifetime, and it does not explain the
associated full-unit restarts.

## Next step

The original mappings.json and bindings.json are now preserved and verified
against the terminal report. No further car
commands, forced linker resolution or repeat loader probes are requested
for this snapshot. Continue offline comparison and the separate native
manifest/admission/construction investigation. Plugin/HMI activation trials
remain paused. Live CDS callbacks and live RPM remain unverified.
