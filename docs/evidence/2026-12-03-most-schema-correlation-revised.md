# MOST schema and request correlation — revised offline review, 3 December 2026

Revises my 3 December note after Codex's corrections. Offline, review only. No
decoder/queue/assessor/checkout changed; nothing built, loaded, probed or run; no
vehicle command. The two `libsys_dsi_base` ELFs are the owner's private car copies
and are **not** committed anywhere by me. Excerpts are derived addresses, offsets and
constants, not BMW code.

## Inputs (all primary, now including the DSI base)

| File | SHA-256 | Role |
| --- | --- | --- |
| `HmiMain3D` | `027cf939…3204b8cf` | MOST service consumer + proxy receive dispatcher |
| `libsys_dsi_base.gpp.so.4` | `6a25bdb9…300871ed` | DSI base; disassembled here (HMI links the **gpp** base) |
| `libsys_dsi_base.cpp-ne.so.4` | `70f21829…46d20896` | second base variant, not needed for these findings |

Legend: **[P]** proven from the disassembly above · **[U]** upstream/fixture
hypothesis · **[?]** unknown.

## Corrections to my earlier note (accepted)

- My "incoming handler at `0x2423cfc`" was **wrong**. That range is OTF tracing
  (`OTF_CppScopeUse`, `bio_probe_create`, `getHmiTimer`, `OTF_trace`); its
  `+0x14`/bit-4 test reads the **OTF scope** pointer, not a message field, and the
  `30000` constant is unrelated to MOST. **Withdrawn**, including the global
  "cannot be correlated" assertion drawn from it.
- The `0x2423b48` helper with the **12-byte big-endian** buffer is real but is the
  **HMI's internal re-serialization sink**, not the DSI receive body (see §3).

The actual receive path is elsewhere, and it changes the schema answer materially.

## Q1 — MOST message schema (now from the real receive dispatcher) [P]

The DSI base delivers responses through `DSIClientDataResponse` (gpp base `0x3d20`):
it reads a **16-byte** header (asserts count==16, line `0x1b7`), copies header word
`[+0x0c]` to `client+0xC4`, calls the app callback at `client+0xD4`, then clears
`client+0xC4`. For the MOST proxy that callback is the `DSYSMOSTServerProxy` receive
dispatcher in HmiMain3D at **`0x02abd7f4`**. It selects on the header:

- `header[+4]` (type/class); `== 0x201` is a special case.
- `header[+8]` (event/id) drives routing:

| `header[+8]` | Route | HmiMain3D |
| --- | --- | --- |
| `0x80000001` | **InformationProcessMessage** (the message path) | builds MessageType, callback `proxy+0x10c` |
| `0x80000000` | ResponseMOSTClient(clientID u32, deviceID u16) | `proxy+0x108` |
| `0xC00000xx` | update events (reads 4-byte `UpdateIdEnum`) | `proxy+0x138` |
| small `0..17` (jump table `0x2abd84c`) | connect/activate/disconnect family | `proxy+0x144 … +0x188` |
| otherwise | `slogf` **"DSYSMOSTServer: receive unknown id:"** (`0x2abdab4`, code `0x2710`) | — |

This **confirms from primary code** the upstream's `0x80000001` message selector and
`0x80000000` response selector [P] (previously [U]).

For `0x80000001` the dispatcher (`0x02abdf6c`) zero-fills a stack MessageType and calls
the deserializer **`0x02abfe1c`**, which fills the struct field-by-field with `DSIRead`
(helpers `0x2abf810` for the kind/flags pair, `0x2abf57c` for the scalar block,
`DSIReadBuffer` for the payload). The resulting **native in-memory `_DSYSMOSTTypes_MessageType`**:

```
+0x00 u32    transport/type   (DSIRead 4)
+0x04 u32    kind             (1 or 2)                 [0x2abf810]
+0x08 u32    flags            (read only when kind∈{1,2})
+0x0c u16    target device    ┐
+0x0e u16    source device    │
+0x10 u8     FBlock           │ 0x2abf57c, each a separate DSIRead
+0x11 u8     instance         │ (widths 2,2,1,1,2,1,4)
+0x12 u16    function         │
+0x14 u8     operation        ┘   (+0x15..0x17 = 4-byte-alignment gap)
+0x18 u32    message-client word
+0x1c buffer payload          (DSIReadBuffer: count + bytes)
```

**This is exactly the decoder's 32-byte little-endian body** (transport@0, kind@4,
flags@8, target@12, source@14, FBlock@16, instance@17, function@18, operation@20,
pad@21..23, message-client-word@24, length@28, payload@32 — the decoder counts the
16-byte callback header the base already consumed, so its body offsets = struct
offset + 16 only in its own framing; the field order, widths, alignment gap after
operation, and the client word before the payload length all match). So the decoder's
schema is **confirmed as the native receive layout** [P], no longer just upstream [U].
`DSIRead` copies with no byte-order conversion, so this body is **little-endian** — the
opposite of the §3 forwarding buffer.

Roles, as read: kind ∈ {1,2} gates the flags word; device pair is target then source
(u16 each); FBlock/instance are bytes; function u16; operation a byte. The numeric
**operation/flag values for an RPM status remain [U]** — the dispatcher does not fix
them; they live in the sender/registration, not here.

## Q2 — Correlation (three cookies, kept distinct) [P for 1 and 3]

