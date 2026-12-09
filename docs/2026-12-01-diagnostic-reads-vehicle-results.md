# Reported laptop diagnostics and MOST prerequisites — 1 December 2026

**The owner supplied a Claude report of successful Chromebook-side DME/EGS
reads over ENET/HSFZ, including RPM around 668 at warm idle.** This is new
reported external diagnostic evidence, not a head-unit-native or adapter-free
telemetry result. Live CDS RPM, MOST reads and stable native gauges remain
unverified. No new worker, plugin or HMI operation is authorised by this note.

## Provenance and evidence level

The [original supplied note](evidence/2026-12-01-claude-diagnostic-reads-report.md)
is preserved byte-for-byte: 6252 bytes, SHA-256
`5ce3f08826a64ccbcc2d56fafd16a01e822a63f2a42cd4e0a6a9fab83868324b`.
The owner also supplied Claude's follow-up interpretation in chat. The
[review metadata](evidence/2026-12-01-diagnostic-report-review.json) separates
reported primary-file hashes from independently checked repository facts.

The packet captures, two diagnostic scripts, original console responses and
two DSI libraries described in that note were **not supplied here**. Their
listed SHA-256 values identify claimed files; they have not been independently
verified by this review. The status is therefore **reported successful from
the Chromebook; primary-file review pending**, rather than independently
verified DME/EGS communication. No diagnostic code or capture was replayed.

The report describes a parked, warm-idle B58 M140i, bootmod3 OTS Multimap
Stage 2+ and an MHD flex kit, with bootmod3 closed during the owner's scripts.
It names gateway `192.168.16.102:6801`, head-unit SSH `192.168.16.101`, DME
`0x12`. Earlier project notes list candidate EGS address `0x18`; that address
is not established by a supplied new response frame. Treat this as reported
session topology, not a general replacement for earlier addressing notes:
older notes used `.102` as a laptop address. The note says 2017; the earlier
handover said 2018. No change of vehicle identity/year is inferred here.

## Subsequent primary-file review

The owner has now supplied both scripts and both DSI base libraries. The
[static primary-file review](2026-12-01-diagnostic-primary-review.md) verifies
the two library hashes and the DID-script hash, both sets of fourteen exports,
direct dependencies and selected ABI instruction paths. The memory script's
hash differs from the original claim; its current source still constructs the
five stated single-byte reads. Source inspection confirms the normal read
request lists and EGS address 18; it does not verify actual responses.

The initial missing-file statements above record the earlier report-only
stage. Original response output and packet captures remain absent; actual
vehicle values and ROM remain reported. The [later broker/runtime archive](2026-12-01-dsi-dependencies-review.md) now
closes both named dependency families when the captured socket provider is
explicitly retained. No worker variant is selected or runtime ABI certified.
No original report/hash is overwritten or silently reclassified.

## Reported diagnostic channels

The following values are transcribed from the report, not calibrated or
cluster/logger-verified. Its table contains twelve named channel rows and
thirteen request forms when the two oil-temperature reads are counted.

| Channel | Reported request | Reported warm-idle result |
| --- | --- | --- |
| Ambient pressure | DME `22 4201` | 101.03–101.04 kPa |
| Absolute pressure candidate | DME `22 4205` | 101.21–101.23 kPa |
| Lambda | DME `22 5889` | 1.00–1.02 |
| Ignition timing candidate | DME `22 4A49` | −0.4 to +2.0 degrees |
| Intake air temperature | DME `22 580F` | 36.75 C |
| Rail pressure | DME `22 56D7` | 98.2–100.3 bar |
| Oil pressure | DME `22 586F` | 2.50–2.58 bar |
| Oil temperature | DME `22 4300`; OBD `5C` | 100.55–100.65 C; 103 C |
| Gearbox temperature | EGS `22 DA12` | 42 C |
| Engine speed | OBD `0C` | 667.5–669.5 RPM |
| Coolant temperature | OBD `05` | 100–101 C |
| Voltage | OBD `42` | 14.26–14.32 V |

