# First managed-record vehicle baseline — 30 November 2026

The owner-pasted native report completed with an empty retained-record vector
in the inspected CAppManager. The reader used the reviewed profile, passed
its code/header fingerprints and manager-vtable check, and rechecked the
observed dynamic regions. This is a successful read-only **empty-manager
baseline**, not an app-admission, lifecycle, CDS or RPM result.

## Reported observation

The Chromebook checkout fast-forwarded to ed06785 and all managed-reader
and unchanged cache-reader source hashes passed before this observation.
The uploaded terminal text for the preceding mappings-only operation showed
PID 278582, fixed-address HMI, AppFramework mapping 0x780bb000, completed
status and zero memory reads. The following record-mode result was pasted
into the chat by the owner:

| Field | Value |
| --- | --- |
| HmiMain3D PID | 278582 |
| Profile SHA-256 | 89ee2cf720bf1cf1937d35a439bc9757a994e6bdc40a15c3aa19ce295effc096 |
| CAppManager address | 0x0a5446a0 |
| Retained record count | 0 |
| Record list | Empty |
| NbtAadXmlOnlyCheck / NbtAadInitCheck / NbtAad | All absent from this vector snapshot |
| Process-memory reads / aligned bytes | 18 / 1024 |
| Result | completed |
| Snapshot consistency | Best effort, rechecked; not atomic |

The reported read totals also match the empty branch of the exact reader:
its six fingerprint spans total 496 bytes, read twice (992 bytes); the
singleton pointer, manager vtable and vector/count header total 16 bytes,
also read twice (32 bytes). Twelve fingerprint reads and six metadata reads
account for all 18 calls. No record pointer or record string is followed
when the count is zero. The existing synthetic empty-manager test covers
this branch; no new host tests were required for this evidence note.

Local originals remain on the Chromebook in
`~/bmw-idrive/nbt-managed-records.CX29A6/`: mappings.json and
records-baseline.json. The latter original file has not yet been uploaded,
so this note records the terminal-pasted result, not a verified archive or
byte-for-byte comparison with that saved JSON. The derived
[audit metadata](evidence/2026-11-30-managed-record-baseline-audit.json)
separates those evidence states.

## Interpretation and remaining gates

This confirms the reader can reach the existing manager and handle its
empty vector on the vehicle. It does not exercise record vtables, BMW
record-name/path strings, record flags, app pointers or native base-app type
checks. Those remain unvalidated on real nonempty records. No named stock
record was available as a native layout control in this snapshot.

An empty vector does not establish that the directories were never scanned,
that all stock apps use this manager, that no record existed earlier, or
that a future XML-only proposal would be admitted. Do not create a record,
load a library, interact with an app or force a scan to obtain a nonempty
control. The observation performed no exposure, native call, write, signal,
restart or CDS subscription.

The [observation/recovery plan](2026-11-30-xml-only-observation-recovery-plan.md)
remains gated by stable opened-file lifetime, a supported scan/recovery path
and containment/UI-ID review. The next implementation work can be offline:
review the lookup-only redirect design and its QNX SDK interfaces before
building any isolated dummy prototype. The existing expiring data endpoint
is not approved to serve a real manifest. No further car operation is
needed merely to repeat this completed baseline. Live RPM and safe custom
plugin execution remain unverified.
