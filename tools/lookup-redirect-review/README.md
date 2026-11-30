# Lookup redirect: offline SDK interface review

This is the next Ubuntu-only preparation after the empty managed-record
vehicle baseline. It checks the installed QNX ARM compiler's declarations
and reply macros before a lookup-only redirect prototype is designed.
It supplies no target program or car instructions.

Run in Ubuntu from the extracted preparation directory:

```sh
bash capture_review.sh
```

The script uses the existing qnx65-armv7-toolchain:4.9 Docker image through
sudo. It mounts these inputs read-only and creates a fresh output directory
under HOME. Repeated runs preserve all earlier results. No milestone-7 path
is used. Python, an SDK install on the host and a BMW connection are not
needed. Docker must already be available, as for the earlier builds.

Outputs are preprocessed C, macros, compiler version and ARM **assembly
text**, plus exact input copies and hash manifests. There is no main(),
link step, object file or executable. The C source only checks declarations,
field offsets, handler types and macro expansions. Its functions are never
called. Upload the newly printed nbt-lookup-api-review.XXXXXX.tar.gz for
inspection. It contains SDK-derived declarations; keep that review archive
private rather than committing it to Git.

The source has twelve compile-time checks: ARM pointer size, reply header
size, eight header field offsets, and the two redirect status constants.
The assembly also exposes connect-input layouts, subtype/flag constants,
context fields and SDK reply expressions. Compilation success validates
those selected interfaces, not the behavior of a redirected open.

The [design questions](DESIGN.md) must be resolved before a dummy native
prototype. No XML, plugin, HMI, CDS, diagnostic call, signal, namespace
registration or file redirect is implemented here. The old expiring data
endpoint remains unsuitable for a real manifest whose open stream must
survive discovery revocation.
