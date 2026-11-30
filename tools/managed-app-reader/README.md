# Existing native managed-app records: read-only observer

Python 3 client, using the unchanged SSHMemory/Snapshot transport from
../native-cache-reader. It observes the existing CAppManager's retained
managed records. It never registers a path, scans, creates an interface/app,
loads a library, invokes a native method, changes memory/files or restarts HMI.
It does not subscribe to CDS or request RPM. Its vehicle mode is untested.

The profile was derived from the actual captured HMI and AppFramework. It
checks six code/header fingerprints and manager/record vtables. At most 32
record pointers are visited. Names use BMW BasicString's refcount/capacity/
length layout, not GNU COW. Selected existing XML/full/init-control and stock
records also report lexical paths, raw managed state, flags, descriptor/app/
connector pointers and the current app vtable. An XML-only object's vtable
must match the captured stock base before it can be reported as that type.

All observed dynamic regions are rechecked, without locking or suspending
HMI. Bounds are 448 reads / 65536 aligned bytes, inside the established
transport limits. Default CLI behavior is mappings-only with zero memory
reads. The AppFramework matcher accepts the full name and the two cropped
forms already seen in pidin output. Missing/conflicting mappings refuse the
observation; no library is loaded to satisfy a check.

A named record is not completed lifecycle evidence. Raw state 4 is set before
start(); raw state 5 is set before activation. autoStart=no may mean no app
instance is created. Missing records describe only this snapshot. Flags and
pointer presence are never repaired or converted into a live RPM verdict.
See the [observation/recovery plan](../../docs/2026-11-30-xml-only-observation-recovery-plan.md).

Offline tests from the repository root:

```sh
python3 -B -m unittest discover -s tools/managed-app-reader -p 'test*.py' -v
```

Sixteen synthetic tests cover present/absent/empty records, native base type,
raw/unknown state, maximum counts, duplicate pointers/names, BMW headers,
termination/lengths, flags, changing regions, wrong fingerprints, short reads,
name cropping, zero-read default and preserved output files. They do not
emulate QNX IPC or establish actual vehicle record contents. The frozen prep
adds a host-only runner and the unchanged 89 cache-reader tests.

A later baseline observation needs a fresh HmiMain3D PID and a new report
filename. Use mappings first; the explicit --inspect-records flag adds reads.
This is only a preflight observer. The XML proposal stays local: the new
stable-open-file discovery mechanism and an appropriate scan/recovery path
are not supplied or proven by this tool.
