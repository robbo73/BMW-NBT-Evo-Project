# Complete stat frame: owner Ubuntu review — 30 November 2026

The owner archive passes source/output integrity, saved host-test log and
QNX assembly inspection. All 29 host tests passed without skips, and all
23 SDK layout/constant checks agree. The candidate parser and SDK boundary
are now reviewed; no repeat build is needed for this source version.

## Exact archive and correspondence

`nbt-lookup-stat-frame-review.RzPQ3W.tar.gz`, 44875 bytes, SHA-256:

```text
5290d8a2c8271c9ee8270c9f42c95c1ad6d573dd8fff027ce99ecdf2047d7d2f
```

Exactly 22 ordinary files and five directories were accepted, without links
or unexpected members. All 11 source and 21 output pins match. Source and
preparation bytes equal the frozen delivery; tool sources also match the
local repository. Both saved test logs match their pinned test names:

| Owner result | Verified output |
| --- | --- |
| Operation policy | 12 passed, no skips, 0.034 seconds |
| Frame/context policy | 17 passed, no skips, 0.047 seconds |
| Python / target compiler | 3.8.10 / QNX ARM GCC 4.9.4 |
| SDK checks / constant words | 23 / 23 |
| Target ELF | None |

Saved outputs and their consistency were inspected. The owner's build was
not repeated or directly observed by this review. No uploaded ARM code or
QNX library was executed or loaded. Original SDK preprocessing/macros and
assembly remain outside Git; the [derived audit](evidence/2026-11-30-lookup-stat-frame-ubuntu-audit.json)
records hashes and inspection results for the local end-of-day update.

## Generated-code checks

The 92-byte SDK table confirms the selected header layout, type 0x100,
stat type 0x104/size 8, COMBINE_CLOSE subtype 1 and eight-byte alignment.
Its dispatcher fields are copied msglen +32, message pointer +52,
allocated capacity +68 and offset +76.

Assembly inspection confirms:

- Null, exact 56-byte copied length, capacity limit 2048 and copied length
  strictly below capacity are checked before the first header load.
- Header fields are read bytewise at offsets 0–7 and 20–39. Reply limits,
  key and handle at 8–19 remain opaque. No input-buffer store is generated.
- The validated path length is 1. The operation policy receives the path
  pointer at +40, operation pointer at +48 and operation length 8, excluding
  any appended operation. Its only call is the reviewed nbt_stat_policy.
- The context layer checks pointer identity/null, zero context offset and
  nonnegative count, then branches to the frame policy.
- The SDK wrapper guards null context before accessing the four verified
  fields, passes them to that context layer, and never accesses srcmsglen.
- The separately emitted tail-policy assembly is byte-identical to the
  previous verified owner operation-policy assembly.

These are checks of the compiled candidate and its interfaces. They do not
establish that the car delivers this exact 56-byte stat profile or that a
link reply successfully forwards the combined request.

## Next bounded scope

Integrating the reviewed validator into a separate inert dummy metadata
trial is the next preparation. That integration, capture profile and actual
target executable need review before a new vehicle run. The proven
ordinary-open executable remains unchanged. No new car command is supplied
by this assembly result.

Native metadata framing/forwarding, directory enumeration, HMI scan and
recovery, forced-death/emergency behavior and XML/resource admission remain
unverified. No manifest, custom library, HMI restart or CDS/RPM request was
introduced. Milestone-7 and hidden candidates remain unchanged. No GitHub
push occurred; changes are retained for the end-of-day consolidation.

Follow-up: the [separate dummy metadata preparation](2026-11-30-lookup-metadata-trial-preparation.md)
now integrates this unchanged validator, adds stat identity/refusal controls
and bounded post-detach frame diagnostics, and passes 70 combined host
checks. The new target build and its independent review remain pending;
no native metadata success or HMI result is inferred.
