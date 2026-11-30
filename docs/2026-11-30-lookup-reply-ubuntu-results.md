# Lookup reply prototype: owner Ubuntu build — 30 November 2026

The corrected source now passes the owner host tests and QNX assembly build.
All saved source/output hashes agree with the corrected preparation. The
previous SETIOV compilation blocker is resolved by direct IOV assignments.
This verifies the pure reply builder, policy and selected SDK compilation;
it does not implement or run a QNX redirect service.

## Verified upload

Archive `nbt-lookup-reply-review.Ur799T.tar.gz`, 23532 bytes, SHA-256:

```text
85cf160f83d04b0ed0767e86b443d14185a6d53252cc9a5084c1df58edd79055
```

Exactly one directory and fourteen ordinary files are present. All thirteen
output-manifest entries and six source pins match. The sources and source
manifest equal the corrected repository/preparation bytes, including
sdk_contract.c SHA-256
`2e16800687ccbe97cd36308a80e2bd86be9ef7b0b65a441f944e3b0505eafefb`.
The verified script retains -Wall, -Wextra and -Werror. No ELF, links,
backup files or unexpected archive members are present.

| Check | Uploaded result |
| --- | --- |
| Python | 3.8.10 |
| Host tests | All nine pinned test names pass, no skips; 0.028 seconds |
| QNX compiler | arm-unknown-nto-qnx6.5.0eabi-gcc (GCC) 4.9.4 |
| Assembly architecture | ARMv7-A / VFPv3 |
| SDK compile-time checks | All nine compile successfully |
| Target link/execution | None; assembly and preprocessed text only |

The host log reports execution; inspection checks its contents, pinned source
names and artifact consistency rather than independently watching the VM.
The review does not repeat the QNX build or run ARM code.

## Assembly inspection

The corrected reply wrapper writes status bits 0x80010000 at context+72,
the IOV buffer pointer at +84 and length at +88, then returns -1 for one
reply part. It emits no function call and has no SETIOV dependency. These
are the operations seen in the earlier captured SDK macro/assembly, with
the include-dependent convenience macro removed.

The request wrapper checks null/fixed-header bounds and message type 0x100,
reads path_len at +34, compares it with available bytes after the 40-byte
fixed header, and only then forwards the fields/path to the pure policy.
That code compiles against the selected SDK types. The runtime caller still
needs to establish the actual received byte count; no dispatcher is supplied.

The portable builder's ARM output uses the fixed dummy pathname, zeroes the
20-byte reply header, stores path_len at +18/+19 and copies the path at +20.
Its external calls are only snprintf, memset and memcpy. The policy emits
the reviewed subtype, flag, extra-field and empty-tail checks. No namespace
attachment, backing-file creation or actual reply transmission is present.

## Next scope

No repeat of this host/SDK build is required. Next implementation work can
remain on Ubuntu: a separate isolated dummy namespace owner and its bounded
client/controller, using this reviewed codec. A target execution package is not yet supplied.

Native redirect acceptance, metadata/registration behavior, completed-open
ownership and handle survival after namespace-owner expiry/death remain
untested. An exact-file redirect also would not implement HMI directory
enumeration. The XML lifetime/scan/recovery gates, custom-plugin stability
and live CDS/RPM remain unresolved. There is no BMW test requested by this
build result, and milestone-7 is unchanged.

Original SDK-derived outputs remain outside Git. The committed
[audit metadata](evidence/2026-11-30-lookup-reply-ubuntu-audit.json) preserves
all file hashes, test counts and selected assembly checks. See the
[protocol review](2026-11-30-lookup-redirect-protocol-review.md) for the
captured libc trace and the scope of the pure prototype.
