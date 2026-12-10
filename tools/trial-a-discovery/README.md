# Trial A: entry packaging, discovery comparison and owner-run recovery

Host-side tools for the persistent XML-only Trial A. **Trial A is still
unscheduled and HMI loading is still paused.** Nothing here was run on the car.
See the [hand-off](../../docs/2026-12-10-trial-a-discovery-and-recovery-handoff.md).

| File | What it does | Touches the car? |
| --- | --- | --- |
| `assemble_trial_a.py` | Copies the four reviewed files flat into `<out>/var/opt/hmi/data/rw/Plugins/NbtAadXmlOnlyCheck/`, checks each one against the recorded hashes, and writes `TRIAL-A-LAYOUT.json` + `SHA256SUMS` outside the entry folder. Refuses output inside this checkout. | No |
| `manifest_scan_rule.py` | Linux model of the static `rw/Plugins` manifest selection (two levels, exact case-sensitive `.manifest` tail, stat follows links, not a directory). | No |
| `discovery_compare.py` | Compares two `managed-app-reader --inspect-records` reports under the **proposed** "discovered" definition. | No: it reads saved JSON |
| `trial_a_recovery.py` + `trial_a_remote.sh` | Owner-run recovery over Jacinto SSH and QNET: `selftest`, `check`, `remove` (asks you to type back the exact path), `verify-absent`. Never uses `-f`/`-r` and never restarts anything. | **Yes, when the owner runs it.** Only `remove` writes. |

## Offline tests

```sh
python3 -B -m unittest discover -s tools/trial-a-discovery -p 'test*.py' -v
```

30 tests. The recovery script runs against a fixture tree under
`NBT_FIXTURE_ROOT` using `dash`, `bash --posix` and `busybox sh`.
The test that injects a mid-removal failure skips busybox, because its
built-in `rm` ignores the PATH shim. The QNX Jacinto shell itself is
not tested. The real-payload test runs only when
`~/nbt-xml-only-review.v4kxtp03/NbtAadXmlOnlyCheck` exists.

## Usage

```sh
# Offline: assemble and hash the entry (output must be outside the checkout)
python3 -B tools/trial-a-discovery/assemble_trial_a.py --output ~/trial-a-entry

# Offline: compare two saved observer reports
python3 -B tools/trial-a-discovery/discovery_compare.py \
    --before baseline.json --after after.json \
    --lifecycle-before 4766 --lifecycle-after 4767 --output verdict.json

# Owner only, during an authorized trial (not scheduled):
python3 -B tools/trial-a-discovery/trial_a_recovery.py selftest --transcript t0.txt
python3 -B tools/trial-a-discovery/trial_a_recovery.py check    --transcript t1.txt
python3 -B tools/trial-a-discovery/trial_a_recovery.py remove   --transcript t2.txt
#   ... knob restart (owner, physical) ...
python3 -B tools/trial-a-discovery/trial_a_recovery.py verify-absent --transcript t3.txt
```

`NBT_FIXTURE_ROOT` is for tests only. The wrapper never sets it, and the
script prints `FIXTURE MODE` whenever it is set.
