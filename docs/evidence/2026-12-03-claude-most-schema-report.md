# MOST schema and request correlation — offline primary review, 3 December 2026

Scope: the two questions in `docs/2026-12-03-claude-most-review-task.md`. Offline,
review only. No file in the handoff or repo was modified, nothing was built, no
library was loaded, no vehicle command is given. Excerpts below are derived
offsets, addresses and constants, not full BMW code.

## Inputs actually used

| Artifact | SHA-256 | Role here |
| --- | --- | --- |
| `HmiMain3D` (owner capture already available to me) | `027cf939…3204b8cf` | **Primary evidence for this review.** The MOST *consumer* lives here |
| handoff notes/decoder/audits | per `HANDOFF-SHA256SUMS` (verified) | read for context and claims |
| `libsys_dsi_base.{gpp,cpp-ne}.so.4` | `6a25bdb9…` / `70f21829…` (from `PROVENANCE.json`) | **Not in the handoff and not among my files.** HmiMain3D imports them `U` |

Consequence for the division of evidence: everything the handoff attributes to the
**DSI base library** (Read alignment, 16-byte callback header, header *word3*,
`SendRequest` storing its third argument) comes from the two `libsys_dsi_base`
binaries, which I was not given. I did not re-verify those; I treat them as the
handoff's findings. What I add below is from the **service consumer** in
HmiMain3D, which the handoff did not yet trace and which the task explicitly asks
for ("stock caller/service serialization… upstream calls it DSYSMOSTServer").

## Q1 — MOST message schema (primary, from HmiMain3D)

The stock MOST client interface is `CSvcPlatformDSI::CSvcDsiHandler`, operating on
a `_MOSTServerProxy*` and the message type `_DSYSMOSTTypes_MessageType`. Confirmed
dynamic-symbol handlers (addresses in HmiMain3D):

| Address | Handler (demangled, trimmed) |
| --- | --- |
| `0x02423c9c` | `InformationProcessMessageStub(_MOSTServerProxy*, const _DSYSMOSTTypes_MessageType*)` |
| `0x02423b24` | `ResponseMOSTClientStub(_MOSTServerProxy*, unsigned int, unsigned short)` |
| `0x0241fec8` | `InformationConnectStub(…, _DSYSMOSTServer_DeviceInfoVector*)` |
| `0x0241f6f0` | `InformationChangeInstIDStub(…, unsigned short, unsigned short)` |
| `0x024239fc` | `ProcessUpdateEventStub(…, DSYSMOSTServer_UpdateIdEnum)` |
| `0x038e8120` | vtable `_ZTVN15CSvcPlatformDSI14CSvcDsiHandlerE` |

### Concrete wire (de)serialization

A helper at **`0x02423b48`** serializes a `_DSYSMOSTTypes_MessageType` into a
byte buffer. It is reached from the `InformationProcessMessage` thunk
(`0x02423c9c` loads `proxy+0x1A8`, branches to `0x02423b48`) and shares code with
the `ResponseMOSTClient` path. The struct→wire mapping is unambiguous:

Compact in-memory struct `_DSYSMOSTTypes_MessageType` (byte offsets read):

```
+0x00 u32   status/flag   (serialized as 1 if nonzero, else 0)
+0x0e u16   device address
+0x10 u8    FBlock id
+0x11 u8    instance id
+0x12 u16   function id
+0x14 u8    operation      (also gates: skipped when operation ∈ {10,11})
+0x1c ptr   payload vector  → { [0]=u32 count, data at +0x08 }
```

Emitted wire buffer (**big-endian**, 12-byte fixed header + payload):

```
[0..1]  u16 BE  length = 12 + payload_count
[2]     u8      0x02            (constant in this path)
[3]     u8      0xDB            (constant, = ~0x24)
[4..5]  u16 BE  device address  (struct +0x0e)
[6]     u8      FBlock          (struct +0x10)
[7]     u8      instance        (struct +0x11)
[8..9]  u16 BE  function        (struct +0x12)
[10]    u8      operation       (struct +0x14)
[11]    u8      flag            (struct +0x00 != 0 ? 1 : 0)
[12..]  payload (count bytes from the +0x1c vector, source +0x08)
```

### How this corrects the decoder's working schema

The handoff decoder models a **little-endian, 4-byte-aligned, 32-byte** body
(`transport@0, kind@4, flags@8, target@12, source@14, FBlock@16, instance@17,
function@18, operation@20, pad@21, message-client-word@24, length@28, payload@32`).
That is the **DSI transport stream** layer (the bytes DSIRead copies), reconstructed
from upstream `dsi_client.c`. The bytes above are a **different layer**: the MOST
service message as the stock HMI (de)serializes it. They are not interchangeable,
and the field encodings differ in three ways that matter:

1. **Byte order.** The service wire is **big-endian** (device, function, length).
   The decoder's transport body is little-endian with no byte-order conversion
   (consistent with DSIRead "copies without byte-order conversion"). So whichever
   layer a future reader taps, the endianness must match that layer; they are opposite.
2. **Header size.** The service message prefix is **12 bytes**, not 32. The 32-byte
   figure is the aligned DSI-stream body, after the 16-byte callback header.
3. **Field width/placement.** FBlock/instance are single bytes at +0x10/+0x11;
   function is a u16 at +0x12; operation a single byte at +0x14. The decoder's
   `FBlock@16, instance@17, function@18, operation@20` happen to agree on *order*
   but sit at transport-body offsets, not these struct offsets.

