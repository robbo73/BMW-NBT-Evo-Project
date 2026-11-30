# XML-only plan and managed-record observer: Ubuntu review — 30 November 2026

The uploaded owner host review passes verification: all 23 source pins match
the final delivered preparation, all 16 managed-record and 89 unchanged
cache-reader tests report success with no skips, and the synthetic result,
plan and readiness record match the cloud output byte-for-byte. This completes
the owner Ubuntu preparation check. Native managed-record observation remains
untested and vehicle exposure remains explicitly not ready.

## Evidence

Archive `nbt-xml-plan-host.k5FDrN.tar.gz`, 9123 bytes, SHA-256:

```text
97721c8d157c9c25bc200b7136d7b3c077f9b378936dbc335605e8cddf429f42
```

The archive contains exactly one directory and eight ordinary files. All
seven hashes in its internal manifest agree. SOURCE-SHA256SUMS is checked
against the **final delivered** prep archive, SHA-256
`ba943c33639e9c387d96c2d47ef8056b415ad932ecdefae6e64dc5ca7c98d577`,
including its final metadata/pins. It is not compared to an earlier rerun's
metadata or a later repository root README. Every pinned source file in the
delivered archive also rehashes correctly.

The [evidence directory](evidence/2026-11-30-xml-plan-ubuntu/) preserves all
eight uploaded files exactly, plus [audit metadata](evidence/2026-11-30-xml-plan-ubuntu/audit.json)
and a separate review hash manifest. The original SHA256SUMS is unchanged.
PLAN.md also agrees byte-for-byte with the retained repository plan.

| Item | Uploaded owner result |
| --- | --- |
| Python | 3.8.10 |
| Managed-record tests | 16 passed, 0.009 seconds, no skips |
| Existing cache-reader tests | 89 passed, 0.070 seconds, no skips |
| Source pins | 23, all match final delivery |
| Synthetic records | 2 |
| Synthetic read calls / aligned bytes | 56 / 1464 |
| Synthetic JSON | 1311 bytes, exact cloud match |
| Readiness | vehicle_exposure_ready=false |

Synthetic JSON SHA-256:

```text
ae860054a0cd575e880acd055ecf1f867f901cea01f572d2bcd3beda372bf355
```

Host logs report test execution; this inspection checks their contents,
source/output integrity and consistency rather than independently watching
the VM. The two records and pointer values are fake-memory fixture data,
not a car snapshot. No staging, activation, restart, QNX build/execution,
CDS request or live RPM follows from this host result.

## What can happen next

The [managed-record observer](../tools/managed-app-reader/README.md) is ready
for a later read-only baseline with all trial proposals hidden. A fresh HMI
PID and the default mappings-only check precede the explicit record mode.
The source-only files may be obtained through the existing Chromebook Git
checkout. No new native executable or additional Ubuntu build is needed
for that observation; no car connection is requested just to repeat host tests.

The [plan](2026-11-30-xml-only-observation-recovery-plan.md) still requires:

- A native managed-record baseline and type/layout confirmation.
- Stable opened-file lifetime across lookup-owner expiry/death.
- An established single-scan or HMI-only restart path and recovery behavior.
- Exact containment and UI/connector-ID conflict review.

There is no redirect/exposure helper in this package. The old expiring data
endpoint must not serve real XML merely because its failure behavior was
tested: the native loader's seek/length error handling remains relevant.
The actual XML proposal stays local, with autoStart=no and no shared library.
Existing full/init-only sources, binaries and hidden stages remain unchanged.
Safe custom-plugin execution, native lifecycle completion, live CDS and live
RPM remain unverified.
