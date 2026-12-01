# Standalone worker host preparation

Run on **Ubuntu**, using Python 3.8+, an ordinary Linux C compiler (`cc`),
pthread/librt and binutils `nm`. No Docker/SDK or BMW connection is needed.

```sh
sha256sum -c SHA256SUMS &&
python3 -B review_host.py
```

The helper runs **26 namespace-free host tests**, then saves three fixture
results and a unique review archive under your home. Upload the printed
`.tar.gz` and send the output. Sources and reports are included; compiled
Linux executables remain temporary and are excluded. The helper does not
change milestone-7 or use a BMW library.

The tests use real Linux threads, forked children and self-addressed timers
with synthetic packets. They deliberately terminate their own test children
and simulate blocked stdout. They require no root, namespace, /proc access
or external executable. The good result is a built-in **668 RPM fixture**, not
a vehicle reading. Nonzero process status always defeats a complete-looking
log, including parent timer termination.

The [design](DESIGN.md) explains eight-event bounded copies, sticky atomic
failure flags, real join-before-destroy in the fixture, exact result framing,
PID ownership and output bounds. Headers explicitly refuse QNX builds.
Private DSI metadata/storage, real target timing and callback lifetime remain
unverified. Do not compile this as a car worker or copy it to the BMW.

`python3 -B review_host.py --check-local` verifies the eleven source pins only.
Default/help on the compiled fixture is inert; explicit scenarios are host
tests, not a transport interface. The prior protocol sources are unchanged,
with their MIT [LICENSE](LICENSE) and [provenance](PROVENANCE.json) retained.
GitHub publication waits for the requested end-of-day update.
