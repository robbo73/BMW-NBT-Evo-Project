# Metadata revision-2 native records; capture rejected — 1 December 2026

The original revision-2 capture contains all thirteen native success-profile
records, with program and SSH status 0. The complete capture remains REJECT
because stderr contains two SSH authentication-retry messages. The native
record review and strict capture decision are separate findings; no stderr
was removed, no original result changed, and no relaxed gate was run.

## Original capture verification

Archive `nbt-metadata-r2-results-djpx6iil.tar.gz`: 1248 bytes, SHA-256
`a25a65774789021fbd9df30145939a0ba26ab8b9d7bba733687ec713c3a0a4de`.
Four exact expected ordinary files and one directory; no unexpected members,
links or unsafe paths. All raw lengths/hashes agree with result.json. The
970-byte stdout is exactly the 935-byte capture.log plus the final status-0
shell trailer. Stderr is 76 bytes, exactly:

```text
Permission denied, please try again.\r\n
Permission denied, please try again.\r\n
```

The notation above shows the actual CR/LF endings explicitly. There are no
other stderr bytes. The reviewed, unchanged assessor receives that actual
stderr and reproduces the original REJECT reason: separate byte streams and
empty stderr required. It rejects before checking the native record profile.

Start time: 2026-11-30T21:42:26.475243+00:00, 08:42 on 1 December in Sydney.
Executable pin: `28cdb11b7289749644e40be2fe165a759fecd6bef5c4602153d284e0fec8b50a`.
Parent PID 18665588; helper PID 18669685. Program/SSH both 0, with agreement
between the shell trailer and saved statuses.

## Separate review of the native records

An offline audit checks every one of the thirteen lines against the ordered
reviewed native profile, using original bytes, without supplying empty stderr
to the assessor. All expected identities, PID bounds, fixed fields, counts,
lengths and timing match. Independent decoding confirms the first stat frame's
header/path/tail, including subtype 1, flags 0x880, NUL path and one _IO_STAT.

The recorded checks completed as follows:

- Stat before expiry reported the exact 586-byte 0444 backing-file identity.
- Raw/unbuffered-stdio handles reached their 100-byte control state.
- First frame: policy 0, copied/captured 56, context capacity 2056, offset 0,
  clipped 0. This matches the bounded capacity correction.
- Helper reported exit 0, three accepted lookups (two opens, one stat), zero
  refusals, then the parent reported reaping that same helper with exit 0.
- New open and stat after expiry both reported ENOENT (2).
- Held raw and unbuffered-stdio handles each reported full 586-byte reads,
  seek/tell and successful closes after helper expiry.
- Exact-owned backing/directory cleanup was reported.
- Revision-2 completion candidate elapsed time: 10021 ms.

The counts alone are not descriptor identity proof; the source's separate
identity/data checks and their corresponding records provide the control
context. These are observations from this dummy trial, not HMI or RPM proof.
This audit is not a new capture ACCEPT or an independent view of unlogged
process state. Normal-path logs do not validate emergency/forced-death paths.

## Next work

No rerun is requested now. Preserve both the original rejected capture and
its status. Improve the client's authentication handling offline before any
new capture, so a mistyped password stops before execution instead of adding
retry messages to an otherwise completed trial. The native source and strict
assessor need no alteration to explain this result. Do not suppress or strip
stderr to obtain ACCEPT. A future clean accepted capture, if needed, must be
recorded as a distinct run.

The capacity defect no longer blocks the recorded native controls. HMI
exposure/loading, a supported scan/recovery path, XML/resource admission,
live CDS callbacks and actual RPM remain separate unverified work. Earlier
framework-related restarts remain unresolved. No GitHub push occurred; this
review stays local for the owner's end-of-day update.

[Original-file, gate and native-record audit](evidence/2026-12-01-lookup-metadata-r2-vehicle-audit.json)

## Subsequent distinct clean capture

A [later authentication-client run](2026-12-01-lookup-metadata-auth-vehicle-results.md) now has all four original files verified and unchanged gate/client ACCEPT in 10119 ms with zero-byte stderr. This earlier 10021-ms capture remains REJECT, unchanged.
