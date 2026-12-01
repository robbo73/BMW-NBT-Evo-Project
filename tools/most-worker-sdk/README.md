# MOST worker public-SDK boundary capture

Run this on Ubuntu using the existing `qnx65-armv7-toolchain:4.9` Docker image.
It verifies pinned source, runs host tests for the capture helper, and emits
QNX preprocessing/macros/ARM assembly. **No target executable is linked or
run, no BMW library is loaded, and no BMW connection is needed.** It does not
edit milestone-7. HMI/plugin execution remains paused.

```sh
sha256sum -c SHA256SUMS &&
python3 -B review_sdk.py
```

The helper uses `sudo docker` with the source mounted read-only, a unique
review output directory and container networking disabled. The existing SDK
image must already be present. Compiler errors stop the helper; preserve
the output directory and send the exact error rather than editing the SDK
declarations. A completed run prints a unique review `.tar.gz` under your
home. Upload that archive and send the output.

This capture checks the public C interfaces needed by a proposed standalone
worker/launcher: thread creation/join, trylock queue primitives, clocks/timers,
owned-child wait/signal, nonblocking pipe/poll and loader declarations. The
[design](DESIGN.md) records unresolved native timing, callback, receive-metadata
and private DSI ABI gates. It is not a ready native worker or a car-test package.
The previous 32-test protocol/lifecycle model need not be rerun.

`python3 -B review_sdk.py --check-local` verifies only the source pins and
performs no Docker operation. `--help` does nothing else. Host-only helper
tests use fake compiler output explicitly labelled synthetic, never a fake
SDK result. Actual QNX outputs must come from the owner's real SDK run.

GitHub publication waits for the requested end-of-day update. Raw SDK outputs
and any later BMW binaries remain separate from the public source repository.
