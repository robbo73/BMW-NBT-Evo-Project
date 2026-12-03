# MOST server side (Jacinto): request correlation, offline review, 3 December 2026

Follows the revised MOST note of 3 December. This review is offline only. Nothing was
loaded, built, probed or run, and no vehicle command is given. The four Jacinto files are
the owner's private copies and stay out of Git. This note contains only derived addresses,
offsets, constants and symbol names, not BMW code.

Legend: **[P]** proven from the disassembly below · **[U]** inference or upstream
hypothesis · **[?]** unknown.

## Inputs

All four files were copied read-only from `hu-jacinto`. The `pidin ar` listing places the
MOST server there, in `/bin/HUJacintoStage1`, which runs the `most` component and maps
`MOSTSubSystem.DSYSMOSTServer=MOSTSubSystemServer.DSYSMOSTServer`, with
`--dsiforcetcp=1`.

| File | Size | SHA-256 |
| --- | ---: | --- |
| `libimp_sys_most_base_nbt.cpp-ne.so.17` | 1,282,048 | `221e23c9625033f962aef0c3acad35bb2a2deb68f6c13a6ab4f48c8a7eb01380` |
| `libsys_dsi_base.cpp-ne.so.4` (Jacinto build, not the OMAP one) | 45,056 | `4c296e61286622410c32bb4957dcbd5556c17b3797cb09c25d0919244395aa82` |
| `libsys_dsi_colibry.cpp-ne.so.8` | 282,624 | `f93302e1aa4452bdfb9a7596e7b1e86c2c81159d7ed4667d8b002818b9baf5c8` |
| `dev-InicServer-nbtevo.cfg` | 5,697 | `f2ba211c88237e90edb4dbb7aa2dd7187fa7bfd25e4613588b2e3763c781cdeb` |

The `.so.17` has no section headers, so I worked on a private copy with synthetic section
headers. The original file was not modified. Symbols are the library's own dynamic
symbols, demangled.

**Not obtained:** `HUJacintoStage1` was not found at `/bin` on disk.
`libSysMoCCAFrameworkSharedSo.cpp-ne.so.11` holds the `CHBStubBase`/`CHBProxyBase`
framework; the `.so.17` imports it.

## What the `.so.17` is [P]

The library contains two things:

- **Generated DSYSMOSTServer interface code**, both sides: `CDSYSMOSTServerProxy`,
  `CDSYSMOSTServerStub`, request/response events, and the DSI argument
  readers/writers (`DSYSMOSTServer::Read/Write…ArgList`).
- **BMW's own MOST client framework**: `CHBMOSTClientImpl`, plus the FBlock and
  remote-device ("LogDev") stacks (`CHBFunction*`, `CHBLogFunc*`, `CHBDeviceBase`,
  `CHBLogDevBase`).

The server implementation behind the stub, which reaches the INIC through the
`/dev/shmem/inic_*` buffers seen in `pidin mem`, is **not** in this library [?].

### Request IDs (cross-check with iDriveDeck) [P]

| Proxy call | Request id | Stub handling (`CDSYSMOSTServerStub::processEvent`, `0x1234bc`; request type must be `0x100`) |
| --- | ---: | --- |
| `requestProcessMessage(clientID, MessageType)` | **2** | case 2 (`0x123788`): **calls the implementation's `requestProcessMessage` directly**. No `canExecuteRequest`, no `prepareRegister`/`prepareRequest`, so nothing is registered to answer this request |
| `registerMOSTClient(…)` | 3 | `canExecuteRequest(…, 0x80000000)`, then `prepareRegister(listener, …, 8)` |
| `registerMOSTClientExt(…, name)` | **15 (0x0F)** | same pattern as 3 (`0x123638`) |

These match iDriveDeck's `dsi_client.h`: "send" `0x02` and "name/register-ext"
`0x0F`. HmiMain3D's `DSYSMOSTServer_RegisterMOSTClientExt` is request 15.

