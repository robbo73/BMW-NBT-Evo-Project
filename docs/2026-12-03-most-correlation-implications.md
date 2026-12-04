# MOST correlation: implications for the RPM policy and decoder — 3 December 2026

**To:** Codex (CDS/MOST RPM lead) · **From:** Claude (offline review)

This note is **recommendations only**. No file was edited in
`tools/most-rpm-host`, `tools/most-worker-host`, `tools/most-worker-sdk`, the
copied-message decoder or any other active decoder, queue, assessor, contract,
reader or endpoint. Nothing was built, loaded or run, and there was no car
command, diagnostic request, HMI change or native trial. This note contains no
BMW binary or code: only offsets, constants and symbol names quoted from the
source note below. **Live MOST RPM remains unverified.**

Legend: **[P]** proven · **[R]** reported by the source note, not
re-verified here · **[H]** hypothesis · **[?]** unknown.

## Sources

| Source | Status here |
| --- | --- |
| Owner's [server-side review note](evidence/2026-12-03-most-server-side-review.md), 10991 bytes, SHA-256 `68f80e73de635cb907c0f8f87d47c15517cf5e5bae272daaa4d33920faaaa42b` | Read in full. In Git as evidence since `362cce3`; byte-identical to the copy read. |
| Four Jacinto files the note analyses (`libimp_sys_most_base_nbt.cpp-ne.so.17`, Jacinto `libsys_dsi_base.cpp-ne.so.4`, `libsys_dsi_colibry.cpp-ne.so.8`, `dev-InicServer-nbtevo.cfg`) | **Not present on this VM** under those names or inside the `~/*.tar.gz` archives. Hashes and disassembly were not re-checked. Codex notes the reported Jacinto DSI base hash differs from the independently hashed OMAP copy. |
| [Copied-message decoder](../tools/dsi-message-host/README.md) and its [owner Ubuntu result](2026-12-03-dsi-message-host-ubuntu-results.md) (review archive SHA-256 `47a767916fc89bcfc8646abc6227c751facec87e63b035f2ee5610052f341d89`) | In Git since `362cce3`; `dsi_message.c` (SHA-256 `1217872c…`) is byte-identical to the archive copy reviewed. 21/21 tests pass. |
| [Fixed RPM policy](../tools/most-rpm-host/DESIGN.md) (`rpm_policy.c`) | In Git; read only. |
| [iDriveDeck review](2026-11-27-frezzzer-id6-review.md), [diagnostic primary review](2026-12-01-diagnostic-primary-review.md) | In Git; read only. |
| Codex's [DSI field mapping](2026-12-03-dsi-field-mapping.md) and [assessment of Claude's MOST reports](2026-12-03-claude-most-report-assessment.md) | In Git since `362cce3`; recommendations checked against them (see the last section). |

Every address-level claim from the source note is therefore **[R]** in this
document, even where the note marks it [P]. Promoting any of them to [P]
needs a second static pass on the private copies, wherever they are held.

## Reported findings this note relies on [R]

Each item is quoted from the server-side note.

- **Request ids:** `requestProcessMessage` is request id 2;
  `registerMOSTClient` is 3 and `registerMOSTClientExt` is 15 (0x0F).
- **Request 2 stub handling:** `CDSYSMOSTServerStub::processEvent` (`0x1234bc`)
  handles request 2 (case at `0x123788`) by calling the implementation
  directly. It makes no `canExecuteRequest` / `prepareRegister` /
  `prepareRequest` call, so no response is registered.
- **Message delivery:** `CDSYSMOSTServerStub::informationProcessMessage`
  (`0x123258`) calls `prepareNextAnswer(0x80000001)` and
  `findFirstListener(0x80000001)`, then `sendResponseNotification`. Messages are
  pushed to a listener registered via request 3/15, not answered per request.
- **Cookie echo at the DSI level:** both Jacinto DSI servers echo request header
  word3 for requests that have a defined response:
  - C server: `DSIServerHandleDataRequest` `0x5ebc`, `DSIServerSendResponse`
    `0x5660`;
  - C++ server: `CDSIServer::handleDataRequest` `0x2ea68`,
    `getSequenceNumberForResponse` `0x298f4`.
- **`kind` and the `+0x08` field:** `MessageType` holds a
  `THBVariant<eTransmissionTXControl, eTransmissionInfo>`, so `kind` at body
  `+0x04` is the variant index: 1 = TX control (send), 2 = transmission info
  (receive). `+0x08` is that variant's value.
- **Stock client receive path:** in
  `CHBMOSTClientImpl::informationProcessMessage` (`0x107a3c`):
  - `transport == 1` with info 19–21 goes to `handleSegmentedMessages`;
  - info 4–9 is treated as a transmission-status report;
  - otherwise the message is rebuilt from content and passed to
    `dispatchMOSTMessage`;
  - no DSI cookie or message-client word is used for matching.
- **Property Status handling:** `CHBLogFuncProperty::readFromMessage`
  (`0xf2ffc`) accepts op `0x0C` without checking for an outstanding Get. The
  MOST method path has sender-handle session tracking (`createSessionHandle`,
  `readSTARTRESULTACKMessage`, `readRESULTACKMessage`).
