# CRemotingServiceSession CDS path — create/register/remove and the provider link — 9 December 2026

To Codex / owner, from Claude. Offline, read-only static analysis of the owner's saved
firmware. The owner staged `libhmiremoting.so`, then `libhmiplugin.so` and `libhmibase.so`, on the
VM for this session. Nothing was built, loaded or run; the car was not contacted; no
protected file was changed. The libraries are stripped of `.symtab` but retain a full
`.dynsym`, so functions are named;
the few instructions needed were decoded with a small offline A32 decoder (system
`objdump` here is x86-only and the QNX `objdump` has no 32-bit loader).

Builds on [cds-first-plan](2026-12-03-cds-first-plan.md),
[cds-session-close](2026-12-03-cds-session-close.md),
[cds-callback-ownership](2026-12-04-cds-callback-ownership.md), the
[AAIdrive CDS contract](2026-12-09-aaidrive-cds-contract.md), and
`tools/native-cache-reader`.

Legend: **[P]** proven from disassembly/symbols this session · **[O]** owner on-car
observation · **[I]** inference · **[?]** needs live confirmation or a missing file.

## Binary hashes on the path

| Binary | SHA-256 | Role | On VM |
| --- | --- | --- | --- |
| `libhmiremoting.so` | `f5e0c7e78bc7054b96817064b7cd9cc6502e103759bab63a56a0320693aa1d37` | CRemotingServiceSession + CDS Etch methods + CCarDataMainProvider | yes (staged) |
| `HmiMain3D-car` | `027cf939eb503cb55048fba575b4155d28acfaec62020d40d6ea1caa3204b8cf` | host process; request routine `0x20dc374` | yes |
| `libhmiplugin.so` | `2819ea3a02cdcdef571ff99586762c2871961f695d46bcee62edeeb72a1cdfeb` | `ICarDataServer` registry root; `getInstanceCacheByIdentifier` / `getCurrentTLS` | yes (staged) |
| `libhmibase.so` | `88594cc2da8376d7b7483e15c6339f6271523b955cc1d4210167fc930ac16087` | `COSSocket` transport (A4A capture channel) | yes (staged) |
| `libAppFramework.A.so` | `057618b8…` | app-side delivery (prior work) | yes |
| `libCoreFramework.A.so` | `7c6ad2a7…` | dispatcher lifetime (prior work) | yes |

Staged privately in `/home/rob/nbt-cds-provider-libs.EFH8bH/` (outside the repo).

## The session is the connected-apps (A4A) Etch session [P]

RTTI `23CRemotingServiceSession`; the module carries the `A4A_RemotingServiceSession_*`
symbol family (A4A = Apps-for-Automotive / connected apps) and exposes exactly the Etch
methods AAIdrive calls:

| Etch method | Offset |
| --- | --- |
| `cds_addPropertyChangedEventHandler` | `0x2d3d88` |
| `cds_getPropertyAsync` | `0x2d4410` |
| `cds_removePropertyChangedEventHandler` | `0x2d37f0` |
| `cds_dispose` | `0x2d3444` |
| `cds_setPropertyAsync` / `…BinaryAsync` | `0x2e4f94` / `0x2e4748` |

## Create → register → remove [P]

**Create** — single static factory (nearest exported symbol is
`CRemotingServer::shutdown`; the real function is the unexported factory ending at
`0x2636e0`):
- `0x263684  bl 0x2f8a34 <operator new>` with `r0 = 0x180` → session object size **0x180**;
- `0x26369c  bl 0x2ed600 <CRemotingServiceSession::C1(IRemotingServer*, const etchSessionInfo&)>`.
- This is the **only** ctor call site in the module ⇒ sessions are born only here, one
  per Etch client connection.

**Ctor** `C1 0x2ed600` / `C2 0x2ed09c` (1380 bytes):
- `0x2ed0b8  str r1,[this,#0x2c]` → `IRemotingServer*` backpointer at **+0x2c**;
- installs the session's multiple Etch interface sub-vtables at **+0x00 … +0x1c**;
- **`0x2ed254  bl 0x259948 <hmiplugin::getCarDataServer()>` ; `0x2ed25c  str r0,[this,#0x148]`**
  → **session+0x148 = the ICarDataServer cache record**;
- also caches `getPluginManager`, `getVehicleDiagnosticsService`, `getRemoteControlService`,
  `getRhmiSpeechDialogService`, `getDataExchangeService`, `getTouchService` singletons.

