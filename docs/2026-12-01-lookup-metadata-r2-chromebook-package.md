# Metadata revision-2 Chromebook package — 1 December 2026

The [owner Ubuntu build](2026-12-01-lookup-metadata-capacity-ubuntu-results.md)
now has a separate `nbt-lookup-metadata-r2-ready` folder and archive to avoid
mixing the original failed revision-1 package. The new package is 29104 bytes,
SHA-256 `886344d2440d85967557ad2163ea823fa80ffe5e28cb04f0c57feb36a3951b54`.
Nine ordinary files, two directories, no links, SDK files or BMW shared
libraries. The local ARM binary has no executable bits.

It pins the 21416-byte owner ELF, SHA-256
`28cdb11b7289749644e40be2fe165a759fecd6bef5c4602153d284e0fec8b50a`,
with RAM destination `/dev/shmem/nbt_lookup_metadata_trial_28cdb11b7289`.
Existing old files and failure evidence remain untouched. The packaged
revision-2 assessor is byte-identical to the reviewed owner input.

A fresh extraction passed check-local and 38 tests: 25 client/mock transport
and 13 unchanged reviewed assessor tests, no skips. Added client cases reject
a capacity above 2056 and the original failed native body even with substituted
zero statuses. The complete ordered gate and separate program/SSH statuses
remain mandatory. These checks used no network, ARM execution or car access.

First vehicle step is copy-ram and exact help-only checks from Chromebook
Linux. Help must identify `lookup-metadata-2` and exit 0. The active trial is
a separate explicit action after checking that output. It revalidates RAM
and help, runs only once, and saves exact streams and assessment beside the
package in `nbt-metadata-r2-run-*`. Refusal or unknown outcome means preserve
the capture and do not retry. No plugin, XML, HMI, CDS or RPM request exists
in this package. Native metadata forwarding and live RPM remain unverified.
No GitHub push was performed.

[Client and full instructions](../tools/lookup-metadata-client/README.md),
[package verification](evidence/2026-12-01-lookup-metadata-r2-package-audit.json).
