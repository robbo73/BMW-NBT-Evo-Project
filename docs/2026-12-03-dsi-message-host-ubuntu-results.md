# Copied DSI message decoder: verified Ubuntu result — 3 December 2026

The uploaded original review archive verifies **21 passing host tests, no
skips**, all eight frozen source pins and all four mapping-fixture records
equal to the cloud result bytes. The owner used Python 3.8.10 and Ubuntu
GCC 9.4.0. No QNX/DSI/BMW operation accompanies this host result.

## Original archive verification

`nbt-dsi-message-host-review.ps1ffdcs.tar.gz`, 14488 bytes, SHA-256:

```text
47a767916fc89bcfc8646abc6227c751facec87e63b035f2ee5610052f341d89
```

Fifteen ordinary files plus a directory, no links or ELFs. All fourteen
output-manifest hashes verify. The source manifest and all eight source
files equal the frozen preparation. The test log contains 21 individual
`ok` results and a complete `Ran 21 tests in 0.123s` / `OK` conclusion;
review JSON and compiler/environment metadata agree. Uploaded files were
inspected as data, not executed during verification. No rerun is needed.

The four records in `mapping-fixtures.json` match the cloud file exactly,
SHA-256 `6dfb9f8f592ae3ce0a8b0306f3b3eafc3dc52f7b3445dffb0e96692e9bb2ea19`.
Each has a 16-byte copied header and a 45-byte synthetic body:

| Fixture | Routing issue bits | Meaning within this fixture |
| --- | ---: | --- |
| aligned | 0 | Supplied fixture route matches |
| different-cookie | 0 | Route still matches; the changed cookie is retained separately and is not request-echo proof |
| transmit-echo | 2 | Kind differs from the expected received-status fixture |
| status-flags | 4 | Flags differ from the expected status fixture |

All records explicitly deny request-cookie echo verification, producer
freshness, an available old-model live bridge, native execution and live RPM.
Zero routing issues is not a native success or a measured value. The decoder
retains payload bytes and does not calculate RPM.

## Meaning and remaining work

The owner reproduced the bounded copied-buffer decoder, alignment/count
checks, packed-fake regression, exact length checks, output ownership,
separate routing fields and cookie separation. This supports the host
implementation described by the [field trace](2026-12-03-dsi-field-mapping.md).
It does not confirm the actual MOST service's schema, selectors, flag/opcode
semantics or relation between an information message and a one-shot request.

Next, review existing stock MOST callers/service evidence for those schema
and correlation questions before promoting the fixture fields into a native
adapter. The queue must preserve a complete owned metadata envelope rather
than discard fields through the reduced upstream report interface. Private
object bounds, callback lifetime, received-length validation, native atomics/
timing and stop/join/containment remain gates before a target package.

Stay on Ubuntu for offline review; no repeat of completed tests, BMW
connection or HMI/plugin load is requested. Live native RPM remains
unverified. The [derived audit](evidence/2026-12-03-dsi-message-host-ubuntu-audit.json)
records hashes, exact outcomes and exclusions. Raw originals stay outside
Git, and publication waits for the requested end-of-day update.