**Register** — immediately after the ctor the factory performs a virtual hand-off
(`0x2636c4  ldr r3,[r4]; ldr r3,[r3,#8]; blx r3`): the Etch runtime takes ownership of
the session. No server-side session-container store was found in this module (see open
link 2). CDS handles are issued per request by
`CRemotingServer::getNewCdsHandleId 0x26321c` → `ldr r0,[server,#0xd0]` →
`CRemotingSessionId::getNewHandleId 0x186c70` (one shared id allocator at
`CRemotingServer+0xd0`). Static `s_sessionCounter` OBJECT at `0x6d8774`.

**Remove** — virtual deleting dtor `D0 0x2d07d8` (`D1 0x2d0b00`, `D2 0x2d0e20`); no
direct `BL` caller (invoked through the Etch session vtable on disconnect). The dtor
destroys its per-service maps and calls `getPluginManager` to deregister, but **does not
clear +0x148** — correct, because `ICarDataServer` is a shared `libhmiplugin` singleton
the session only caches, not owns. Per-subscription teardown is `cds_dispose(handle)`.

## The missing link — now closed offline [P]

Live path AAIdrive triggers, `cds_addPropertyChangedEventHandler 0x2d3d88`:
```
0x2d4208  ldr   r9,[r5,#0x148]    ; r5 = this (session) -> CDS cache record
0x2d421c  ldrne r9,[r9,#0x8]      ; record+0x8 -> ICarDataServer provider interface
```
`hmiplugin::getCarDataServer() 0x259948` returns that record (epilogue `0x259a8c`
returns `r5` = holder) and its fast path reads the cached interface at **holder+0x8**
(`0x25997c  ldr r0,[r5,#0x8]`).

So, by construction:
```
session (+0x148) --> ICarDataServer cache record --(+0x8)--> CCarDataMainProvider
```
and the native-cache observer reaches the same object the other way:
```
libhmiplugin ICarDataServer registry --> scope node (tls) --(word(tls+0x8))--> CCarDataMainProvider
```
(`tools/native-cache-reader`: `find_cache(b'ICarDataServer')`, `scope_providers` reading
`word(tls+0x8)`; provider vtable-checked as `CCarDataMainProvider`, ctor `0x19bdd0`; RPM
via property `+0x64` = `CEngineSpeed2` proxy, `proxy+0x10` host, request routine
`HmiMain3D 0x20dc374`). **The `+0x8` field is the same field in both paths.** The Etch
session (what AAIdrive drives) and the observer resolve the identical backing provider.

### Proof that session+0x148 is the observer's TLS node (libhmiplugin `2819ea3a…`) [P]

Re-reading `getCarDataServer 0x259948` with the PLT resolved: it calls
`hmiplugin::getInstanceCacheByIdentifier(const char*)` (GOT slot `0x6cf64c`), then makes a
**virtual call** on the returned cache (`0x259968 ldr r3,[r0]; 0x25996c ldr r3,[r3,#0x8];
0x259970 blx r3`) and keeps *that* result as `r5`, finally returning `r5` with
`[r5,#0x8]` as the cached interface. So `session+0x148` is not the named cache — it is
the object that virtual call returns.

- `getInstanceCacheByIdentifier 0x17d90` is a locked lookup over a global name→cache map
  (string-compared), returning the `CPluginInstanceCache` for `"ICarDataServer"`. This is
  the observer's `find_cache(b'ICarDataServer')`.
- The virtual slot called is `CPluginInstanceCache` vtable **vfn0**. Its vtable
  `_ZTVN9hmiplugin20CPluginInstanceCacheE` at `0x300f0`; the object's vptr points at
  `0x300f8`, and `[vptr+0x8] = 0x30100`, whose `R_ARM_ABS32` reloc names
  **`CPluginInstanceCache::getCurrentTLS() 0x17b94`**.
- `getCurrentTLS 0x17b94` takes `getCurrentThreadPluginScope`, reads the scope table at
  **cache+0x18 / +0x1c**, indexes it by the current scope, and returns the per-scope
  **`CPluginInstanceCacheTLS`** node (creating one via `operator new` + `C1 0x16770` if
  absent). The cached interface lives at **TLS+0x8**.

Therefore `session+0x148` is a `CPluginInstanceCacheTLS` node — the **same object type
and the same +0x8 field** the observer reads as `word(tls+0x8)` (observer vtable-checks
`tls` against `plugin_base + tls_vtable`, scope table at `cache+0x18`). Pointer identity
of the backing provider is **guaranteed by construction**, for the scope the session was
created in. The only free variable is *which plugin scope* — see open link 1/4.

## Which process owns the active session [P by construction]

