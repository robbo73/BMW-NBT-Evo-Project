# AAIdrive connection and first-RPM-request trace — 12 December 2026

To Codex / owner, from Claude. Offline, read-only source trace of how AAIdrive
signals a connection, where its Etch endpoint comes from, and who creates the CDS
session and sends the first `engine.RPMSpeed` request. Pinned revisions: AAIdrive
`1.4.4` (`72534e5`), IDriveConnectKit `0.8` (`95492b0`).

Review note (2026-12-12): the core AAIdrive citations below were spot-checked
against the public AAIdrive tree at `cc81d8e` (the default branch; the note's own
revision check says the traced files are unchanged from `1.4.4` except
`build.gradle`): `CDSConnectionEtch` calls `cds_create()` in its constructor and
`subscribeProperty` sends `cds_addPropertyChangedEventHandler` then
`cds_getPropertyAsync`; `CarInformationDiscovery` does
`getEtchConnection(host ?: "127.0.0.1", port ?: 8003)` → `sas_certificate` →
`signChallenge` → `sas_login` → `rhmi_getCapabilities("", 255)`; `vehicle.language`
is added at 1000 ms. All confirmed. Citations into the uncloned
`IDriveConnectKitAndroid` and into closed My BMW remain `[?]`.

Legend: **[P]** proven from the pinned source · **[I]** inference · **[?]** can't
be verified from public source. AAIdrive paths are relative to
`app/src/main/java/me/hufman/androidautoidrive/`.

## Short version
- **Signal:** a BMW broadcast, or AAIdrive's own port probe, tells AAIdrive a car
  is reachable.
- **Endpoint:** host and port come from the connection status. `127.0.0.1:8003` is
  only a fallback.
- **CDS session:** `CarInformationDiscovery` opens its own Etch connection and
  creates the CDS handle.
- **First RPM request:** sent later by `CDSConnectionEtch` on that connection, and
  only once a screen asks for RPM.

Biggest gap: the code that reads the BMW broadcast lives in
`IDriveConnectKitAndroid`, a third repo not cloned. That step, and everything
inside My BMW, can't be checked from the pinned sources.

## 1. What signals the connection
Two routes in:
- **Route A, BMW broadcast [P].** The manifest registers `CarConnectionListener`
  for `com.bmwgroup.connected.accessory.ACTION_CAR_ACCESSORY_ATTACHED`/`_DETACHED`
  plus AAIdrive's own `_START`/`_STOP` (`AndroidManifest.xml:1092-1099`). On attach
  it starts `MainService` with `ACTION_START` (`CarConnectionListener.kt:27-35`). It
  compares against `IDriveConnectionReceiver.INTENT_ATTACHED`, defined in
  `IDriveConnectKitAndroid` — that it equals the manifest string is `[I]`. The
  code's comment says that on Android 8+ the manifest route does nothing
  (`:15-16`); instead `MainService` subscribes the receiver at runtime
  (`MainService.kt:194`) and registers AAIdrive with the Connected app via its
  START/STOP intents (`MainService.kt:210-223`), and sends Bluetooth UUID requests
  that a comment says "should trigger [the Connected app] to connect to the car"
  (`MainService.kt:91-104`).
- **Route B, AAIdrive probes for itself [P].** `CarProber` tries TCP ports
  4004–4008 on `127.0.0.1` (the "local BCL tunnel"), plus any IPs in settings
  (`CarProber.kt:21, :28-49, :87-96`). On an open port it connects over Etch and
  logs in with the bmw/mini/j29 certificate (`:130-143`), reads `hmi.type`
  (`:142-171`), and records brand/host/port with `IDriveConnectionStatus.setConnection`
  (`:194-197`). A keepalive `ver_getVersion` resets the status if the car stops
  answering (`:56-65, :184-192`).

The gate in `MainService.combinedCallback` (runs on connection/security/settings
change, `:114-123`): requires both a car connection and a connected security
service (`:302`), waits 1.5 s (`STARTUP_DEBOUNCE`, `:44, :309-317`), calls
`startCarCapabilities()` (`:334`) which binds `CarInformationDiscoveryService`
(`:464-466`); the bind intent carries `EXTRA_BRAND/HOST/PORT/INSTANCE_ID`
(`:376-393`). In the module service: `onBind` → `setConnection(intent)` into a new
`IDriveConnectionReceiver` (`carapp/CarAppService.kt:42-46, :83-85`); `startThread()`
re-checks connected status and security before running `onCarStart()` (`:90-102`).

## 2. Where the Etch endpoint comes from
- **The call [P]:** `IDriveConnection.getEtchConnection(iDriveConnectionStatus.host
  ?: "127.0.0.1", iDriveConnectionStatus.port ?: 8003, carappListener)`
  (`carapp/carinfo/CarInformationDiscovery.kt:21-22`).
