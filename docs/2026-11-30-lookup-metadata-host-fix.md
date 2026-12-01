# Metadata controller host-hook correction — 30 November 2026

The owner's first metadata preparation stopped before cross-compilation.
The two metadata fault-injection cases failed: expected error/wrong-identity
responses were not injected, so their Linux stand-in runs reached a normal
candidate result. The other 68 host checks passed. This attempt produced
no target ELF/review archive and supplies no vehicle result.

## Mechanism and correction

The original harness used linker --wrap=stat. That only intercepts calls
to that symbol; an inline/header wrapper can instead call another libc
entry. The output demonstrates a bypassed hook, but the owner's precise
glibc forwarding symbol was not separately captured.

A controlled local reproduction forces a header-level stat alias to a
different filesystem API. The original harness then reproduces the owner's
symptom: injected-error mode returns 0, emits a normal candidate and never
reports metadata failure. The corrected harness returns 1 at metadata-control,
emits a marker showing injection and never reaches a candidate. These are
synthetic Linux fixtures, not a new Ubuntu-owner run or a QNX observation.

The controller test now compiles a host-only translation unit that reads
system declarations first, then maps stat function calls to an explicit
nbt_host_stat hook. A function-like macro leaves struct stat unchanged.
The fault hook delegates successful requests to libc and applies only the
requested metadata error/identity fault. Tests require an injection marker,
so silent failure to intercept cannot pass. A regression build enables
large-file and fortification options, forces header forwarding, and checks
both its normal path and both injected failures.

All eleven native C/header inputs are byte-identical to the original frozen
metadata preparation. The QNX build still compiles metadata_trial.c directly;
no host interception file is included. Additional ELF marker checks refuse
host shim/forwarder symbols. Validation, counters, alarms, namespace names,
identity/cleanup policy and the strict native gate are unchanged.

The [derived regression audit](evidence/2026-11-30-lookup-metadata-host-fix-audit.json)
records the owner's pasted-output hash, controlled before/after results and
unchanged native-source hashes. The original logs/fixtures remain private.

## Replacement owner action

The replacement uses a new preparation directory to preserve the failed
attempt. It runs 12 operation-policy, 17 frame/context and 42 metadata
checks (71 total), then performs the previously uncompleted QNX cross-build
and produces a fresh review archive. No test is skipped or assertion
weakened. No BMW connection or ARM execution is performed by the build.

Return the new archive for ELF/import review before any vehicle step. The
ordinary-open vehicle result is unaffected. Native metadata, real XML/HMI
integration, recovery and live RPM remain unverified. Changes stay local
for the end-of-day GitHub update.

## Frozen replacement

`nbt-lookup-metadata-host-fix-prep.tar.gz`, 32554 bytes, SHA-256:

```text
210e10996ed32fced5e3a513a3aea9ecca0eed96bea17a04b5a72c838cd5dc8b
```

The archive contains 34 ordinary files and nine directories, no ELF/SDK
output. All 33 source pins match; fresh extraction passes 12 + 17 + 42
host checks with no skips and Bash syntax checking passes.
[Replacement metadata](evidence/2026-11-30-lookup-metadata-host-fix-preparation.json)
records frozen sources and timings. Owner rerun/QNX review remains pending.

## Corrected owner build verified

The [owner metadata archive](2026-11-30-lookup-metadata-ubuntu-results.md)
now passes all 71 host results, exact frozen source/output hashes, ARM
callback/parser/SDK checks and libc-only import coverage. No repeat build
is needed. Native metadata remains untested; a pinned RAM-copy/help and
capture package is the next preparation. GitHub remains unchanged.