`CRemotingServiceSession` lives in **HmiMain3D's address space**: its ctor binds
in-process `hmiplugin` singletons; `CRemotingProcUnit` is an in-HMI dispatcher unit
(`C2 0x185a48` takes `CHmiMainDispatcher&, CSvcPlatformBase*`); and the observer confirms
`libhmiplugin` + `libhmiremoting` mapped in the live HmiMain3D PID reading that same
`ICarDataServer`. `HmiMain3D` DT_NEEDED lists `libhmiplugin` / `libhmibase` /
`libhmicoding` (remoting is pulled in transitively).

**Known root:** `CRemotingProcUnit::m_pRemotingProcUnit` (static OBJECT `0x6d5974`) →
`getRemotingServer 0x1842fc` → `CRemotingServer` (`C2 0x263a6c`, `run 0x2641d8`, handle
allocator `+0xd0`).

**Transport finding (refines, does not fully close, link 5).** `libhmiremoting` imports
the full socket-server API (`COSSocket::create/initSocket/listen/accept`,
`socket`/`accept@libsocket.so.2`) and carries `$ETCHQUIT` and `0.0.0.0`. But a PLT xref
shows the only callers of `COSSocket::accept` (`0x26521c`) and `COSSocket::listen`
(`0x265920`) are **`CA4ARemoteCaptureServer::run`/`startup`**.

> **Explicit distinction — two different channels, do not conflate.** The raw TCP
> listener found in `libhmiremoting` belongs to the **A4A remote-display *capture*
> channel** (`CA4ARemoteCaptureServer`, bound `0.0.0.0`, in HmiMain3D) — the screen/video
> mirroring path. It is **not** the **RHMI/CDS *session* channel** that AAIdrive's
> `cds_*` calls ride. `CRemotingServer::run 0x2641d8` does **not** call `accept`/`listen`
> directly; the RHMI/CDS session's `etchSessionInfo` is handed to the session factory by
> the Etch runtime, whose socket source is not pinned by these three libraries. So: the
> *capture* channel's listener is proven in-HMI; the exact listener/port for AAIdrive's
> *CDS* channel is still unestablished. The provider-identity result does not depend on
> this — the session object is in HmiMain3D either way.

## Links — status after staging libhmiplugin + libhmibase

1. **[closed by construction; one live check remains] Provider identity.** Proven that
   `session+0x148` is a `CPluginInstanceCacheTLS` whose `+0x8` is the provider, identical
   in type and field to the observer's `word(tls+0x8)`. The remaining on-car check is
   only **scope**: confirm the observer samples the plugin scope the remoting session was
   created in. Read-only, via the existing `tools/native-cache-reader`.
2. **[closed] Session-list root not required.** The "root → provider" path is the
   libhmiplugin registry itself (`getInstanceCacheByIdentifier("ICarDataServer")` →
   `getCurrentTLS` → `+0x8`), which the observer already walks. No Etch session-list
   enumeration is needed to compare providers.
3. **[closed] Holder vs provider identity.** `session+0x148` is the same `tls` node the
   observer reads; `getCarDataServer` reaches it via `CPluginInstanceCache` vfn0 =
   `getCurrentTLS`. (See the libhmiplugin proof above.)
4. **[open, observer-side] Per-scope multiplicity.** The observer caps at 4 providers;
   confirm which scope's provider carries the engine-speed property and that it is the
   remoting/A4A scope. Prior property-state results found no RPM entry in the one
   inspected provider — this is the live gap, now sharply defined as a scope question.
5. **[partly open] RHMI/CDS listener owner/port.** The A4A capture-channel TCP listener
   is proven in-HMI (`CA4ARemoteCaptureServer` via `COSSocket`); the RHMI/CDS channel's
   transport source is not pinned by these libraries. Does not affect the provider
   comparison (the session object is unambiguously in HmiMain3D).

## Missing / not-yet-available files

- Both previously-missing files are now staged (hashes in the table above); links 2 and
  3 are closed as a result.
- **Still unavailable:** the Etch runtime/transport module that supplies the RHMI/CDS
  session's connection (not `libhmiremoting`, `libhmiplugin` or `libhmibase`). Needed
  only to pin link 5 (RHMI channel listener/port); not needed for the provider match.
- `libhmicoding.so` optional; `libstdc++` already present.

## Boundaries

Static review only. The owner's binaries stay private: only addresses, symbol names and
hashes appear here. Live CDS RPM delivery on the M140i, and every item in the
"needs live confirmation" list, remain unverified. HMI loading stays paused.