The cached upstream `gauge_core.c` at previously reviewed commit
`8567abaadd1305965b3ad39e3222575cd49c507d` contains these candidate DID
formulas, including rejection of timing `FFFF`. That cross-check establishes
source conventions, not that the owner's unsupplied script used them correctly
or that every DID has the assumed meaning on this car.

Important interpretation limits:

- Lambda is not a demonstrated AFR value. Converting to AFR requires an
  appropriate stoichiometric ratio for the fuel/blend; do not assume 14.7 for
  the reported ethanol blend.
- A pressure near ambient at idle does not establish pre- versus post-throttle
  sensor location. Keep `4205` labelled as a candidate absolute-pressure
  channel until independent reference/dynamic behavior establishes its role.
  Subtracting ambient alone does not validate a boost gauge.
- Plausibility at idle does not close the earlier timing/sentinel ambiguity
  or validate scaling across load, cadence and operating range. The two oil
  temperature readings differ and are not interchangeable calibration proof.
- An EGS result over HSFZ does not prove EGS reachability over the reviewed
  DME-only MOST tunnel. Adapter-free gearbox temperature is not implemented
  by that path; this is not a universal impossibility claim for every route.

## Reported bootmod3 map/ethanol observations

The note reports direct UDS `23 14 <four-byte-address> 01` reads to DME `0x12`:
map index 3 at `0x4005E006` (owner confirms displayed Map 4), 49 at both
`0x4005E096` and `0x4005E140`, 210 at `0x4005E14A`, and 72 at `0x4005E141`.
The last two meanings are unknown. Both ethanol candidates matching a bm3
49% display does not determine which is the authoritative value.

ROM-marker strings `EPST:R1C9J8B3B` and `R1C900000CHKXA`, marker address
`0x0977FE4C`, and agreement with an `R1C900000` profile are reported rather
than independently checked. Do not generalise these addresses to other
ROMs or enable them solely from a partial version prefix. Exact ROM/profile,
response length and interpretation need primary evidence before reuse.

The two bm3 captures reportedly include dynamic DID definitions and service
`31` routines during connection. Those captured bm3 actions are not evidence
that the full session was read-only or a sequence to copy into our reader.
The owner's own scripts are reported to use `22`, `23` and OBD `01` only;
that request allowlist has not been verified without the scripts. Nothing
here introduces DID definitions, routines, writes or diagnostic execution.

## MOST/DSI prerequisites and runtime separation

The report lists `/opt/sys/bin/most` and two `/opt/sys/lib` DSI variants on
hu-omap, with claimed hashes and dependencies. It reports fourteen required
exports and selected callback offsets in the cpp-ne library. The original
libraries/listings are absent here, so car export/ABI/dependency checks remain
reported, not a new independent library audit.

The cached upstream binder does name fourteen functions, and its reconstructed
header assumes client size 460 and callbacks at +0xCC/+0xD0/+0xD4/+0xDC.
The cached caller requests `DSYSMOSTServer` version 4.5. These are upstream
requirements, not proof of this car's object size, event layout, server
availability or callback behavior. A matching basename or export list is
insufficient to certify ABI compatibility.

The existing [captured runtime audit](2026-11-27-runtime-libraries-review.md)
already verifies GNU libstdc++ plus QNX libecpp in the focused graph. The new
report says cpp-ne DSI needs the distinct `libcpp-ne.so.4`; that dependency
must be checked from its actual ELF before choosing a build/runtime. Keep any
future diagnostic client in a separately reviewed worker process rather than
introducing another C++ runtime into HmiMain3D. No worker is built, loaded or
run by this documentation update; the existing execution pause remains.

## Reconciliation with Claude's follow-up

The [27 November assessment](2026-11-27-shiftdeck-integration-assessment.md)
already supports these corrections, with precise limits:

| Topic | Retained conclusion |
| --- | --- |
| CDS RPM units | Native publisher sends integer RPM JSON after raw/4. Do not divide JSON again. 0..9000 is our current application policy, not the full publisher's numerical range. Fractional host fixtures do not redefine the native format. |
| Unsubscribe | Removal exists; queued/in-flight callback quiescence remains unknown. |
| Message | Actual framework statically supports the dispatch route and 80-byte queue allocation; this is not native delivery/thread/lifecycle proof. |
| Finalizer | Selected base/caller paths do not require changing void to bool; this does not certify every ABI/lifecycle assumption or explain the old shutdown fault. |
| PluginApp size | A 352-byte assert does not describe our opaque 0x200-byte holder/patched-vtable design; do not replace it from an upstream header alone. |

