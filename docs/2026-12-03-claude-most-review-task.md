# Claude task: MOST schema and correlation — offline review only

Codex is prioritising CDS RPM at the owner's request. Please take this bounded
MOST investigation independently; do not expand it into HMI/plugin work or
write a new worker yet.

## Inputs and current state

Public repository: https://github.com/robbo73/BMW-NBT-Evo-Project
Published base: `88ff42b994dd7e47740522724c992ac7c7ee476d`.
The attached 3 December notes/decoder/audits are newer than that commit and
have not been pushed. Read them before relying on the published checkpoint.
Existing 32/14/26 host reviews and the new 21 decoder tests already passed on
the owner's Ubuntu. No rerun of those suites is requested.

Start with `docs/2026-12-03-dsi-field-mapping.md`, the decoder DESIGN.md and
the static field audit. Both supplied DSI bases have 49 selected patterns
checked. The upstream reference is pinned at
`inotbarnacle/ID6_apps_prerelease@8567abaadd1305965b3ad39e3222575cd49c507d`.
The relevant source hashes and actual library hashes are in the audit and
decoder PROVENANCE.json. Use matching original BMW files already available
to you; the handoff deliberately excludes BMW binaries and SDK output.

## Two questions to answer from primary code

1. **MOST message schema.** Find the actual stock caller/service serialization
   and decoding for the candidate MOST client interface (upstream calls it
   DSYSMOSTServer). Confirm or correct the event/type IDs, field order,
   kind/flags/operation meanings, device address roles and message-client
   word. Generic DSI alignment is proved separately; it does not prove the
   service schema. Cite stock function/symbol addresses and input hashes.
2. **Correlation.** Establish how, if at all, an incoming registered
   informationProcessMessage can be associated with the one-shot request.
   Keep header word3/callback cookie, message-client word and the cookie
   passed to DSIClientSendRequest distinct. What reliably excludes an echoed
   send, transmission status, unrelated/old status or another client's reply?
   If the code cannot establish this, identify the missing contract/evidence.

The upstream fake Read ignores alignment and returns zero; its fake DME
packs a 29-byte prefix. Given its logical schema, native DSI alignment yields
32 bytes. The attached decoder keeps these explicit and refuses QNX builds.
It does not establish live schema, session echo or a native profile. Do not
use fake tests or a zero routing-issues result as primary proof.

## Deliverable and boundaries

Return **one Markdown note**, with primary findings, source-only hypotheses,
unresolved questions and the smallest next offline step. If a required primary
file is missing, name the exact file/symbol and why it is needed; do not guess
or propose active vehicle tests to fill the gap. Include only limited excerpts/
derived metadata, not full BMW code or binaries.

Do not modify the active decoder, queue, protocol model, assessor or GitHub
checkout. No build/install, library loading, process probing, car commands,
diagnostic requests or HMI changes. Do not treat this task as approval to
resume the earlier native execution trials. Live MOST RPM remains unverified.
