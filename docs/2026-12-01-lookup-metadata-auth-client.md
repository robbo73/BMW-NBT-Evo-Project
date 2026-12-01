# Metadata capture authentication update — 1 December 2026

The client now limits each SSH connection to one password prompt, with
`PreferredAuthentications=password`, `NumberOfPasswordPrompts=1`,
`BatchMode=no`, one connection attempt, `ControlMaster=no` and
`ControlPath=none`. OpenSSH authentication precedes remote execution: a wrong
password ends that connection, rather than allowing another password attempt
to succeed with retry messages left in a completed capture's stderr. This
uses the existing password access and host-key settings; it changes no keys,
passwords, BMW services or SSH server configuration. No password is stored.

Client revision `metadata-capture-auth-1` is saved independently of native
revision 2. SSH status is now retained even if no program trailer is captured.
There are no automatic retries and no stderr suppression/whitelist. A failed
read-back/help check stops before the active trial. Unknown final-connection
outcomes remain rejected and must be reviewed before another invocation.
Multiple separate checks still mean multiple separate password prompts.

Native executable, strict assessor, assessor tests and owner audit are
byte-identical to the reviewed revision-2 package. The [historical capture](2026-12-01-lookup-metadata-r2-vehicle-results.md)
remains unchanged as REJECT, with its separately verified native records.
This update does not silently reassess or rerun it. No Ubuntu/native rebuild
is needed and no new car connection or trial was performed.

The new `nbt-lookup-metadata-auth-ready.tar.gz` is 30563 bytes, SHA-256
`837adae9c6b79122bbb55dd8b1b2d6d952e28d59f302e6ae6468f81a65e06209`.
A fresh extraction verified local pins and passed 44 checks with no skips:
31 client plus 13 unchanged assessor. The six added cases check real OpenSSH
configuration precedence using `ssh -G` without connecting, preflight stop
before an active command, final auth-failure capture/status preservation,
continued rejection of exact historical retry messages, and distinct client
revision recording. They do not establish live target authentication behavior.

Nine ordinary files and two directories; no links or executable ARM file
modes. The included ARM data file is still SHA-256
`28cdb11b7289749644e40be2fe165a759fecd6bef5c4602153d284e0fec8b50a`,
21416 bytes. Frozen source/build audits still guard packaging.

Next step is offline Chromebook extraction, local verification and host tests.
No BMW connection is requested for installation. A later distinct capture,
if requested, must have its own exact streams and genuine status/gate checks.
HMI loading/admission, recovery/scan and actual live RPM remain separate.
All updates remain local pending the owner's end-of-day GitHub update.

[Client instructions](../tools/lookup-metadata-client/README.md),
[fresh-extraction audit](evidence/2026-12-01-lookup-metadata-auth-client-audit.json).
