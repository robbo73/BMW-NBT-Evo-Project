# Separate dummy metadata trial preparation — 30 November 2026

Prepared the next Ubuntu cross-build: one C-only normal-expiry metadata
trial, with the reviewed stat-frame parser integrated into a new callback.
The working ordinary-open source/binary, prior helpers, milestone-7 and
hidden candidates are unchanged. No new car command is supplied before
the target ELF/import review.

## New behavior and preserved controls

The new helper uses its own fixed namespace:
`/dev/nbt_lookup_metadata.<own helper PID>` redirects to
`/ramdisk/mm/.nbt-lookup-metadata.<own helper PID>/dummy-body.bin`.
The backing is the same known 586-byte pattern, mode 0444, in a fresh owned
0700 directory. The new reply formatter changes only the fixed prefix and
requires PID greater than 1. No arbitrary path/PID option is introduced.

Before holding raw/unbuffered stdio handles, the parent calls stat through
the lookup and requires the result to match the backing device/inode, UID,
mode, size and link count. After normal helper exit/reap and namespace
absence, both new open and stat must fail with ENOENT. Held handles must
still seek/read exact bytes and close before checked backing cleanup.

The callback accepts the reviewed complete stat profile or an exact 41-byte
empty-path read-only OPEN with spare receive capacity. It checks request
limits and backing identity before returning the same reviewed link-reply
status/IOV. Generic combined requests and mutating operations remain refused.
No OCB or data handlers are added.

The first combined request is copied only within received/allocated bounds,
up to 128 bytes, even if policy refuses it. The callback writes no stdout.
After detachment the helper prints the snapshot with actual copied count,
capacity, offset, policy, captured length and clipping flag, then counters.
This supports failure diagnosis if the native frame differs from the
derived profile; it is not a reason to relax validation on the car.

The normal lease remains 10000 ms, with 15-second child and 25-second parent
alarms. Ownership/reap, clock/error handling, data and cleanup controls are
preserved. A [source comparison](evidence/2026-11-30-lookup-metadata-source-audit.json)
finds 14 common functions byte-identical to the reviewed ordinary-open
source and verifies that prior ELF's hash is unchanged. Forced death is
not implemented as a mode in this separate trial. Emergency signal behavior
still requires native evidence and is not guaranteed by host results.

## Gate and offline checks

The new pure assessor requires a complete thirteen-record native normal
profile, exact reaping/path identities, valid open/stat counts, an unclipped
56-byte first stat request decoded independently in Python, successful
metadata/data/cleanup controls, empty stderr and actual integer program/SSH
exit 0. It rejects missing, duplicate, reordered, truncated or contradictory
records and never accepts a provisional RESULT by itself. Counts are not
substituted for the C descriptor/file identity checks.

The metadata suite passes 41 host cases: 16 controller, 11 callback,
11 assessor and three fixed-reply checks. Controller cases use a labelled
Linux symlink stand-in, not QNX redirection. Callback tests exercise the
actual callback and SDK-wrapper body with fixture types, excluding the ARM
ABI assertions from that host-only wrapper copy. The target build retains
all actual SDK assertions. The gate fixtures are synthetic. The 12 unchanged
stat-operation and 17 frame/context dependency cases are also bundled.

The frozen owner build runs those suites, then builds the new ARM ELF using
the existing QNX GCC 4.9.4 Docker image, saves preprocessing/assembly/readelf
outputs and checks absence of host/unsupported mode markers. It never runs
the resulting ARM code. Only this preparation is mounted read-only, with
fresh separate output. No BMW connection or existing project modification
is involved. The owner should return the printed review archive for exact
ELF/import/source inspection before a future RAM-copy/capture package.

Native metadata forwarding, actual request framing, new stat results and
post-expiry behavior remain untested. Directory enumeration, a supported
HMI scan/recovery trigger, real XML/resource admission, earlier restarts
and live CDS/RPM remain separate open work. No manifest, HMI operation,
restart or diagnostic request is included. All changes stay local until
the requested end-of-day GitHub update.

## Frozen source delivery

`nbt-lookup-metadata-prep.tar.gz`, 30676 bytes, SHA-256:

```text
7fcc841f9ec3d3d9f6ad6cbf49063f6fc091d54e7e87dd3acfa8c133ef2bfbec
```

The archive has 31 ordinary files and nine directories, no ELF or SDK
output. All 30 source pins match; previously verified dependency sources
are unchanged. Fresh extraction passes all 70 host checks without skips
and Bash syntax checking passes.
[Preparation metadata](evidence/2026-11-30-lookup-metadata-preparation.json)
records frozen hashes and the suite results. The owner target cross-build
and ELF/import review are pending.

## Owner host-test failure and replacement

The first owner run stopped on two stat fault-injection cases before the
QNX stage. The [host-hook correction](2026-11-30-lookup-metadata-host-fix.md)
replaces a nonportable linker-symbol hook with a host-only call-site seam
and explicit injection markers, and adds a forced-forwarder regression.
All native C/header inputs are unchanged. The corrected frozen preparation
now passes 71 host checks; the initial source archive is superseded for
the next owner build. The original cloud 70-test result above remains a
historical host result, not an owner/QNX build result.

## Corrected owner build verified

The [owner metadata archive](2026-11-30-lookup-metadata-ubuntu-results.md)
now passes all 71 host results, exact frozen source/output hashes, ARM
callback/parser/SDK checks and libc-only import coverage. No repeat build
is needed. Native metadata remains untested; a pinned RAM-copy/help and
capture package is the next preparation. GitHub remains unchanged.