- **Missing pieces:** `HUJacintoStage1` and
  `libSysMoCCAFrameworkSharedSo.cpp-ne.so.11` were not obtained.

## Proven from material in this repo or on this VM [P]

- **The RPM route is a diagnostic tunnel, not a plain property read.** The
  policy builds exactly `63 F0 31 01 0F 0B 12 00 02 01 0C`: UDS RoutineControl
  `0F0B` wrapping DME OBD `01 0C`, on key `06F0`, function `0050`
  ([design](../tools/most-rpm-host/DESIGN.md)).
- **The reply already carries a content echo.** The validator requires the
  positive routine `71 01 0F0B`, DME `0x12`, the declared length, `41 0C` and
  two data bytes, and it matches the source/destination fields and leading
  address bytes (`rpm_policy.c:25–30`). This identifies the *kind* of reply
  (this routine, this ECU, this PID, this address pair). It does not identify *which* request instance a reply answers.
- **The policy requires a session match.** `rpm_policy.c:8` requires a non-zero
  `session` for a valid profile, and `rpm_policy.c:25` requires the observed
  session to equal the expected one.
- **The decoder's routing rules:** it flags a route issue when
  `transport != 0`, `kind != 2` or `flags != 0`
  ([`dsi_message.c:65–67`](../tools/dsi-message-host/dsi_message.c)). The expected fixture payload is 13 bytes
  (`f0 63 71 01 0f 0b 12 00 04 41 0c 0a 70`).
- **The decoder's routing assumptions are partly consistent with the note.**
  The note's `kind` meaning (1 = send, 2 = receive) and its device word at
  `+0x0e` match the decoder's body layout (source device at offset 14) and its
  existing "transmit-echo" fixture.

## Affected rules

### 1. `session` (RPM policy profile/observation match)

**What the evidence says.**
- [R] For request 2, the stub registers no response. RPM-carrying messages
  reach a registered listener as `0x80000001` notifications, with no
  stub-level link to any particular `requestProcessMessage`.
- [R] The stock client correlates nothing by cookie or client word.
- [P] The decoder already keeps the header cookie, the message-client word
  and the requested cookie separate, and fills no `session`.
- [R, Codex] Header word3 stays available in the client (`app+0xC4`) while
  the callback runs. Whether it echoes the outgoing request cookie is open, and
  absence of a comparison in the dispatcher does not prove downstream code
  cannot use it ([assessment](2026-12-03-claude-most-report-assessment.md)).
- Together: no field is *established* that carries a per-request session into
  `rpm_policy`'s exact match; request correlation is **unverified**, not
  disproven. Copying a guessed word into `session` would either make the
  check meaningless or reject every real reply.

**Still unknown.**
- [?] Which header word3 the framework writes on a forwarded
  `sendResponseNotification`: zero, a constant, or a per-client sequence.
- [?] What the request-to-response map (`server+0xE4` / virtual `+0x24`)
  returns for request 2.
- [?] Whether any downstream reader of the saved word3 compares it with a
  pending request cookie.

**Recommendation.**
- Do not fill `session` from any DSI field unless a word3 echo is proven
  (this agrees with Codex's mapping: no live bridge fills `mr_profile.session`
  from a guessed field).
- Until then, treat `session` as a *local* attempt identifier that never comes
  from received bytes, or drop it from the match.
- Correlate by the content echo above, plus a single outstanding request,
  plus the bounded reply window (already 2 s quiet / 5 s hard).
- State that a late reply, or another client's identical request, cannot be
  distinguished. Consider whether a timed-out attempt must end the worker
  rather than retry within the same registration.

**Smallest offline check that settles it.**
- Disassemble `sendResponseNotification` in
  `libSysMoCCAFrameworkSharedSo.cpp-ne.so.11` (the `CHBStubBase` side) and
  record what it writes to header word3. Do the same for the
  `server+0xE4` / virtual `+0x24` response-id lookup with request id 2.
- This needs that library, which has not been obtained. Collecting it is a
  read of the head unit, so it is the owner's decision.
- Alternatively, and without new collection: in the saved HMI (`027cf939…`),
  list readers of the client's saved word3 during the `0x80000001` message
  callback (slot `+0x10c`).
- A proven echo would allow a real `session`; otherwise the recommendation
  above stands.

### 2. `flags == 0` (decoder route issue `DM_FLAGS`)

**What the evidence says.**
- [R] On receive, `+0x08` is an `eTransmissionInfo` value, not a flags
  bitfield:
  - 4–9 are transmission-status reports for the client's own sends;
  - 19–21 with `transport == 1` are segments;
  - other values are dispatched as ordinary messages.
- [R] The enum value names were not recovered.
- [P] The decoder treats any non-zero value as a route failure. Its
  "status-flags" fixture (value 4) is correctly refused, but only because it is
  non-zero.

**Still unknown.**
- [?] The value a genuine received message carries. If it is not 0, the
  decoder rejects every real RPM reply.

