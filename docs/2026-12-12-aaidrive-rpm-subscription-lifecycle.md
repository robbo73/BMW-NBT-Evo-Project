# AAIdrive `engine.RPMSpeed` subscription lifecycle — 12 December 2026

To Codex / owner, from Claude. This note traces, in source, when AAIdrive
subscribes to `engine.RPMSpeed`, what removes or recreates that
subscription, and whether a screen can keep showing a cached RPM. It is
then read against two derived audits of the owner's 12 December captures:
one with AAIdrive running, one with AAIdrive in the background.

This was an offline source read only. Both public repos were cloned on the
host into the session scratchpad. They were not built or run, and are not
committed here. There was no car access.

Legend: **[P]** proven by reading the source · **[O]** owner on-car
observation, here as recorded in the derived audits · **[I]** inference ·
**[?]** open.

## Revisions

| Repo | Revision | Commit |
| --- | --- | --- |
| [BimmerGestalt/AAIdrive](https://github.com/BimmerGestalt/AAIdrive) | tag `1.4.4` | `72534e5d6bd801ff98476383d3aa7cebbfc1a6f5` (2026-07-18) |
| [BimmerGestalt/IDriveConnectKit](https://github.com/BimmerGestalt/IDriveConnectKit) | tag `0.8` | `95492b06d43c06c7b7f322001c4dc636c2cecf28` (2025-03-07) |

- **Dependency.** AAIdrive `1.4.4` requests the published Maven package
  `io.bimmergestalt.idriveconnectkit:idriveconnectkit:0.8`
  (`app/build.gradle:322`).
  - That this package was built from tag `0.8` is **[I]**: the published
    package can't be checked offline.
  - Test builds pin `0.7` (`:324`).
  - `IDriveConnectKitAndroid:0.7` (`:323`) is a separate repo and was not
    cloned.
- **Correction to the 9 December note.** The
  [9 December CDS contract note](2026-12-09-aaidrive-cds-contract.md) read
  the default branch, not `1.4.4`. That branch was most likely `cc81d8e`
  (newest commit 2026-11-19) **[I]**.
  - Between `1.4.4` and `cc81d8e`, the only change that touches the files
    traced here is in `app/build.gradle`: the target SDK version and
    donation flags.
  - So the 9 December line citations also hold at `1.4.4` **[P]**.

Paths below are relative to `app/src/main/java/me/hufman/androidautoidrive/`
in AAIdrive unless prefixed `IDriveConnectKit/`.

## Two screens, one car subscription [P]

- **"Car Data Report" is the phone screen.**
  - The pane is `txt_cds_view`
    (`app/src/main/res/layout/fragment_car_advancedinfo.xml:17`).
  - It is drawn by `phoneui/fragments/CarAdvancedInfoFragment.kt`, with RPM
    at `:29`.
- **The car-side screen is "Detailed Vehicle Info".**
  - It shows RPM only on its Driving and Sport pages
    (`carapp/carinfo/CarDetailedInfo.kt:222-247`).
  - It opens on Overview, which has no RPM (`:229-234`, `:291-295`,
    `:308`).
- **Both screens use the one global store, `CarInformation.cdsData`**
  (`CarInformation.kt:44`, `:137`).
  - The phone screen reaches it through LiveData.
  - The car screen builds `CDSMetrics` on a new `CarInformation()` object
    (`carapp/carinfo/CarInfoApp.kt:86-89`, `cds/CDSMetrics.kt:269`).
  - CarInfoApp also creates and connects a local store
    (`CarInfoApp.kt:64`, `:99`). Nothing subscribes through it, and its
    100 ms interval setting (`:87`) only applies to that unused local
    store.
- **The global store's car connection is the CarInformationDiscovery one.**
  - The path is `carapp/carinfo/CarInformationDiscoveryService.kt:27-37`
    → `CarInformation.kt:172-173`
    → `carapp/carinfo/CarInformationDiscovery.kt:30-33`.
  - Requests are posted asynchronously to that service's thread.
- **Subscribe.** The first app listener sends
  `cds_addPropertyChangedEventHandler`, then `cds_getPropertyAsync`
  (`cds/CDSConnection.kt:28-31`).
  - The interval is 500 ms (`cds/CDSLiveData.kt:34`, `cds/CDSFlow.kt:28`).
  - Later listeners are only counted. The request is sent again only if a
    listener asks for a faster interval (`CDSConnection.kt:93-99`,
    `:172-175`).
- **Unsubscribe.** It is sent only when the last listener goes
  (`:182-188` → `:35-38`).
  - It reuses the same CDS handle.
  - It doesn't close the CDS handle or the Etch session.

## When each screen subscribes and unsubscribes [P]

**Phone.**
- It registers in `onViewCreated` (`CarAdvancedInfoFragment.kt:78-80`).
- It is only live while the fragment's view lifecycle is at least
  STARTED:
  - subscribe: `onActive` (`CDSLiveData.kt:56-60`);
  - unsubscribe: `onInactive` (`:62-65`).
- So it unsubscribes when:
  - the phone screen locks or turns off;
  - the app goes to the background;
  - the user leaves the Car Info page.
- It stays subscribed while the pane is hidden: hiding it
  (`app/src/main/res/layout/fragment_carinfopage.xml:55`) doesn't stop the
  fragment.

**Car.**
- It subscribes when the focus callback fires with `true` and cancels all
  its work when it fires with `false`
  (`carapp/carinfo/views/CarDetailedView.kt:32-38`, `:42-75`).
- That callback is the HMI focus event `1`, with argument `4` as the focus
  flag
  (`IDriveConnectKit/core/src/commonMain/kotlin/io/bimmergestalt/idriveconnectkit/rhmi/RHMIState.kt:33-34`).
  Despite the parameter name `visible` in AAIdrive, it reports focus, not
  visibility.
- A page change restarts the page's fields (`collectLatest`,
  `CarDetailedView.kt:49`). Moving to a page without RPM removes the RPM
  listener.

## What removes or recreates it while a screen stays open

| Path | Effect on the car-side subscription | Label |
| --- | --- | --- |
| Phone fragment stops (lock, screen timeout, background, page change) | Removed, unless the car screen also shows RPM | [P] |
| Car screen loses focus without leaving (e.g. a popup) | Removed if it was the last listener; re-added on refocus | mechanism [P]; whether NBT sends this [?] |
| Car page changed to or from Driving/Sport | Removed or re-added | [P] |
| Etch error inside the car view's coroutines | `CarDetailedView` uses a `CoroutineScope` with a plain `Job` (`:20`). By standard coroutines behaviour, one failing child cancels the whole scope. That removes its listeners, later `onShow` launches do nothing, and the car list freezes on its last values | [I] |
| A CDS subscribe or unsubscribe call fails | Calls run as tasks posted to the discovery thread (`CarInformationDiscoveryService.kt:28-29`, `CDSConnection.kt:59-66`). A failure there escapes the safety wrapper's try/catch (`:85-90`, `:102-107`) and can stop that thread (`CarThread.kt:26-43`). The session may stay open while no new requests are sent | [I] |
| Car disconnect, then reconnect | Stop calls `onDestroy` (`CarInformationDiscovery.kt:67-72`; `carapp/CarAppService.kt:67-70`, `:114-134`). Start makes a new CDS handle and re-sends every property still listened to (`CDSConnection.kt:70-78`). A property already unsubscribed is not re-sent (`:111`). This would normally change the session count | [P] |

It is also open **[?]** what happens to the old car view's listeners after a
reconnect. Nothing calls `onHide` on the old view. Whether its coroutines
are cancelled on the dead thread's dispatcher depends on coroutines `1.6.0`
internals (`build.gradle:5`), which weren't checked.

## Can a cached RPM stay on screen?

- **Phone: yes, with nothing marking it stale [P].**
  - The text is rebuilt from the stored value, `cdsData[key]`, not from the
    event payload (`CarAdvancedInfoFragment.kt:100-106`).
  - The store keeps values after unsubscribe (`CDSConnection.kt:182-189`).
    `clear()` (`:159`) has no caller in the main sources.
  - When the screen comes back, the cached value is redrawn at once
    (`CarAdvancedInfoFragment.kt:83-87`, `CDSLiveData.kt:58`).
  - A 500 ms debounce with no trailing redraw
    (`CarAdvancedInfoFragment.kt:64-69`) can leave the screen showing a
    value older than the last one received.
- **Car: usually not, apart from the frozen case.**
  - On re-show, the list is cleared (`CarDetailedView.kt:64`) and each cell
    starts blank (`:54-55`) **[P]**.
  - A cached value is replayed only if another listener for the property
    is already registered (`CDSConnection.kt:173`, `:177-179`) **[P]**. For
    example, if the phone screen is active, the car shows the cached RPM
    straight away.
  - In the dead-scope case above, the car list keeps the last values
    pushed to it **[I]**.

## Against the owner's captures

Two derived audits are on `main`. Each comes from one run of
`capture_pair.sh`, in one HMI process: a subscription count, then 10 value
samples 0.5 s apart, then a second subscription count. The raw reports are
kept out of Git; each audit records their sizes and SHA-256. Both were
produced by the same tool versions, and those files in this repo hash to
the SHAs both audits record:

| Tool | SHA-256 |
| --- | --- |
| `tools/native-cache-reader/nbt_native_cache.py` | `be662761…` |
| `tools/native-cache-reader/remoting_scope.py` | `70ae50ac…` |
| `tools/rpm-value-observer/rpm_value_series.py` | `84ef1e26…` |

| | AAIdrive running | AAIdrive in the background |
| --- | --- | --- |
| Audit | [`2026-12-12-cds-aaidrive-running-audit.json`](evidence/2026-12-12-cds-aaidrive-running-audit.json) | [`2026-12-12-cds-value-and-subscription-audit.json`](evidence/2026-12-12-cds-value-and-subscription-audit.json) |
| HMI PID | `274486` | `290871` |
| AAIdrive state (owner-stated) | Running, Car Data Report in the foreground | In the background |
| Scope `0x3a96a68` sessions, before → after | 7 → 7 | 7 → 7 |
| Scope `0x3a96a68` RPM subscriptions, before → after | **1 → 0** | **0 → 0** |
| Main provider | `0xa5d9128` | `0xa2398b8` |
| `engine.RPMSpeed` on the main provider | Found, enabled; subscribed, bound and handler count all 0 | Same |
| Value series (10 samples, ~4.9 s) | All valid, 658–671 RPM, changing | All valid, 655–672 RPM, changing |
| Cluster agreement | By eye only [O] | By eye only [O] |

**Two different HMI processes.** The two sets have different PIDs, so they
are separate HMI sessions. Within each set, all three reports share one
PID. Scope address `0x3a96a68` appears in both sets, but the main provider
address differs. PIDs are not time anchors on this unit: `274486` was also
the PID after the 4 December restart, so it has been reused across boots
([10 December handoff §3.5](2026-12-10-trial-a-discovery-and-recovery-handoff.md)).

In both audits every tool flag stays false:
`live_cds_callback_verified`, `delivery_to_our_app_verified` and
`cluster_agreement_verified_by_tool`. `freshness` is `unverified`.

### (a) AAIdrive in the background: no subscription, value still live [O]

- The scope held 7 sessions and 0 RPM subscriptions before and after
  sampling.
- Throughout, the main provider's stock `CEngineSpeed2` field read valid,
  changing RPM.
- This matches the source **[I]**. Backgrounding stops the phone fragment,
  whose LiveData then unsubscribes (`CDSLiveData.kt:62-65`). With no other
  RPM listener, AAIdrive sends the car-side unsubscribe
  (`CDSConnection.kt:182-188`). For no listener to remain, the car's
  Detailed Vehicle Info screen must not have been showing a page with RPM.

### (b) Across both sets: the value is live with or without a subscription [O]

- In both HMI sessions, the stock field was valid and changing, whether
  the scope's RPM subscription count was 1 → 0 or 0 → 0.
- Within these captures, a CDS subscription is therefore **not** what
  keeps the stock field valid **[I]**. That fits the static finding that
  the getter reads the `CEngineSpeed2` proxy directly
  ([static findings](../tools/native-cache-reader/static-findings.md)).
- This says nothing about delivery to any client, cadence or freshness.
  `live_rpm_verified` stays false.

### (c) The phone's subscription is per session, not on the main provider

- **What each tool reads [P].**
  - `remoting_scope.py` counts an RPM subscription as an `engine.RPMSpeed`
    entry in a remoting session's own CDS provider: the session map at
    provider `+0x3c`, the client's vtable check, then a lookup at client
    `+0x5c` (`tools/native-cache-reader/remoting_scope.py:79-94`).
  - The value tool reads bind state on the **main** provider's property:
    `subscribed` at `+0x68`, `bound` at `+0x69`, and the handler list.
- **What the captures show [O].** In the running set, the scope showed 1
  RPM subscription, while every main-provider read showed subscribed,
  bound and handlers all 0.
- **Reading [I].** The phone's remoting subscription lives in that
  session's client provider. It does not appear as a bind or handler on
  the main provider. That is why the value tool reports `handlers: 0`
  even with a phone subscribed, and why its "bound provider" selection
  never triggers for a phone subscription.
- **Timing caveat [?].** The subscription count was 1 only at the first
  count. The main-provider bind state was read later, during the value
  step, and the second count was 0. The captures don't show the two
  states at the same instant. The per-session reading rests on the tools'
  different read targets, not on a simultaneous observation.

### Running set against the source trace

- A single car-side subscription is expected even with both screens open
  **[P]**.
- A drop from 1 to 0 with 7 sessions before and after fits a normal
  last-listener unsubscribe. No disconnect is needed **[I]**.
- **Open [?].** The owner states the Car Data Report was in the
  foreground. If the phone screen also stayed on throughout, AAIdrive has
  no normal path that removes the subscription **[P]**. The phone
  fragment only unsubscribes when it stops. The remaining explanations
  are:
  - the phone screen locked or timed out during the run;
  - a removal on the head-unit side;
  - the dead-thread or dead-scope cases above;
  - the counting method. `remoting_scope.py` is now in this repo, but per
    its README it has not been validated against the vehicle.
- **Open [?]:** which car page was focused during the run.
- **Open [?]:** whether the session count maps one-to-one to Etch
  connections. AAIdrive opens at least two connections with CDS handles:
  CarInformationDiscovery and CarInfoApp.
- **Open [?]:** when the count reached 0 within the run.
- **Open [?]:** what the phone showed after the drop. It would show the
  cached value either way.
- **Attribution [I].** That the subscription was AAIdrive's comes from
  timing only. `aaidrive_attribution_verified` is false.

**Next test step (only if the owner decides to run it).** Record the
phone's screen and lock state and the car's focused page during sampling.
Take a subscription count partway through the series, not only before and
after.

## Sources

- Public repos cloned on 12 December 2026 into the session scratchpad at
  the revisions above. Read-only, not built, not committed.
- [9 December AAIdrive CDS contract](2026-12-09-aaidrive-cds-contract.md).
- Derived audits:
  [AAIdrive running](evidence/2026-12-12-cds-aaidrive-running-audit.json)
  and
  [AAIdrive in the background](evidence/2026-12-12-cds-value-and-subscription-audit.json).
- [10 December handoff §3.5](2026-12-10-trial-a-discovery-and-recovery-handoff.md):
  `remoting-scope` provenance and labels.
