#!/bin/bash
# Ubuntu-only cross-build/review. Never execute the resulting ARM ELF.
set -euo pipefail
nbt_tool=$(cd -- "$(dirname -- "$0")" && pwd)
nbt_prep=$(cd -- "$nbt_tool/../.." && pwd)
cd "$nbt_prep"
sha256sum -c SHA256SUMS
nbt_out=$(mktemp -d "$HOME/nbt-lookup-metadata-review.XXXXXX")
nbt_archive="$nbt_out.tar.gz"
cp README.md PREPARATION.json "$nbt_out/"
cp -R tools "$nbt_out/"
cp SHA256SUMS "$nbt_out/SOURCE-SHA256SUMS"
python3 --version > "$nbt_out/python-version.txt" 2>&1
for nbt_suite in lookup-stat-prototype lookup-stat-frame lookup-metadata-trial; do
    if python3 -B -m unittest discover -s "tools/$nbt_suite" -p 'test*.py' -v \
        > "$nbt_out/$nbt_suite-tests.txt" 2>&1; then
        cat "$nbt_out/$nbt_suite-tests.txt"
    else
        cat "$nbt_out/$nbt_suite-tests.txt"; exit 1
    fi
done
mkdir "$nbt_out/build-qnx"
nbt_compiler=arm-unknown-nto-qnx6.5.0eabi-gcc
nbt_flags=(-std=gnu99 -O2 -Wall -Wextra -Werror -D_QNX_SOURCE
    -march=armv7-a -mfpu=vfpv3 -mfloat-abi=softfp
    -I/src/tools/lookup-reply-prototype -I/src/tools/lookup-stat-prototype
    -I/src/tools/lookup-stat-frame -I/src/tools/lookup-metadata-trial)
nbt_docker=(sudo docker run --rm --user "$(id -u):$(id -g)"
    -v "$nbt_prep:/src:ro" -v "$nbt_out:/out" -w /src
    qnx65-armv7-toolchain:4.9)
nbt_sources=(
    /src/tools/lookup-metadata-trial/metadata_trial.c
    /src/tools/lookup-metadata-trial/metadata_reply.c
    /src/tools/lookup-reply-prototype/redirect_reply.c
    /src/tools/lookup-reply-prototype/sdk_contract.c
    /src/tools/lookup-stat-prototype/stat_policy.c
    /src/tools/lookup-stat-frame/stat_frame.c
    /src/tools/lookup-stat-frame/sdk_contract.c)
nbt_binary="$nbt_out/build-qnx/nbt_lookup_metadata_trial"
"${nbt_docker[@]}" "$nbt_compiler" --version > "$nbt_out/compiler-version.txt"
"${nbt_docker[@]}" "$nbt_compiler" "${nbt_flags[@]}" \
    -o /out/build-qnx/nbt_lookup_metadata_trial "${nbt_sources[@]}"
"${nbt_docker[@]}" "$nbt_compiler" "${nbt_flags[@]}" -E -P \
    -o /out/build-qnx/metadata_trial.i "${nbt_sources[0]}"
"${nbt_docker[@]}" "$nbt_compiler" "${nbt_flags[@]}" -S \
    -o /out/build-qnx/metadata_trial.s "${nbt_sources[0]}"
# Capture the corrected pure parser and all SDK capacity/layout assertions.
for nbt_name in stat_frame sdk_contract; do
    "${nbt_docker[@]}" "$nbt_compiler" "${nbt_flags[@]}" -S \
        -o "/out/build-qnx/$nbt_name.s" "/src/tools/lookup-stat-frame/$nbt_name.c"
done
"${nbt_docker[@]}" "$nbt_compiler" "${nbt_flags[@]}" -E -P \
    -o /out/build-qnx/stat_sdk_contract.i /src/tools/lookup-stat-frame/sdk_contract.c
readelf -h "$nbt_binary" > "$nbt_binary.header.txt"
readelf -l "$nbt_binary" > "$nbt_binary.programs.txt"
readelf -d "$nbt_binary" > "$nbt_binary.dynamic.txt"
readelf -r --wide "$nbt_binary" > "$nbt_binary.relocations.txt"
readelf --dyn-syms --wide "$nbt_binary" > "$nbt_binary.symbols.txt"
python3 - "$nbt_binary" <<'PY'
from pathlib import Path
import sys
data=Path(sys.argv[1]).read_bytes()
assert data.startswith(b'\x7fELF'), 'Missing target ELF'
for forbidden in (b'host-standin',b'NBT_TEST_CASE',b'NBT_TEST_WAIT',b'NBT_TEST_CLOCK',
                  b'NBT_TEST_STAT',b'HOST_UNOWNED_SIGNAL',b'HOST_STAT_INJECTED',
                  b'nbt_host_stat',b'nbt_forwarded_stat',b'--forced-death'):
    assert forbidden not in data, 'Host/unsupported marker in target ELF'
assert b'lookup-metadata-2' in data and b'lookup-metadata-1' not in data
assert b'STAT_FRAME policy=' in data
print('Target ELF produced; host markers absent. No ARM execution.')
PY
(cd "$nbt_out" && sha256sum -c SOURCE-SHA256SUMS)
python3 - "$nbt_out" <<'PY'
from pathlib import Path
import hashlib
import sys
root=Path(sys.argv[1])
files=sorted(p for p in root.rglob('*') if p.is_file() and p!=root/'SHA256SUMS')
(root/'SHA256SUMS').write_text(''.join(
    hashlib.sha256(p.read_bytes()).hexdigest()+'  '+p.relative_to(root).as_posix()+'\n'
    for p in files))
PY
(cd "$nbt_out" && sha256sum -c SHA256SUMS)
tar -czf "$nbt_archive" -C "$(dirname -- "$nbt_out")" "$(basename -- "$nbt_out")"
sha256sum "$nbt_archive"
echo "Offline metadata review archive ready: $nbt_archive"
echo 'No milestone-7 change, BMW connection, target execution or installation.'