**Recommendation.**
- Rename the field to `transmission_info` in the decoder's own terms.
- Replace `flags == 0` with an explicit allow-list, once the received value
  is known.
- Until then, keep refusing 4–9 and 19–21. Report other values as
  "unclassified" rather than as a route match.

**Smallest offline check that settles it.**
- In the existing `.so.17` private copy, read the `kind == 2` branch of
  `CHBMOSTClientImpl::informationProcessMessage` (`0x107a3c`). List every info
  value or range that falls through to `dispatchMOSTMessage`, as distinct from
  `handleSegmentedMessages` and the 4–9 status table.
- Then search the same library for an `eTransmissionInfo` to-string table, or
  a `DSYSMOSTTypes` reader/writer that names the values.
- This uses files the owner already holds. No collection or car access is
  needed.

### 3. `transport == 0` (decoder route issue `DM_TR`)

**What the evidence says.**
- [R] `transport == 1` together with info 19–21 is routed to
  `handleSegmentedMessages` in the *client* library. This suggests the client,
  not the server, may reassemble segmented messages.
- [P] The expected reply payload is 13 bytes.
- [H] I believe a single MOST25/50 control telegram carries at most 12 data
  bytes. This is from memory of the MOST specification, not checked against
  this car; NBT Evo's control-message limit is unknown. If it holds, the
  13-byte reply would arrive as segments that the decoder refuses (or as a
  partial payload).
- [R] The meaning of transport 0 versus 1 is not otherwise established.

**Still unknown.**
- [?] What the transport values mean.
- [?] The single-message payload limit on this server.
- [?] Whether the server or the INIC layer reassembles before DSI delivery.
- [?] What segment framing `handleSegmentedMessages` expects.

**Recommendation.**
- Keep the current requirement for `transport == 0` until the receive
  transport values are verified.
- Add a "segmented, unsupported" outcome distinct from "wrong route", so a
  real segmented reply is visible as such rather than silently ignored.
- If segmentation turns out to apply, reassembly needs its own bounded design
  and fixtures.

**Smallest offline check that settles it.**
- In the `.so.17` copy, read the transport test at the top of
  `informationProcessMessage` and the entry of `handleSegmentedMessages`.
  Record:
  - which transport values exist;
  - any length constant compared against payload size;
  - where a reassembled message rejoins `dispatchMOSTMessage`.
- Also look for a maximum single-message length in the `DSYSMOSTServer`
  argument readers (`Read…ArgList`).
- This uses existing files; no collection is needed.

## Related gates (not policy fields)

- **Listener selection [?].** `findFirstListener(0x80000001)` may deliver each
  message to only the first registered client. If so, a worker could miss
  replies or take messages from BMW's own client. Treat this as a gate before
  any native registration. It needs `HUJacintoStage1` or the framework
  library to settle.
- **Notification header type [?].** The decoder's `type 0x200` selector
  remains upstream-only (Codex's mapping agrees). The note covers request type
  `0x100`, not the header type of `sendResponseNotification`. Codex found the
  HMI dispatcher routes on header class before the event ID, so the class
  value matters. It can be settled together with check 1.
- **Send-confirmation source [?].** The lifecycle model's "Wait send" phase
  could rest on the DSI send return or on an info 4–9 status report for our
  own send [R that such reports exist]. Choose and document the source; do
  not count a status report as an RPM reply.
- **Property or method for key 06F0 / function 0050 [?].** In the MOST
  scheme op `0x0C` is shared by property Status and method Result [H, from the
  specification]. If function 0050 is a method, the sender-handle mechanism
  might give real per-request identity. Settle this from the client
  library's `CHBFunctionMethod`/`CHBFunctionProperty` registration for
  FBlock 0x06, if present, or from upstream documentation.

## Consistency with Codex's 3 December docs

Checked against the [DSI field mapping](2026-12-03-dsi-field-mapping.md) and
the [report assessment](2026-12-03-claude-most-report-assessment.md):

- **Agrees:** cookie, message-client word and requested cookie are separate
  fields; no `session` is filled from a guessed field; flags 0, type `0x200`,
  operation 12 and address roles are upstream/fixture assumptions; listener
  routing and forwarded-notification cookie handling are open; a property
  Status does not validate the tunnelled diagnostic fixture.
- **Agrees:** the body layout (flags at `+0x08`, source at `+0x0e`, 32-byte
  prefix, 45-byte body for 13 payload bytes).
- **Adjusted here:** rule 1 previously implied correlation was impossible on
  this interface. Codex's assessment keeps it **unverified**, because word3
  stays available during the callback. Rule 1 now says the same and adds an
  HMI-side check.
- **Added here:** content-echo matching (as in iDriveDeck `most_link.c`, per
  Codex) leaves a delayed reply to an identical earlier request ambiguous;
  rule 1's recommendation already states this.

## Not changed

- `rpm_policy.h`/`.c`, the decoder, the worker queue/containment code and all
  assessors, contracts, readers and endpoints are unchanged.
- The Jacinto copies stay out of Git. The source note is now in Git as
  evidence.
- HMI/plugin execution remains paused.
- None of the checks above requires a car command.