| # | Field | Where, from primary code | Correlates a one-shot request? |
| --- | --- | --- | --- |
| 1 | **header word3 / callback cookie** | 16-byte DSI header `[+0x0c]`; `DSIClientDataResponse` stores it to `client+0xC4` for the callback, clears after (gpp base `0x3d94–0x3db4`) | **Available throughout the callback** — at `client+0xC4` *and* in the 16-byte header the dispatcher holds (`[r4+0xc]`) — but the dispatcher reads neither; it is unused, not unavailable |
| 2 | **message-client word** | MessageType `+0x18` (body offset 24), a `DSIRead` field | meaning **[?]**; not shown equal to the client handle or to a request id |
| 3 | **`DSIClientSendRequest` cookie** | gpp base `0x42d8`: request **type word `0x100`**, stores its two data args, returns its **r2 argument** on send success (`!= -1`) | returned to the caller; **nothing in the receive path compares against it** |

Separately, the client handle assigned at registration is a **fourth** distinct thing:
`ResponseMOSTClient` (id `0x80000000`) stores `clientID` at `proxy+0x2E0` and `deviceID`
at `proxy+0x2E4`, then posts `COSSemaphore::give()` at `proxy+0x2E8`-area (`+744`). Every
outgoing request helper (`0x2abeb04` etc.) passes `proxy+0x2E0`. So the client handle
identifies the *client across all traffic*, not a single request.

**What this establishes.** The registration semaphore establishes only that **registration
completed** (the `RegisterMOSTClient` send matched its `ResponseMOSTClient`); it says nothing
about which request produced any later RPM reading. For an inbound `InformationProcessMessage`,
the dispatcher **performs no request/response comparison**: it routes solely by
`header[+8]==0x80000001` and hands the whole MessageType to the callback. Crucially, the word3
cookie is **available** while that callback runs — both at `client+0xC4` and in the 16-byte
header the dispatcher holds (`[r4+0xc]`) — so this is "available but unused," not "unavailable."
The body's message-client word is likewise retained but unproven.

**The precise claim (narrowed).** We have **not established how to tie an incoming RPM status to
a particular request**. That is weaker than "cannot be tied": the request cookie is present
during the callback and could be consulted by paths I did not fully trace (the per-id callback
targets at `proxy+0x1xx`, and the base send helper `0x2100` that writes outgoing word3). What I
can state positively is only that the stock dispatcher itself makes no such comparison, and the
inbound discriminators it acts on are **content** (device pair, FBlock, instance, function,
operation), **kind** (1/2) and the **flags** word — no transaction id, sequence or freshness. So
an incoming status with matching content cannot, on this evidence, be shown to be the reply to a
specific one-shot request rather than an unsolicited or periodic message. This is grounded in the
correct routines (dispatcher `0x2abd7f4`, deserializer `0x2abfe1c`, base `0x3d20`), replacing the
earlier misread function. Live MOST RPM remains unverified.

Caveat (honoring "local absence ≠ global absence"): I did not exhaustively trace every
`proxy+0x1xx` callback target, nor the `0x100`-type send helper (`0x2100` in the base)
to prove what it writes into outgoing word3. If request identity must be positively
excluded rather than "not established", those two are the remaining reads.

## Q3 — The 12-byte forwarding buffer's sink/direction [P direction, [?] consumer]

The `0x2423b48` serializer is reached from the **app-side** `CSvcDsiHandler`
`InformationProcessMessage`/`ResponseMOSTClient` **stubs** (the callbacks registered at
`0x24243f4`/`0x24243e8` into `proxy+0x238/+0x240`, wired by `DSIConnection_Init` /
`DSIConnection_AddClient` at `0x2424438`). It allocates via
`CHmiBufferStream::getBufferSetSize` and emits a compact **big-endian** buffer
(`[0..1]` len=12+payload BE, `[2]=0x02`, `[3]=0xDB`, device/FBlock/instance/function/op,
flag, payload) to a virtual sink at `handler+0xEC → +4 → +0x18`.

Direction: **inbound DSI MOST message → proxy dispatcher builds the 32-byte LE
MessageType → app stub re-serializes to this 12-byte BE buffer → HMI-internal IPC**
(the `HMI_IPC_DSI` / `CHmiBufferStream` path named in `[SvcDSI] … SendInternalEvent`
strings). So it is **not** the physical MOST bus and **not** the DSI wire body; it is the
HMI's own downstream messaging. Its consumer (what parses the 12-byte buffer) is the
remaining unknown [?], and it is HMI-internal — resolving `_MOSTServerProxy+0xEC`'s
object type is the way in, not a bus capture.

## Smallest next offline step

Resolve `handler+0xEC`'s stream object and its `+0x18` method (the 12-byte buffer's
reader) in HmiMain3D to name the internal consumer; and, only if request identity must
be positively excluded, disassemble the base send helper at `0x2100` (gpp base) to see
what `DSIClientSendRequest` writes into outgoing header word3 and whether any server
path echoes it. Both are offline, in files already in hand. No other primary file is
required for the schema and correlation conclusions above; no vehicle test is needed.

## Boundaries

Offline static review of already-captured binaries. Primary findings [P], upstream
hypotheses [U] and unknowns [?] are marked inline. No active decoder/queue/model/
assessor or checkout modified; no build, load, probe, car command, diagnostic request,
HMI activation or native trial. Live MOST RPM remains unverified. The private DSI base
binaries stay out of Git; only derived offsets appear here.