The [Sports Displays comparison](2026-11-27-sports-displays-rpm-observation.md)
did not populate the inspected RPM cache, but its passive observer never
subscribed; it cannot rule out an active CDS route. The [263-name catalogue](2026-11-27-cds-property-catalog.md)
has no explicit boost, lambda/AFR, ethanol or gearbox-temperature property.
That limits the demonstrated catalogue coverage; names alone do not prove
that every field/dynamic property/firmware is incapable of supplying them.

## Development implication

Diagnostics is now the stronger **coverage candidate** for the requested
extended gauges, based on the reported external results. Retain CDS as a
separate optional route. Distinguish external HSFZ validation from a future
adapter-free MOST worker: neither the local head-unit endpoint nor the MOST
path has produced a verified measurement here. An external HSFZ fallback
would not by itself satisfy the everyday no-adapter goal.

ShiftDeck's 24-check host rendering experiment remains reusable supporting
work. BoostDeck's extra channels/imports and native stability need their own
review; this report does not make the larger dashboard ready to install.
Continue offline primary-evidence, DSI ABI/runtime, HMI admission/scan and
recovery review. No new BMW test, HMI exposure or code change follows from
this note. No live head-unit RPM or MOST success is claimed.

## 9 December Linux host gauge replay

The [ShiftDeck host replay](../tools/cds-shift-preview/README.md) passed
its 24 existing checks. Two additional replays used `667.5` and `669.5`
RPM, the endpoints of the warm-idle range reported above. The renderer's
image-model output decoded as `668` and `670`, respectively. Each value
was still displayed at 749 ms after receipt and became `--` at 750 ms.
The receipt timestamp stayed fixed across the polls. Before receipt the
display showed `--`, and a subsequent valid zero displayed `0`.

The range endpoints came from the report. Timing and zero were injected
for the test. The replay checked model output on Linux and did not replay
ENET packets, establish live CDS delivery, or verify pixels on iDrive.
The 750 ms boundary is the existing host renderer setting.

### Public ENET capture replay

The uploaded `enginerpm.pcapng` matches the public ENET tool sample at
commit `c18456e5` byte for byte (28,760 bytes, SHA-256
`4d4beb41633ff565fce758cb5ccc181978608d4ffc1401c0d0b0bc049bb868b1`). Its
22 complete exchanges define `F300` from two bytes of DID `4807` on the
DME, read `F300`, and return the RPM data. The [upstream sensor definition](https://github.com/kaiwen-z/bmw-enet-tool-public-wenz77-on-bimmerforums/blob/c18456e51f93bc27e1e6d213b5e5cc081f070038/src/bmw_enet_tool/sensors.py#L239)
sets the scale to `0.25` RPM per count. The resulting range is 832–852 RPM
across 3.331 seconds, with consecutive reply gaps of 140–190 ms.

All 22 values produced the expected rounded digits in the Linux host
renderer after its 50 ms easing window. The [replay fixture](../tools/cds-shift-preview/public-enet-rpm-events.json)
preserves relative receipt times to the nearest millisecond and uses
simulated callbacks and UI polls. Two appended polls simulate the stream
ending. The last value (`837`) was visible at 749 ms and changed to `--`
at 750 ms. The capture is a public dataset. It cannot verify the owner's
reported OBD `0C` readings, CDS receipt cadence or the iDrive display.

The [standalone browser preview](../tools/cds-shift-preview/visual/index.html)
includes a **Play ENET capture** action. It shows the settled host-renderer
digits at the captured inter-reply intervals after a 500 ms lead-in, then
simulates expiry 750 ms after the final reply. The browser uses the saved
sample data and needs no network or BMW connection. Chromium checks covered
all 22 displayed values, the 749/750 ms expiry boundary, stopping playback,
the original demo and the mobile layout.
