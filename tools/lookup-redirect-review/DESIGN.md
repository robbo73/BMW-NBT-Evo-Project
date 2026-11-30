# Lookup-only redirect: questions before a dummy prototype

## Required behavior

The candidate separates **new pathname lookups** from an already-open file.
A short-lived namespace owner would redirect a fixed dummy name to an
ordinary immutable RAM file. After a completed open, reads/seeks/close
should be handled by the RAM filesystem without the lookup owner's
involvement. Owner expiry or forced death should prevent new opens through
the dummy name while leaving the earlier descriptor usable.

This is a design hypothesis. It is not established by the earlier endpoint,
symlink or held-descriptor experiments. An ordinary persistent symlink to a
RAM file would not by itself revoke future opens when a helper dies.

## Existing evidence

The captured QNX 6.5 preprocessed SDK has a connect-link reply structure,
the LINK status bit and the `_IO_SET_CONNECT_RET` macro. The latter adds
`_IO_CONNECT_RET_FLAG`; setting only the LINK bit must not be assumed to
be the complete reply contract. The focused compilation captures these
interfaces from the actual installed compiler, including ARM layout.

The native HMI reader's failed-seek/ftell handling remains a blocker for
an expiring **data** provider. The next mechanism must not deliberately
invalidate a descriptor while the HMI might use it. No actual manifest or
plugin root belongs in the prototype.

## Protocol questions still open

- Which combined-open/stat forms reach the connect handler, and which
  requests must be rejected rather than passed through?
- What exact header fields, status flags, NUL-inclusive path length and
  trailing path layout does the QNX client require for an absolute redirect?
  How are remaining path components, chroot, eflag and file_type handled?
- Does the client's completed open connect directly to the backing RAM
  filesystem, and how can the test verify this independently of libc cache?
- How do stat, lstat and readlink differ on this process-owned name? A
  later HMI directory scan may need more than an exact-file open redirect.
- Is registration exclusive, and how are existing names, alternate path
  spellings, suffixes, traversal and write/create/truncate flags refused?
- Which cleanup and owner-death behaviors are supplied by QNX, and what
  ordinary backing files remain for inspection or later removal?

Header availability and compilation do not answer those runtime questions.
Do not publish an implementation based only on the presence of the struct.

## Smallest eventual isolated trial

Only after reply semantics are reviewed, use fixed dummy binary bytes and
names outside every plugin directory. Establish direct backing-file
identity and contents, redirected open/stat and complete stdio operations.
Keep a raw and a stdio descriptor open across normal namespace-owner expiry
and separately forced death. Perform post-expiry syscalls that cannot be
satisfied solely from libc's buffered bytes. Bound clients independently;
prove new opens fail and existing read/seek/close operations remain usable.
Preserve exact exit/transport status, request traces and backing-byte hashes.

No such trial is supplied by this SDK capture. A successful dummy prototype
would address only opened-file lifetime. It would not establish a supported
single HMI scan/restart path, record admission, resource/UI safety, custom
plugin stability, CDS delivery or live RPM.
