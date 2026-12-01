# Chromebook dummy lookup package — 30 November 2026

Prepared locally for the first explicit normal-expiry trial. The reviewed
revision-2 ARM executable and pure assessment gate are unchanged. No build,
ARM execution, BMW connection or GitHub push occurred during packaging.
Changes are retained for the owner's end-of-day GitHub consolidation.

Artifact: `nbt-lookup-trial-ready.tar.gz`, 24969 bytes, SHA-256:

```text
23d4471f21cdf619f65d296d29b65089e5adb35bcb808f420c18c31915f337aa
```

Archive read-back confirms nine ordinary files and two directories, no links
or unexpected members, and all eight manifest file hashes. The independent
18923-byte executable pin remains
`3ab588a80bb6db5b197b9b4af29d03d3933adf16ce88e094904726ee39073fe6`.
The gate matches the owner-reviewed source hash
`29af31854adc95550287c5da99580c1f4e5ccb645079e495ee6f8874fd64c7ee`.
Derived audit metadata accompanies the package; private SDK outputs and car
libraries are excluded. The ARM ELF is delivered privately, outside Git.

## Client and verification

[Source and operating instructions](../tools/lookup-trial-client/README.md)
describe separate check-local, copy-ram, check-ram, help-only and trial
actions. Default/help opens no connection. Copy never overwrites an existing
RAM file and requires independent byte/hash, type and execute-mode checks.
Help must exactly match the pinned revision and return zero with empty
stderr. The client has no forced-death action or arbitrary path/PID option.

Only `trial` invokes the fixed executable's normal-expiry mode after
rechecking RAM and help. The OMAP shell reports the actual program status;
SSH status must also be zero and agree. Exact stdout and stderr remain
separate, with saved byte counts/hashes and rejection metadata. The strict
unchanged gate requires the complete ten-record native profile and empty
stderr. It cannot accept a candidate line alone, truncated/duplicate
trailers, hidden bytes, transport loss or a nonzero exit. No retry is
performed. The existing native alarms and QNX behavior remain unverified.

Twenty-one new client tests pass with synthetic captures and mocked SSH.
The unchanged gate's ten tests also pass. All 31 were rerun from a fresh
extraction of the final archive in 0.173 seconds, with no skips. Package
check-local succeeds in that same extracted layout. Tests cover altered
files, manifest traversal/links/duplicates, copy/read-back failures, help
drift, exact byte preservation, every synthetic body truncation, wrong exit
status, stderr, connection loss and timeout retention. No test makes a
network connection or executes the ARM binary.

The first vehicle result is pending. Even an accepted dummy trial would
establish only the tested file lifetime and redirect behavior. It would
not prove HMI scan/recovery, safe plugin loading, a restart fix or live RPM.
Milestone-7 and hidden candidates remain unchanged.

## Native follow-up

The [first normal-expiry vehicle result](2026-11-30-lookup-redirect-vehicle-results.md)
now passes, with both original stream hashes checked and both assessment
paths reproducing ACCEPT. It verifies this dummy file lifetime after normal
helper exit; forced death, emergency alarms, XML/HMI and live RPM remain
unverified. The delivered package is unchanged.
