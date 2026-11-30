# Lookup trial revision 2: owner Ubuntu build — 30 November 2026

The uploaded revision-2 build passes source, test and ELF inspection. All
44 owner host tests passed without skips. Linked ARM disassembly confirms
the reviewed callback and policy corrections. This completes the pending
owner build review; native redirect and held-file behavior remain untested.

## Exact artifacts and owner results

Archive `nbt-lookup-trial-review.6W4a0L.tar.gz`, 69813 bytes, SHA-256:

```text
cf3de83d180427e5ba64ccb3ef0c9fbdfa1dbe60d6e5d33cf5bf0b9f94a1ac9e
```

All 37 ordinary files and eight directories were checked, with no links or
unexpected members. All 36 output pins and 23 source pins agree. Sources
and preparation metadata match the frozen revision-2 preparation and the
repository bytes at d3582f3.

The executable `nbt_lookup_redirect_trial` is 18923 bytes, SHA-256:

```text
3ab588a80bb6db5b197b9b4af29d03d3933adf16ce88e094904726ee39073fe6
```

| Owner check | Result |
| --- | --- |
| Python | 3.8.10 |
| Reply/policy suite | 9 passed, no skips, 0.027 seconds |
| Callback/control/gate suites | 35 passed, no skips, 5.133 seconds |
| Compiler | arm-unknown-nto-qnx6.5.0eabi-gcc (GCC) 4.9.4 |
| ELF | 32-bit little-endian ARM EXEC, flags 0x5000002 |
| Interpreter | /usr/lib/ldqnx.so.2 |
| NEEDED | libc.so.3 only |
| RPATH/RUNPATH/TEXTREL/version requirements | None |

Saved host logs and their correspondence to pinned sources were verified.
The VM build was not repeated or observed directly by this review. No
uploaded executable or QNX library was executed or loaded.

## Compiled corrections and dependencies

Linked ARM inspection confirms the callback bounds requests with received
msglen at context +32 and buffer capacity at +68. It reads the message
pointer at +52 and offset at +76, without a srcmsglen dependency at +36.
Its calls are limited to the SDK request extractor, lstat, backing-file
identity checking and the SDK reply wrapper. There is no callback stdout
call. The policy accepts OPEN subtype 2 with exactly RD flag 1; combined
operations remain excluded. The binary contains the revision-2 provisional
RESULT record and the helper's stop-flag handler.

The reply wrapper stores status 0x80010000 at +72 and IOV base/length at
+84/+88, returning -1 without a call. No SETIOV dependency remains.
Preprocessing selects the 25-second parent alarm, 15-second child alarm,
10000-ms service lease and 1000-ms absence observation. Native fixed dummy
paths are present; host fixture markers are absent.

All 57 strong undefined import names are covered by visible exports in the
captured car libc, SHA-256
`7d1199d75bd1187dc3e1842fa89320e9eb82d7215ccf4ce251edcf033cf46baf`.
The errno COPY relocation is checked separately: both objects are four
bytes. The two optional weak frame-info imports are absent from that libc.
This checks named dependency coverage, not runtime binding, complete ABI
compatibility or QNX IPC/signal behavior.

## Next scope

No repeat Ubuntu build is needed for this revision. The next preparation is
a package that verifies local and RAM executable hashes, runs help only,
and captures the first normal-expiry dummy trial. Acceptance must combine
actual program and SSH exit statuses, exact stdout/stderr capture and the
strict revision-2 gate; the provisional RESULT line alone is insufficient.
The gate's host examples are synthetic and establish no vehicle behavior.

No vehicle execution package is supplied with this review. Namespace
registration, actual request fields, redirect acceptance, new-open refusal
and held raw/unbuffered stdio survival still need native observation.
Forced death requires a separate profile. Custom plugin activation remains
paused; HMI scanning/recovery, earlier restarts and live CDS/RPM remain
unresolved. Milestone-7 and hidden stages were not changed.

The original ELF and SDK-derived outputs stay outside Git. The
[derived audit](evidence/2026-11-30-lookup-trial-r2-ubuntu-audit.json)
records hashes and checks. See the [review and corrections](2026-11-30-lookup-trial-review-followup.md)
for the source-supported rationale. The revision-1 binary remains
superseded for a future vehicle trial.