- **What it builds [P]:** `tcp://host:port?Packetizer.maxPktSize=8388608&TcpTransport.noDelay=true`,
  waiting up to 4 s (`IDriveConnectKit/core/src/jvmMain/.../IDriveConnection.kt:12-27`).
- **Host/port source:** Route B — the probe result, the first of 4004–4008 that
  logged in `[P]`. Route A — whatever the receiver reads from the broadcast/bind
  intent; the parsing is in `IDriveConnectKitAndroid` `[?]`.
- **Correction:** 8003 is only the `?:` fallback when no port is set `[P]`, not the
  default (corrects the 9 December contract note).

## 3. Who creates the CDS session and sends the first RPM request
All on the discovery service's `CarThread` `[P]`:
1. Connect and log in: `sas_certificate` → `securityAccess.signChallenge` →
   `sas_login` (`CarInformationDiscovery.kt:19-28`). Certificate is `cdsbaseapp`
   if bundled, else `smartthings` (`CarInformationDiscoveryService.kt:33-36`).
2. Capabilities: `rhmi_getCapabilities("", 255)` (`:30-31, :35-36`).
3. Create the CDS session: `CDSConnectionEtch(carConnection)` constructor calls
   `cds_create()` (`CarInformationDiscovery.kt:32`; `cds/CDSConnection.kt:25-26`).
   The calls are defined in `IDriveConnectKit/idriveconnectkit-etch/BMWRemoting.etch`
   (Java stubs generated at build, not in the tree).
4. Hand the connection to the shared store (`CarInformationDiscoveryService.kt:27-31`
   → `CarInformation.kt:172-173`). Setting the connection replays every property
   that already has a listener (`CDSConnection.kt:70-78, :167-168`); those tasks run
   only after `onCarStart` returns and the Looper starts (`CarThread.kt:26-33`).
5. **The first CDS requests are not RPM.** The always-present listeners are
   `vehicle.language` at 1000 ms (`MainService.kt:129`) and a cached-key set at 10 s
   (`CarInformation.kt:52-57`, `phoneui/viewmodels/CarDrivingStatsModel.kt:30-50`) —
   which does not include RPM.
6. **The first RPM request** goes out when the first RPM listener exists: at step 4
   if a screen was already listening; otherwise when the phone Car Data Report
   becomes active (`cds/CDSLiveData.kt:56-60`) or the car view shows a Driving/Sport
   page (`carapp/carinfo/views/CarDetailedView.kt:42-49`).
7. **On the wire:** `CDSConnectionEtch.subscribeProperty` sends
   `cds_addPropertyChangedEventHandler(handle, "50", "engine.RPMSpeed", 500)` then
   `cds_getPropertyAsync` (`CDSConnection.kt:28-31`), on the discovery connection's
   CDS handle, from the discovery thread.

`CarInfoApp` also creates a CDS handle on its own Etch connection
(`carapp/carinfo/CarInfoApp.kt:66, :99`); nothing subscribes RPM through it `[P]`.
So each AAIdrive connection makes at least two CDS sessions, and only the discovery
one carries RPM.

## What can't be verified from public source
- In `IDriveConnectKitAndroid` (public, not cloned): how `IDriveConnectionReceiver`
  reads brand/host/port/instance ID; the value of `INTENT_ATTACHED`; how
  `SecurityAccess` reaches the phone's BMW security service and signs the challenge;
  what `CarAPIAppInfo.announceApp` sends.
- Inside My BMW (closed): whether it still sends `ACTION_CAR_ACCESSORY_ATTACHED` and
  which extras; what it does with AAIdrive's announcement; whether it runs the
  4004–4008 tunnel and how that reaches the head unit; whether it provides the
  signing service (AAIdrive's FAQ says the new Connected app doesn't export it and
  points to Connected Classic, `docs/faq.md:29`; `CarProber.kt:136` refers to an
  optional `cdsBaseApp from MyBMW` certificate).
- On the car side: how the Etch session maps to a remoting session and a CDS scope
  on the head unit — covered by the repo's remoting trace
  ([2026-12-09-remoting-session-cds-path.md](2026-12-09-remoting-session-cds-path.md)),
  not by these sources.

## Relevance to our in-process app
This is the **phone/remote** path (Etch over the BCL tunnel, with `sas_login` and a
certificate). Our own test app runs **in-process inside HmiMain3D** and reaches the
CDS provider through the in-process path (the provider registry / `CLocalCommAdapter`),
not over Etch — so it does not replicate this remote sequence. What this trace
confirms for us: a consumer establishes a session and subscribes; and the first
subscriptions on connect are non-RPM (`vehicle.language`, cached keys). The
in-process bind that populates the value is the subject of the static RE and the
remoting trace, not of these phone-side sources.
