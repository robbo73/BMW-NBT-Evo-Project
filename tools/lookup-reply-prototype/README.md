# Lookup reply: pure prototype and SDK bindings

This source-only Ubuntu preparation implements the bounded reply builder
and conservative request policy after reviewing the captured QNX libc's
redirect branch. It does not implement a namespace owner, create backing
files or issue a redirect. There is no main(), resource attachment,
dispatch loop, target executable or BMW command.

Run from the extracted preparation in Ubuntu:

```sh
bash build_review.sh
```

It runs nine host tests using Python 3, a local C compiler (cc), and a
temporary host shared library built from these sources. The temporary
library is loaded locally for the tests and removed afterwards. It is not
a QNX library or part of the output archive. Then the existing QNX Docker
compiler emits two assembly files and SDK declarations, with nine selected
SDK compile-time assertions. Sources are mounted read-only. No target code
is linked or executed; milestone-7 is untouched. Each run uses a fresh
HOME output directory. Upload the printed review archive for inspection;
it contains SDK-derived declarations and should remain private.

## Implemented boundaries

The builder produces a zero-initialized 20-byte link header followed by one
absolute NUL-terminated dummy pathname, with nentries=0 and NUL-inclusive
path_len. The only variable is a checked PID in 1..2147483647. It cannot
take an arbitrary path. A short buffer, bad PID or null output refuses
without partially changing the output or its length. The intended dummy
backing pathname is /ramdisk/mm/.nbt-lookup-redirect.PID/dummy-body.bin;
the builder never opens or writes it.

The policy accepts only empty matched-path tails, zero eflag/extra fields,
ordinary OPEN (subtype 2), and exactly RD=1. COMBINE/COMBINE_CLOSE are refused
because they may carry an attached metadata mutation. All other flags are
refused, including write/create/truncate/exclusive-open and ioflag=0.
Whether actual intended native callers fit this conservative subset remains
untested. Accepting a subtype in the pure policy is not runtime support for
combined metadata operations.

sdk_contract.c checks the selected SDK constants/layouts and compiles a
bounded conversion from an io_open_t plus an explicit received-byte count.
The future caller must establish the actual source of that byte count.
Its reply wrapper only type-checks status/IOV expressions; it is never
registered or invoked. Reply-buffer lifetime, single-client/multi-client
behavior and dispatch integration are not implemented.

## Test evidence and limits

Nine host tests check an independent Python struct.pack byte oracle;
minimum, ordinary and maximum PIDs; all short capacities; null outputs;
supported/unsupported request forms; every unreviewed access flag bit;
path suffix/traversal cases; and eflag/extra refusals. Host tests exercise
the portable builder/policy, not the SDK wrapper or QNX IPC. The owner's
QNX assembly capture is the next build review.

The eventual isolated native test still needs an exclusive process-owned
name, an immutable ordinary RAM backing file, bounded client/controller
logic and independent checks of open-handle survival after owner death.
An exact-file redirect does not implement HMI directory enumeration.
No XML, plugin, HMI, CDS or RPM operation belongs in this prototype.