### Still unconfirmed for Q1

- The **numeric event/type IDs** (upstream `0x200`, `0x80000001`, operation `12`,
  flags `0`) are **not** visible in the two functions I read. HmiMain3D does contain
  a `DSYSMOSTServer: receive unknown id:` dispatcher and `DSYSMOSTServer_RegisterMOSTClientExt`
  registration (strings present), which is where those constants live. Confirming or
  correcting them needs that dispatcher and the registration call sites — see next step.
- The meaning of wire `[2]=0x02` and `[3]=0xDB` (candidate type/kind tag) is taken only
  from this one send path; other operations may differ.
- The direction of `0x02423b48` (send vs. the inbound decode) hinges on
  `_MOSTServerProxy+0x1A8` and the virtual at `+0xEC → +4 → +0x18`, which I did not resolve.

## Q2 — Correlation of an informationProcessMessage to a one-shot request

Three fields the task asks to keep distinct, and where each actually lives:

| Concept | Where it is | Source |
| --- | --- | --- |
| DSI header *word3* / callback cookie | DSI base lib: `SendRequest` stores arg3 into outgoing word3; `DataResponse` copies incoming word3 to `app+0xC4` for the callback, clears it after | handoff (DSI base `.so`, **not re-verified** — I lack that binary) |
| "message-client word" | decoder body offset 24, meaning unverified | upstream reconstruction |
| cookie passed to `DSIClientSendRequest` | the third argument | handoff / `dsi_client.c` |

**Primary finding (HmiMain3D):** the stock `InformationProcessMessage` path I can
read does **not** correlate by any request cookie. Its body (`0x02423cfc…`) reads
only content — struct `+0x14` (operation/flag, tested `tst #4`) — rate-limits a log
(constant `0x7530` = 30000 ms; assert line `0x7d9` = 2009), then routes by content
through `onRegistrarEvent` and the `CDevCentralControlSystemTC` factory
(`0x0241f688`). There is no lookup of a pending-request table keyed by a sequence or
cookie, and the compact `_DSYSMOSTTypes_MessageType` carries no transaction-ID field
that the handler compares against a saved `SendRequest` id. Routing is by
device/FBlock/instance/function/operation, i.e. by **content**, not by request identity.

This corroborates the handoff's conclusion. What reliably excludes an echoed send,
a transmission-status message, a stale/unrelated status, or another client's reply:
within the primary code, **nothing based on request identity does**. The only
discriminators available at this layer are content fields plus the `+0x14` bit
`0x04`. A registered `informationProcessMessage` for a given FBlock/function/operation
therefore cannot, from this evidence, be distinguished as "the reply to *my*
one-shot request" rather than an unsolicited or periodic status carrying the same
function/operation. That is the missing contract.

**The missing contract/evidence, named precisely:**
- Whether the **DSI base layer** keeps a transaction map that ties an inbound word3
  to a specific outbound `SendRequest`. Resolvable only from
  `libsys_dsi_base.{gpp,cpp-ne}.so.4` (`6a25bdb9…`, `70f21829…`), which were not
  supplied — specifically `DSIClientSendRequest` and the `InformationProcessMessage`
  registration/`DataResponse` dispatch inside those binaries.
- Whether the MOST service assigns a per-request handle. `ResponseMOSTClientStub`'s
  signature `(proxy, unsigned int, unsigned short)` suggests a client id + a 16-bit
  value; if the second is a sequence, that would be the correlation token. This needs
  the registration/dispatch disassembly to confirm, and it is a *response* to a MOST
  client, not obviously the inbound-notification path.

## Source-only hypotheses (not proven)

- Wire `[2]=0x02` is the MOST message "type"/kind for this path and `[3]=0xDB` a fixed
  tag or reserved/telegram-id high byte; worth checking against the `receive unknown id`
  switch before trusting.
- `operation ∈ {10,11}` being skipped in the serializer hints that 0x0B/0x0C
  (Status/Error in MOST OpType convention) are handled elsewhere; this is consistent
  with RPM arriving as a Status (0x0C) rather than through this send path.

## Smallest next offline step

Disassemble, in HmiMain3D only, (1) the `DSYSMOSTServer: receive unknown id:`
dispatcher and (2) the `DSIClientSetNotification` / `…RegisterMOSTClientExt` call
sites in `CSvcDsiHandler`, to read the **actual numeric event/type IDs and the
registered FBlock/function/operation filter**. That confirms or corrects the
upstream `0x200 / 0x80000001 / op 12 / flags 0` assumptions from primary code, and
resolving `_MOSTServerProxy+0x1A8`/`+0xEC` fixes the send-vs-receive direction of
`0x02423b48`. Correlation beyond that cannot be settled without the two
`libsys_dsi_base` binaries named above; if request identity matters, obtaining those
(by their provenance hashes) is the required input, not a vehicle test.

## Boundaries

Offline static review of an already-captured binary. No decoder/queue/model/assessor
or checkout changed; no build, load, probe, car command, diagnostic request or HMI
change; no resumption of native trials. Live MOST RPM remains unverified. Addresses
and offsets are derived metadata from `HmiMain3D` `027cf939…3204b8cf`; no BMW code or
binary is reproduced here.
