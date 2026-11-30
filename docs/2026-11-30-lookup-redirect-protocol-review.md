# Lookup redirect: captured libc protocol and pure prototype — 30 November 2026

Static review of the actual captured QNX libc supports a zero-entry
absolute-path link reply. A separate pure reply builder and conservative
request policy now pass nine host tests. The next owner action remains on
Ubuntu: run those tests and compile the selected SDK bindings to assembly.
No namespace owner, backing file, native executable or car command is supplied.

## Inputs and checked trace

The libc is the previously captured 490310-byte file, SHA-256
`7d1199d75bd1187dc3e1842fa89320e9eb82d7215ccf4ce251edcf033cf46baf`.
The [owner QNX interface capture](2026-11-30-lookup-redirect-ubuntu-results.md)
confirms the header layout and status macros. The static audit checks 25
instruction sites and resolves three imported call stubs through their
relocations: ConnectDetach_r, ConnectAttach and strlen.

| Captured libc site | Source-supported observation |
| --- | --- |
| 0x61b0c–0x61b10 | Normal request producer stores strlen(path)+1 as request path_len |
| 0x60d20–0x60d40 | Receive vector splits a 20-byte reply header from the following payload |
| 0x60db0–0x60dc8 | Link branch recognizes status bits 0x80010000 under its return-type mask |
| 0x612bc | Link handling detaches the old connection through ConnectDetach_r |
| 0x612c4–0x612cc | Clears chroot_len when the optional CHROOT status bit is absent |
| 0x612ec–0x6130c | Reads path_len at +18 and nentries at +16; checks 20+path_len+32*nentries against the receive capacity |
| 0x61310–0x6131c | Zero server entries select direct path retry and copy reply path_len into the outgoing request |
| 0x61350–0x61358 | Tests the first returned path character for slash and takes the absolute-path branch |
| 0x613bc | Retries through the internal connect routine at 0x60bbc |
| 0x60c34–0x60c3c | Reply eflag at +8 propagates into the next request's eflag |

The internal routine begins by calling ConnectAttach. This is consistent
with completing a fresh open through the returned path, rather than serving
file bytes from the redirect process. It is not proof that an actual
registered redirect will behave correctly, or that a later descriptor will
survive namespace-owner death. Those require runtime observation.

The selected prototype uses a 20-byte zeroed header, nentries=0, optional
fields/status bits absent, and an absolute NUL-terminated path immediately
after the header. Its path_len includes the NUL because the client copies
that length into the next request, whose normal producer uses strlen+1.
It does not append a server-entry vector, splice a suffix or depend on the
44-byte C connect structure being a reply format.

## Pure implementation and validation

The [prototype sources](../tools/lookup-reply-prototype/README.md) implement:

- A reply builder restricted to the fixed dummy RAM filename containing a
  PID in 1..2147483647. It takes no arbitrary pathname, opens no file and
  leaves outputs unchanged on failure.
- A conservative request policy accepting only OPEN/COMBINE/COMBINE_CLOSE,
  ioflag 0 or RD=1, zero eflag/extra fields and a single empty matched-path
  tail. Every unreviewed flag, write/create/truncate request and suffix is
  refused. Policy acceptance does not establish actual metadata support.
- A compile-only SDK binding that checks nine constants/layout facts and
  bounded request-field extraction using an explicit received-byte count.
  The future dispatch integration must establish where that count comes
  from. The wrapper is not a registered handler.

All nine host tests pass. They compare complete reply bytes with an
independent Python struct.pack oracle, check PID extremes and every short
capacity, ensure failed builds leave outputs untouched, and exercise null,
flag-bit, subtype, suffix/traversal and extra-field refusals. Only a locally
built temporary Linux shared library is loaded for these tests; it is
removed afterwards. No target library is loaded or produced.

The SDK binding also passes a 32-bit Linux syntax-only check against the
exact declarations/macros from the owner's latest capture. Bash syntax and
frozen package membership/hashes are checked. This is not a fresh QNX
compiler result for the prototype; the source-only Ubuntu preparation
provides that next check without linking or running ARM code.

## Runtime boundaries remain open

No resmgr_attach, dispatch loop, helper timer, backing-file creation or
namespace revocation has been implemented. Exact registration exclusivity,
combined operations, actual request flags and metadata behavior remain
untested. An exact-file redirect would not itself implement directory
enumeration for HMI plugin discovery.

A later isolated dummy helper needs bounded client/controller behavior and
independent checks that redirected raw and stdio descriptors remain usable
after normal expiry and forced death, while new opens fail. Any retained
backing files must outlive all readers and be cleaned only with confirmed
ownership/lifetime. No existing endpoint is repurposed for real XML.

These sources neither change milestone-7 nor request CDS/RPM. The HMI scan,
recovery, UI-ID and custom-library issues remain under the existing plan.
Derived static/build metadata is in the
[audit](evidence/2026-11-30-lookup-redirect-protocol-audit.json); original
libc, disassembly and SDK-derived captures stay outside Git.

## Owner build failures and direct IOV correction

The first owner prototype build stopped at sdk_contract.c: `_RESMGR_PTR`
expanded to SETIOV, which was not declared by that translation unit's selected
includes. The host surrogate had supplied macros separately and therefore
missed the include dependency. An attempted explicit sys/neutrino.h include
and guard also failed on the owner toolchain; that attempted fix is superseded.

The current source removes the added header/guard and the SETIOV-dependent
macro use. It directly assigns context->iov[0].iov_base and iov_len, retains
_IO_SET_CONNECT_RET, and returns _RESMGR_NPARTS(1). These are the exact
operations in the previously captured macro expansion and ARM assembly:
status at +72, IOV base/length at +84/+88, and callback return -1.

The revised wrapper passes a 32-bit local compilation using captured QNX
declarations, with SETIOV deliberately undefined. Warnings remain errors.
This confirms the missing macro is no longer a compile dependency; a new
actual QNX build is still pending. No target code ran in either failed
attempt. The portable reply builder, policy and tests are unchanged.

The guarded repair for the existing Ubuntu extraction preserves its current
source and manifest, and reproduces repository bytes exactly. Current
SDK source SHA-256:

```text
2e16800687ccbe97cd36308a80e2bd86be9ef7b0b65a441f944e3b0505eafefb
```

Owner follow-up: the [corrected Ubuntu output](2026-11-30-lookup-reply-ubuntu-results.md)
now verifies all six source pins, thirteen output hashes, nine host tests and
nine SDK compile-time checks. The actual ARM assembly confirms status/IOV
stores and no SETIOV dependency. This resolves the build blocker above;
native redirect and opened-file lifetime remain untested.
