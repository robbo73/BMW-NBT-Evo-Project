# Owner priority: CDS RPM first — 3 December 2026

The owner has explicitly chosen to return to **CDS RPM as the main task**.
MOST/diagnostic work is paused on Codex's implementation path. A separate,
bounded offline MOST schema/correlation review can be given to Claude while
Codex works on CDS. Existing MOST source, evidence and passing host results
are preserved; they are not prerequisites for the next CDS review.

## Telemetry source for each gauge

Use CDS for every signal it can supply on the M140i. For a signal CDS cannot
supply, investigate MOST and verify delivery on this car before using it in
the dashboard. A property listed in the [CDS catalogue](2026-11-27-cds-property-catalog.md)
is a candidate for a live test. RPM is the first such test. Boost and AFR are
candidates for MOST diagnostics. Defer the gearbox-temperature gauge until
the rest of the dashboard works. The laptop's ENET read reached the EGS and
returned 42 °C at idle. In iDriveDeck revision `8567aba`, BoostDeck skips
the gearbox-temperature DID when using MOST. ENET is the verified route for
this car. An optional later test can revisit adapter-free coverage.

## Existing CDS position

- The native `engine.RPMSpeed` bind and initial async-get have distinct traced
  paths. The [prepared candidate](2026-11-20-initial-get-build-review.md)
  already subscribes and invokes async-get, but has not demonstrated stable
  HMI initialization or a live RPM callback. No periodic polling was added.
- Passive off/idle/Sports Displays observations found an absent RPM property
  and invalid cache in the inspected provider. Those readers did not bind or
  fetch; these observations do not rule out an active CDS client.
- Actual framework removal exists; callback quiescence, delegate lifetime
  and native threading still need review. JSON is already integer RPM; it
  must not be divided by four again. Receipt time is not producer freshness.
- The [eight-library dependency audit](2026-11-27-runtime-libraries-review.md)
  is complete for the focused probe graph. It explains the second runtime's
  inclusion, not the crash. Do not re-collect those files or repeat dlopen.
- [Existing HMI bindings](2026-11-30-runtime-binding-vehicle-results.md) and
  the [empty managed-record baseline](2026-11-30-managed-record-vehicle-baseline.md)
  are recorded; stable custom app admission/loading and recovery remain open.
  The failed standalone probe and earlier absent custom HMI mapping remain
  separate observations, not one proven failure mechanism.

## Main work sequence

The [saved-candidate/framework follow-up](2026-12-03-cds-candidate-lifecycle-review.md)
now confirms the full candidate is not RPM-only and that base onFinalize is
an empty hook, distinct from the framework's stop/destruction machinery.
The follow-up resolves the nominal order: onFinalize runs before the handler
stop request; the completion Runnable signals the stop semaphore. Connector
shutdown and actual callback quiescence remain the next lifecycle questions
before preparing a minimal source derivative. No native command follows.

1. On Ubuntu/offline, revisit the existing CDS candidate's minimal native
   initialization path, actual framework contract and unresolved loading/
   admission problem. Reuse the saved artifacts and captures.
2. Review subscription plus one initial async-get, callback ownership,
   handler removal and shutdown. Define explicit logging for successful
   initialization, attempted requests, returned error payloads and valid RPM.
3. Prepare any necessary source/build change for offline review. Do not
   assume a successful wrapper return means an accepted bind or live data.
4. Only after the loading/lifetime and recovery gates are addressed, prepare
   a concrete controlled vehicle trial to observe CDS RPM and compare it with
   the cluster. No new car command is supplied by this priority change.

The first milestone is a stable minimal CDS client and a verified
`engine.RPMSpeed` callback. Boost/AFR/gearbox-temperature coverage and MOST
integration stay secondary. CDS availability on this car remains unverified;
the priority choice is not a guarantee that it will deliver RPM.

Stay on Ubuntu; no BMW connection is needed for the current review. Preserve
the existing Android Auto path. HMI/plugin activation and standalone loading
tests remain paused. Findings stay local until the requested end-of-day update.
