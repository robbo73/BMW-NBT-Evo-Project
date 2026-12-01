# Dummy lookup redirect: native normal-expiry result — 30 November 2026

The first revision-2 normal-expiry trial passed on hu-omap. After the lookup
helper exited, new opens failed with ENOENT, while both existing handles
still accessed the ordinary 586-byte RAM backing file. Exact reads, seeks,
stdio length and both closes passed; owned backing cleanup completed.
This establishes the tested normal-expiry file-lifetime behavior. It does
not establish XML/HMI integration or live RPM.

## Original evidence and offline reassessment

Owner archive `nbt-lookup-vehicle-results.tar.gz`, 1141 bytes, SHA-256:

```text
b09d0ebafcbd9b66f09b4d6f532f7c991b3fda8172ed496f43215fd664c2d0d2
```

The archive contains exactly one directory and four ordinary files, with
no links or unexpected members. The original files match the pasted
terminal report. Raw stdout is 681 bytes, SHA-256
`f136068ab598424640d1ac6e1d8d32de10816bebb06f9ad972582a533c2211bd`.
Stderr is empty. The 648-byte capture.log equals raw stdout with only its
single final shell-observed program-status trailer removed.

The unchanged delivered capture client and gate both reproduce ACCEPT
offline against those exact bytes. The raw trailer records program exit 0;
the owner client's saved SSH exit is 0, matching the terminal report and
program status. Every reassessed field agrees with result.json. The review
did not reconnect to the car, re-execute the ARM program or independently
observe the original SSH process; its SSH status comes from that verified
client record. Original files remain outside Git. The
[derived audit](evidence/2026-11-30-lookup-redirect-vehicle-audit.json)
records each original file's size/hash and both assessment results.

The executable pin is
`3ab588a80bb6db5b197b9b4af29d03d3933adf16ce88e094904726ee39073fe6`.
The [owner build review](2026-11-30-lookup-trial-r2-ubuntu-results.md) and
[Chromebook package](2026-11-30-lookup-trial-chromebook-package.md) document
its source, dependency and capture boundaries. This was one accepted active
trial. The preceding authentication error stopped in RAM preflight before
the trial command reached its active invocation.

## Observations

Owner capture start: 30 November 2026, 16:49:16 Australia/Sydney
(05:49:16 UTC). Native elapsed time was 10117 ms.

| Observation | Result |
| --- | --- |
| Parent / helper PID | 15294581 / 15298678 |
| Held-descriptor control | raw offset 100, stdio unbuffered, both identities match backing |
| Accepted / refused lookup requests | 2 / 0 |
| Last accepted request | policy 0, OPEN subtype 2, RD flags 1, msglen 41 |
| Helper exit / reap | normal exit 0, exact provider identity reaped |
| New open after helper exit | refused, errno 2 (ENOENT) |
| Held raw descriptor after exit | seek to 0, exact 586-byte read, close 0 |
| Held unbuffered stdio after exit | seek/tell 586, rewind, exact full read, close 0 |
| Backing cleanup | exact owned file and directory removed after handles closed |
| Program / SSH status | 0 / 0, agreement true |
| Gate / client | ACCEPT, no reasons |

Both descriptors' identities and contents are checked by the C program.
The two observed lookup requests are supporting diagnostics, not their
identity proof. The helper records only its last request fields, so those
fields are not a complete per-request trace.

## What this changes and what remains

The earlier expiring data-serving endpoint made its held raw descriptor
unusable after provider death. This lookup-only arrangement redirects each
open to an ordinary backing file instead. This native normal-expiry result
now demonstrates that discovery can end while the tested already-opened
raw and unbuffered stdio handles remain usable. It addresses that specific
file-lifetime prerequisite for further planning.

Forced helper death, parent death and emergency alarm paths were not tested
here. No guarantees about those paths follow from this normal run. No real
XML, manifest, plugin roots, shared-library load, HMI operation, diagnostic
request or CDS subscription occurred. HMI scan/recovery, cached app/resource
lifetime, earlier framework-related restarts and live RPM remain unresolved.
Revoking discovery still does not unload anything already loaded by HMI.

No repeat of this normal-expiry trial is needed. The next work is offline
review of the remaining XML discovery/recovery plan and its abnormal-exit
assumptions; no additional car command or HMI exposure is supplied by this
result review. Milestone-7 and existing hidden candidates are unchanged.
Changes remain local for the requested end-of-day GitHub update.