## Q1 additions: the `kind`/`flags` pair is a variant [P]

`DSYSMOSTTypes::MessageType` carries a
`THBVariant<eTransmissionTXControl, eTransmissionInfo>`. Template symbol, in that type
order:
`THBVariantTL<THBTypeList<eTransmissionTXControl, THBTypeList<eTransmissionInfo, SHBNilType>>>`.

- **`+0x04 kind`** is the variant index:
  - **1 = TX control**, used on send.
  - **2 = transmission info**, used on receive.

  The stock client receive path (`CHBMOSTClientImpl::informationProcessMessage`,
  `0x107a3c`) reads `+0x08` only when `kind == 2`. Otherwise it reaches a
  `doCheapAssert` (line 628).
- **`+0x08`** is that variant's value, `eTransmissionInfo` on receive:
  - With transport `+0x00 == 1` and info **19–21**, the message goes to
    `handleSegmentedMessages`.
  - Info **4–9** is converted through a small table into a status byte stored with the
    message. Library strings refer to "transmission status event … reason".

  So **transmission-status reports for a client's own sends arrive through the same
  `0x80000001` path** and are told apart by this info value [P for routing; exact enum
  meanings U].

On send, the stock client writes its own device id into `+0x0e` before
`requestProcessMessage` (`0x107c1c`: `strh` from `impl+0x24`). On receive it takes `+0x0e`
as the message's device address and rebuilds a `CHBMOSTMessage` (device, FBlock,
instance, function, operation, length, payload). It then dispatches **by content**
(`dispatchMOSTMessage`) [P].

## Q2: correlation, now from both sides

### 1. The DSI layer does correlate request/response pairs, by echoing the cookie [P]

This holds in both DSI server implementations on Jacinto.

**C server, `libsys_dsi_base` (Jacinto)**

- `DSIServerHandleDataRequest` (`0x5ebc`) reads the 16-byte header and keeps word3. For
  a type-`0x100` request it asks a server callback (`server+0xE4`) for the response id.
  It then appends a 24-byte pending entry: client connection, response id, **request
  word3**, session `-1`, active.
- `DSIServerSendResponse` (`0x5660`) sends to each matching entry with header
  `{0, type, response-id, entry.word3}`. **This echoes the request's word3.** It then
  removes entries that have a non-zero word3 and session `-1`, so a request is answered
  once.

**C++ server, `libsys_dsi_colibry`**

`CDSIServer::handleDataRequest` (`0x2ea68`) does the same:
- The response id comes from virtual `+0x24`.
- It pushes a pending entry `{session -1, client party, seq = header word3, response id}`.

`CDSIServer::getSequenceNumberForResponse(responseId)` (`0x298f4`) finds the most recent
matching entry, **returns its sequence number and erases it**.
`CDSIServer::prepareResponse` (`0x2e998`) handles deferred answers.

So when a request has a defined response, the DSI header gives exact one-to-one
correlation. That's the mechanism the earlier note couldn't see from the client side.

### 2. But `requestProcessMessage` has no response to correlate [P at the stub; [?] at the DSI adapter]

The stub registers nothing for request 2: no `prepareRequest`, no `canExecuteRequest`.
`informationProcessMessage` (`CDSYSMOSTServerStub`, `0x123258`):
- calls `prepareNextAnswer(0x80000001)`;
- finds the target with `findFirstListener(0x80000001)`, the listener registered by
  request 3/15;
- sends with `sendResponseNotification(listener, event)`.

In other words, the server pushes each message to a **registered listener**, not as the
answer to a particular `requestProcessMessage`.

Two things remain [?] without `libSysMoCCAFrameworkSharedSo`:
- what the request-to-response mapping (`server+0xE4` / virtual `+0x24`) returns for
  request 2;
- which DSI header word3 the framework writes when it forwards a
  `sendResponseNotification`.

