# Metadata capacity revision 2 — Ubuntu preparation, 1 December 2026

The [verified first native refusal](2026-12-01-lookup-metadata-vehicle-results.md)
now has a bounded source correction. The parser cap changes from 2048 to
2056, matching the observed context and captured libc allocation arithmetic.
The resource request stays 2048 and the accepted complete frame stays exactly
56 bytes. No operation allowlist, path, identity, message pointer, offset,
received-count, alarm, child ownership or cleanup requirement changes.

`metadata_trial.c` differs from the corrected revision-1 source only in its
two help/result revision strings (`lookup-metadata-2`). The shared policy
header supplies the new limit; its C parser body is byte-for-byte unchanged.
The SDK wrapper's function body is unchanged. Four added target assertions
check sizeof(iov_t)=8, context IOV offset=84, context size=92 and resource
requested-capacity offset=8, bringing its SDK assertions to 27. The target
constant array appends these four values for offline review.

The paired pure assessor admits only complete revision-2 success, with the
new bounded maximum. It rejects the actual original failure with its real
statuses and with substituted zero statuses; no old result becomes success.
No old ELF or frozen Chromebook archive is changed. The source client's
binary pin remains historical pending a newly reviewed build; its packager
refuses the changed gate/build-audit mismatch. Its transport tests now use
the active revision-2 gate, and all 23 pass without SSH.

The source-only Ubuntu archive `nbt-lookup-metadata-capacity-prep.tar.gz` is
34819 bytes, SHA-256
`1ddc756902dae1d4447aca27fb5577de73fb3b2d3340501999fab34798e886b5`.
A fresh extraction verifies 33 source pins, 34 ordinary files and nine
directories, with no links or ELF. All 77 host checks pass with no skips:
12 tail-policy, 19 frame/context and 46 controller/callback/reply/assessor.
Six added cases cover the observed bytes at 2056, the next capacity 2057,
continued operation/truncation/context refusal, complete paired success and
preservation of the original failure. These Linux stand-ins do not emulate
QNX redirection or prove that native stat forwarding will succeed.

Run the archive's pinned build_review.sh in Ubuntu. It runs all host checks
before building a new ELF for offline inspection using the existing QNX
Docker image. It additionally saves parser and SDK assembly and SDK
preprocessing. Upload the printed review archive. Do not run the ELF on the
BMW or reuse the old trial; a new pinned Chromebook package follows only
after the owner build/import/assembly review. No milestone-7 edits, native
execution or GitHub push occurred during this preparation.

[Source/test/artifact audit](evidence/2026-12-01-lookup-metadata-capacity-preparation-audit.json)
