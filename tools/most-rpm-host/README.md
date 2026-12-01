# MOST RPM host preparation

This directory contains a **host-only** fixed protocol policy and deterministic
lifecycle model for a future standalone RPM worker. It is not the worker,
not a DSI mock ABI, and not a QNX/BMW executable. The header explicitly refuses
QNX compilation. No BMW library, socket, DSI connection, thread, process
supervisor or vehicle operation is used by the model/replays.

The exact request candidate is one DME OBD 01 0C carried by the upstream
31 01 0F0B tunnel. Receive routing/session/device examples are hypotheses,
not observed car values. Read [DESIGN.md](DESIGN.md) before treating a model
result as a deployment plan. No real deadline/watchdog or callback-quiescence
proof is claimed. The earlier HMI/library-loading pause remains.

## Run on Ubuntu

Requirements: Python 3.8+, an ordinary Linux C compiler (`cc`) and binutils
(`nm`). The already-used Ubuntu host tools are sufficient; no SDK, Docker or
new BMW connection is needed.

From the extracted preparation folder:

```sh
sha256sum -c SHA256SUMS &&
python3 -B run_host_review.py
```

All **32 tests** must pass: ten protocol, eighteen lifecycle and four scope/
runner checks. The helper then saves ten explicitly synthetic model replays.
Tests compile/load only a newly created Linux fixture, never the QNX libraries.
The QNX-refusal checks are ordinary compiler preprocessor checks, not ARM builds.
One check inspects the host runner's imports; no network is contacted.

The helper creates a unique `~/nbt-most-rpm-host-review.*` directory, copies
the pinned source, saves compiler/environment/test/replay reports and writes
its review archive. No Linux ELF is included in that archive. Upload the
printed `.tar.gz` and send the output. Do not copy this preparation to the
BMW or compile it with the QNX toolchain.

Default `host_replay`/`--help` only describes the fixture; explicit `--replay`
selects a built-in synthetic scenario. Its `model_complete` field is never
labelled native PASS/ACCEPT. Each JSON row states native_execution=false,
live_RPM_verified=false, producer_freshness_verified=false, and fixture routing.
Model time is supplied data, not actual elapsed time or measurement freshness.

Source dependencies/provenance are in [PROVENANCE.json](PROVENANCE.json).
Protocol field order is informed by the cached MIT upstream; its notice is
retained in [LICENSE](LICENSE). No upstream runtime/worker/DSI code is linked.
Raw BMW files, SDK output, the full milestone-7 application and candidate
binaries are not included. GitHub remains unchanged until the next requested
end-of-day update.