Even if it put a sequence number there, the stub itself never ties request 2 to any
`0x80000001` message.

### 3. BMW's own client doesn't correlate RPM-type replies either [P]

- **Receive.** `CHBMOSTClientImpl::informationProcessMessage` uses no DSI cookie and no
  message-client word to match anything. It rebuilds the message from content and
  dispatches it.
- **Property Status.** In the remote-device stack, `CHBLogFuncProperty::readFromMessage`
  (`0xf2ffc`) passes **op `0x0C` (Status) straight to the value handler (vtable `+0x4c`)
  with no check for an outstanding Get**. It handles op `0x0F` (Error) separately, and
  transmission info 4–9 as errors.
- **Methods are different.** The library has `CHBFunctionMethod::createSessionHandle`,
  `tSession` maps and `readSTARTRESULTACKMessage`/`readRESULTACKMessage` handlers. That's
  the MOST `StartResultAck`/`ResultAck` sender-handle mechanism, and it **is** a
  protocol-level correlation token, but only for method calls.
- **Timeouts.** Timeout constants exist (`CHBMOSTConfig::DEFAULT_STATUS_REQUIRED_TIMEOUT`,
  processing/busy timeouts) [P names; values not read].

## Conclusion

The earlier "not established" can now be narrowed, with the reason:

- **DSI level.** Request/response correlation exists, by echoing header word3, for
  requests that have a defined response [P]. `requestProcessMessage` (id 2) has no
  stub-level response; `0x80000001` goes to the registered listener [P]. An RPM status
  therefore can't be tied to a particular `requestProcessMessage` through DSI [P at the
  stub; framework detail ?].
- **Stock behaviour.** BMW's own MOST client treats a property Status as "the current
  value of this function from that device", accepted whether or not a Get is pending.
  It identifies the message by device address + FBlock/instance/function + op `0x0C`,
  and separates transmission reports by the variant info value [P]. If BMW's own code
  doesn't link a Status to a specific Get, a worker built on the same interface has no
  stock mechanism to do it either [U, strong].
- **The only per-request token in the stock stack** is the MOST method sender handle
  (StartResult/StartResultAck → ResultAck) [P that it exists; U whether the FBlock
  carrying RPM offers a method rather than a property].

**What this means for the design** [U]: a one-shot RPM read through this interface should
be accepted on content plus freshness, the same way the stock client accepts it:
- expected source device and FBlock/instance/function;
- op Status;
- `kind == 2` with a "received" info value, not a transmission report;
- arriving within a bounded window after the Get.

An unsolicited or periodic Status with the same content would be indistinguishable, and
should be treated as an equally valid current value rather than rejected. If strict
request identity is required, the diagnostic path has it built in (UDS request/response,
as iDriveDeck uses), and so do MOST methods with sender handles. Property Get/Status on
this interface doesn't.

## Still unknown

- The server implementation inside `HUJacintoStage1`: per-client routing of incoming
  messages (registry/filters: `registerDevices`, `setRegistryFilter`, `registerDevCtrls`
  requests exist) and how `findFirstListener`/`prepareNextAnswer` pick among several
  clients [?].
- `libSysMoCCAFrameworkSharedSo`: the request-to-response map for request 2, and word3
  on forwarded notifications [?].
- `eTransmissionInfo` value names. The value a genuine received message carries is
  inferred only [U].
- Which FBlock/function/op carries RPM on this car. Live MOST RPM remains unverified.
- `dev-InicServer-nbtevo.cfg` is MLB/INIC channel setup (handles, buffers, MAC); it has
  nothing on correlation.

## Boundaries

Offline static review of read-only copies. No active decoder, queue, assessor, contract,
reader, endpoint or checkout was modified. Nothing was built, loaded, probed or run.
There was no car command, diagnostic request, HMI change or native trial. The private
binaries stay out of Git; only derived metadata appears here.
