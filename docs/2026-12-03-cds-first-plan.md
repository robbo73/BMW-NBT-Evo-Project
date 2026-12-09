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

The first native milestone is a stable minimal CDS client and a verified
`engine.RPMSpeed` callback. Boost/AFR/gearbox-temperature coverage and MOST
integration stay secondary.

Stay on Ubuntu; no BMW connection is needed for the current review. Preserve
the existing Android Auto path. HMI/plugin activation and standalone loading
tests remain paused. Findings stay local until the requested end-of-day update.

## 9 December — Connected Apps RPM observation

The owner paired through BMW Connected Apps and observed `engine.RPMSpeed`
in AAIdrive's Car Data Report. The value initially read `667` and then
varied between `656` and about `667` at idle. This is the first owner
observation of changing CDS RPM on this car. The reading is reported from
the display; there is no timestamped capture or simultaneous cluster
comparison. AAIdrive reads integer RPM from this CDS property in the
[released client](https://github.com/BimmerGestalt/AAIdrive/blob/1.4.4/app/src/main/java/me/hufman/androidautoidrive/cds/CDSMetrics.kt#L269-L271).

This establishes live delivery through the Connected Apps client in the
observed session. The custom native callback, startup and shutdown still
need their own vehicle test. The native discovery and independent rollback
requirements in the [trial plan](2026-12-08-discovery-scan-and-trial-plan.md)
are still open.

### Car Data Report screenshots

The owner's screenshots show these displayed values. The screenshot is
a point-in-time check for the additional channels. Their update cadence
and agreement with independent instruments remain unmeasured.

| Property | Displayed value | Interpretation |
| --- | --- | --- |
| `engine.RPMSpeed` | `649` | RPM. Additional snapshot alongside the earlier changing readings. |
| `engine.temperature` | `{"engine":60,"oil":61}` | Distinct engine and engine-oil temperature fields. |
| `engine.torque` | `4` | AAIdrive presents the field as Nm. |
| `driving.gear` | `3` | AAIdrive maps this code to Park. |
| `driving.mode` | `3` | AAIdrive labels this code Comfort. |
| `sensors.battery` | `24` | AAIdrive interprets this field as accessory-battery level and displays it as a percentage. |
| `sensors.batteryTemp` | `null` | No value in this snapshot. |

The app's [CDS conversions](https://github.com/BimmerGestalt/AAIdrive/blob/1.4.4/app/src/main/java/me/hufman/androidautoidrive/cds/CDSMetrics.kt)
and [display formatting](https://github.com/BimmerGestalt/AAIdrive/blob/1.4.4/app/src/main/java/me/hufman/androidautoidrive/carapp/carinfo/CarDetailedInfo.kt)
inform the interpretations. The screenshots also report HMI type `BMW ID6L`,
role `HU`, and display `1280 × 480`, matching the dashboard preview's
reference resolution. The full displayed HMI version is
`NBTevo_ID5_1903_Release ID5_1903-490-1837J Build 41 - Rev:202901 2018-11-06 15:08:08`.

## AAIdrive reference for CDS discovery

[CarInformationDiscovery](https://github.com/BimmerGestalt/AAIdrive/blob/1.4.4/app/src/main/java/me/hufman/androidautoidrive/carapp/carinfo/CarInformationDiscovery.kt#L30-L54)
reads RHMI capabilities, including display size and HMI version, and
establishes a CDS connection. The capability table describes the head
unit. The source selects CDS properties by known identifiers and names
and checks their availability through actual subscriptions.
[CDSConnectionEtch](https://github.com/BimmerGestalt/AAIdrive/blob/1.4.4/app/src/main/java/me/hufman/androidautoidrive/cds/CDSConnection.kt#L24-L39)
creates the CDS handle, adds the property-changed handler and issues an
initial async get. Callbacks are decoded as property-tagged JSON objects.
The provider can also deliver an existing value to a new listener, so
the first response alone does not establish freshness.

IDriveConnectKit defines RPM as `CDSProperty(50, "engine.RPMSpeed")`.
AAIdrive sends both strings (`"50"` and `"engine.RPMSpeed"`) on subscribe
and initial get, then decodes the integer under `RPMSpeed` in the callback
JSON. Its default 500 ms subscription interval is a requested throttle.
The actual refresh cadence on this car remains unmeasured.
[Property definition](https://github.com/BimmerGestalt/IDriveConnectKit/blob/main/core/src/commonMain/kotlin/io/bimmergestalt/idriveconnectkit/CDSProperty.kt#L59)
[Subscription calls](https://github.com/BimmerGestalt/AAIdrive/blob/1.4.4/app/src/main/java/me/hufman/androidautoidrive/cds/CDSConnection.kt#L24-L39)
[Throttle](https://github.com/BimmerGestalt/AAIdrive/blob/1.4.4/app/src/main/java/me/hufman/androidautoidrive/cds/CDSFlow.kt#L28-L39)

AAIdrive's [Car Info app](https://github.com/BimmerGestalt/AAIdrive/blob/1.4.4/app/src/main/java/me/hufman/androidautoidrive/carapp/carinfo/CarInfoApp.kt#L107-L128)
registers its UI over the phone's existing RHMI connection. It does not
exercise scanning from `rw/Plugins` or initialize the native CDS test
application. Its subscribe/get sequence is a behavioral reference for
the native app; its remote app registration and listener cleanup use a
different lifecycle.

A follow-up could use the existing read-only native observer with the
same HmiMain3D instance at idle, first with AAIdrive disconnected, then
while its report shows changing RPM. Compare property presence, proxy
validity and raw values in the inspected provider. A change would link
phone activity to that observed native path. An unchanged snapshot would
leave shared provider scope unverified. This diagnostic check does not
require exposing a trial plugin or restarting HMI.

### AAIdrive connected versus disconnected native-cache observation

The owner captured the connected state first and the post-disconnect
state second. Both reports were named `aaidrive-off.json`. The sample
monotonic times distinguish the earlier (`714869.528…`) and later
(`715108.898…`) reports. Both completed on PID `278582` with identical
library mappings, provider `0xa2f3188` and proxy `0xa5e2520`. The
mappings-only report matched both captures and read zero process bytes.

| Phone state | Provider map nodes | `engine.RPMSpeed` entry | Proxy status | Cache samples |
| --- | ---: | --- | --- | --- |
| Connected (earlier) | 25 | Absent | Invalid | Three raw zeros, all `cached_rpm=null` |
| After disconnect (later) | 46 | Absent | Invalid | Three raw zeros, all `cached_rpm=null` |

Capture SHA-256 values in that order are
`4829e17ba5ac1f52274df7d75ab8a27952572fe162a8ffab0c14d442d667b1b1` and
`f555005c9e58ed0e1db0799cb280c9bdd309bbac3cbbd55425ab165a49a611f1`.
The observed map grew, but which keys were added and what caused the
change were not established. The connected observation did not show
an RPM entry or a valid value in this particular provider. The snapshots
do not identify the phone client's backing path. There is no synchronized
phone sample from the instant of the observer reads, and the disconnected
snapshot is not a pre-connection baseline. The earlier live phone result
and the pending native callback trial remain distinct.

### Phone remoting entry point and CDS session

In the saved `libhmiremoting.so` (`f5e0c7e7…`), the stock
`CRemotingServiceSession` constructor calls `hmiplugin::getCarDataServer`
at `0x2ed7b8` and stores the returned cache record at `+0x148`. The
resolver is scoped to the calling thread's plugin context. The remote
CDS methods dereference the record's interface at `+8`. On the
`CCarDataMainProvider` vtable, the slots used by `cds_create`,
`cds_addPropertyChangedEventHandler` and `cds_getPropertyAsync` resolve
to `openSession`, `bindProperty` and `getPropertyValue`, respectively.
`_openSession` (`0x19b838`) allocates and records a
`CCarDataProvider2` per event-handler key when it does not already exist.

The existing cache observer identifies the registered main provider
and samples its RPM proxy. It does not enumerate the per-client sessions
or their subscriptions. Thus the phone and native APIs use the same
interface family in the stock code. A shared runtime provider instance and
the source of the phone's RPM remain unverified.

### Where the phone subscription lands

In the same saved library, `CCarDataMainProvider::bindProperty`
(`0x19ae40`) resolves the session handler. `_bindProperty` (`0x19a7a8`)
calls `CCarDataProvider2::bindPropertyChangedEvent` (`0x19819c`), which
records the subscription in the session's map at `+0x58`. On first bind
for a key in that session, it calls the main provider's `handleBindProperty`
(`0x19cfa0`). Once the provider's access check succeeds, it calls
`getProperty` (`0x19a52c`) against the main provider's property map at
`+0x20`. That lookup uses the property factory when the key is missing.

The saved Etch server wrapper identifies the two inputs as `propertyName`
and `ident` in its validation strings. In the bind call at `0x2d4278`, the
wrapper converts `propertyName` to the narrow string used for provider
lookup and passes `ident` separately as a wide string. The get call at
`0x2d4824` uses the same argument split. The native lookup key for the
phone's request is therefore `engine.RPMSpeed`. The phone supplies this
string, so its absence from the literals in HmiMain3D or libhmiplugin gives
no evidence for numeric lookup. `cds_create()` returns an opaque session
handle. Identifying the backing main provider in the running car requires
following the remoting session's resolved interface.

A successful bind of `engine.RPMSpeed` on the same main provider reaches
the map already inspected. The remaining offline check is to locate the
active remoting session in the saved firmware and determine how to compare
its resolved main provider with the observer's provider. If the saved code
supports a bounded read-only observation, compare the two provider instances
and the RPM subscription in a capture synchronized with a changing phone
RPM reading. Session identities and unrelated payloads are unnecessary for
this comparison.
