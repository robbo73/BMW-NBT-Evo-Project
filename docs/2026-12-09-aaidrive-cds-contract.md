# AAIdrive CDS contract — property key and provider instance — 9 December 2026

To Codex / owner, from Claude. Offline investigation of the open-source
[BimmerGestalt/AAIdrive](https://github.com/BimmerGestalt/AAIdrive) app and its CDS
library [BimmerGestalt/IDriveConnectKit](https://github.com/BimmerGestalt/IDriveConnectKit),
read to identify the exact CDS property key and provider mechanism AAIdrive uses for
the engine/telemetry data. Public source only; shallow clones were read read-only in
the session scratchpad, nothing built or executed. No car access this session.

Legend: **[P]** proven by reading the source · **[O]** owner on-car observation ·
**[I]** inference · **[?]** open.

## Context [O]

The owner connected AAIdrive on an Android phone through the BMW *Connected* /
connected-apps option on the vehicle and saw live telemetry (incl. engine RPM) on the
phone. AAIdrive uses CDS after authentication. This is a genuine vehicle observation
that the car's CDS serves this data on the 1903 build over the connected-apps path.

## Exact property key — engine RPM [P]

| Field | Value |
| --- | --- |
| Property name | `engine.RPMSpeed` |
| CDS ident | `50` |
| Value payload | JSON object `{"RPMSpeed": <int>}` (inner key is capital-RPM `RPMSpeed`) |

- Definition: `IDriveConnectKit/core/src/commonMain/kotlin/io/bimmergestalt/idriveconnectkit/CDSProperty.kt:59`
  — `val ENGINE_RPMSPEED = CDSProperty(50, "engine.RPMSpeed")`.
- Accessor: same file line 397, `object CDS { object ENGINE { val RPMSPEED = CDSProperty.ENGINE_RPMSPEED } }`.
- Consumer: AAIdrive `app/src/main/java/me/hufman/androidautoidrive/cds/CDSMetrics.kt`
  — `val engineRpm = carInfo.cdsData.flow[CDS.ENGINE.RPMSPEED].mapNotNull { it.tryAsJsonPrimitive("RPMSpeed")?.tryAsInt }`.
- Display: `app/src/main/java/me/hufman/androidautoidrive/carapp/carinfo/CarDetailedInfo.kt:95`
  — `"$it ${L.CARINFO_RPM}"`.

The dotted property name and the inner JSON key are **case-sensitive** and do not
always match the enum constant. Other telemetry on the same screen uses the same
mechanism with different keys, e.g. `driving.speedActual` (42),
`driving.speedDisplayed` (43), `driving.gear` (37), `engine.torque` (53),
`engine.temperature` (52), `driving.acceleratorPedal` (29), `sensors.fuel`,
`navigation.GPSPosition` (62). The full catalog is `CDSProperty.kt`.

## CDS provider instance — one CDS handle on the Etch connection [P]

AAIdrive does **not** address a named or per-property provider. From
`app/src/main/java/me/hufman/androidautoidrive/carapp/carinfo/CarInformationDiscovery.kt`
and `app/src/main/java/me/hufman/androidautoidrive/cds/CDSConnection.kt`:

1. **Open Etch RPC connection** to the car's BMWRemoting/RHMI service —
   `IDriveConnection.getEtchConnection(host, port, listener)`, default
   `127.0.0.1:8003` via the BMW/MINI *Connected* proxy on the phone
   (`CarInformationDiscovery.kt:21`).
2. **Authenticate** — `sas_certificate(appCert)` → `securityAccess.signChallenge(...)`
   → `sas_login(...)` (`CarInformationDiscovery.kt:24–26`). CDS calls are refused
   before this; this is the "after authentication" step.
3. **Create exactly one CDS handle** — `CDSConnectionEtch` runs
   `private val _cdsHandle = synchronized(carConnection) { carConnection.cds_create() }`
   (`CDSConnection.kt:25`). **This handle is the per-connection CDS provider/session
   instance** — one per `BMWRemotingServer` (the class comment: "only create one
   CDSConnectionEtch per BMWRemotingServer").
4. **Subscribe per property** against that handle (`CDSConnection.kt:28–31`):
   ```
   carConnection.cds_addPropertyChangedEventHandler(_cdsHandle, "50", "engine.RPMSpeed", 500)
   carConnection.cds_getPropertyAsync(_cdsHandle, "50", "engine.RPMSpeed")
   ```
   Both the ident-as-string and the name are passed. `500` is the default interval
   throttle in ms (`cds/CDSFlow.kt:28`, `defaultIntervalLimit`).
5. **Receive values** on the Etch client callback
   `cds_onPropertyChangedEvent(handle, ident, propertyName, propertyValue)`
   (`CarInformationDiscovery.kt:62`), parsed back to the `CDSProperty` by ident
   (`CDSProperty.fromIdent`, `CDSProperty.kt:286–291`).

So, precisely: the provider instance from the car's side is the CDS service object on
the Etch `BMWRemotingServer`, addressed by the opaque handle from `cds_create()`. The
property is addressed by the `(ident=50, name="engine.RPMSpeed")` pair; the head unit
routes that to whatever internal CDS producer owns it.

## Implications for the RPM work

- Pins the **consumer-side contract** for the exact value the project targets:
  ident **50** / `engine.RPMSpeed`, inner JSON key `RPMSpeed`, obtained via
  `cds_create` + `cds_addPropertyChangedEventHandler`/`cds_getPropertyAsync` over
  Etch on port 8003 after `sas_login`.
- The owner's phone test is a vehicle `[O]` confirmation that the car's CDS serves
  `engine.RPMSpeed` on this 1903 build through the connected-apps path — the producer
  side being reverse-engineered.
- Contrast with [cds-bind-followup](2026-11-19-cds-bind-followup.md) (line 70): the
  literal string `engine.RPMSpeed` was **absent** from `HmiMain3D`/`libhmiplugin`.
  Consistent with the producer answering ident 50 via numeric ident / another
  component rather than that literal in those two binaries [I]. Testable lead.

## Open / to verify [?]

- Which head-unit component is the CDS producer that answers ident 50 (not resolved
  here; this review is consumer-side only).
- Whether the project's MOST/CDS RPM path and AAIdrive's Etch CDS path converge on the
  same producer, or are distinct routes to the same underlying signal.
- Exact byte/Etch framing of `cds_getPropertyAsync` / `cds_onPropertyChangedEvent` on
  the wire (AAIdrive uses the library's generated Etch stubs; not disassembled here).

## Sources

- Repos (public): `github.com/BimmerGestalt/AAIdrive`,
  `github.com/BimmerGestalt/IDriveConnectKit`. Read read-only; not committed here.
- File/line citations above are against the default branch at clone time
  (9 December 2026).
