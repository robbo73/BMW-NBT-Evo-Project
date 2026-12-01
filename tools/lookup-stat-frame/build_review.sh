#!/bin/bash
# Offline only: host checks, then SDK preprocessing/assembly; no target link/run.
set -euo pipefail
nbt_tool=$(cd -- "$(dirname -- "$0")" && pwd)
nbt_prep=$(cd -- "$nbt_tool/../.." && pwd)
cd "$nbt_prep"
sha256sum -c SHA256SUMS
nbt_out=$(mktemp -d "$HOME/nbt-lookup-stat-frame-review.XXXXXX")
nbt_archive="$nbt_out.tar.gz"
cp README.md PREPARATION.json "$nbt_out/"
cp -R tools "$nbt_out/"
cp SHA256SUMS "$nbt_out/SOURCE-SHA256SUMS"
python3 --version > "$nbt_out/python-version.txt" 2>&1
for nbt_suite in lookup-stat-prototype lookup-stat-frame; do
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
    -I/src/tools/lookup-stat-prototype)
nbt_docker=(sudo docker run --rm --user "$(id -u):$(id -g)"
    -v "$nbt_prep:/src:ro" -v "$nbt_out:/out" -w /src
    qnx65-armv7-toolchain:4.9)
"${nbt_docker[@]}" "$nbt_compiler" --version > "$nbt_out/compiler-version.txt"
"${nbt_docker[@]}" "$nbt_compiler" "${nbt_flags[@]}" -S \
    -o /out/build-qnx/stat_policy.s /src/tools/lookup-stat-prototype/stat_policy.c
for nbt_name in stat_frame sdk_contract; do
    "${nbt_docker[@]}" "$nbt_compiler" "${nbt_flags[@]}" -S \
        -o "/out/build-qnx/$nbt_name.s" "/src/tools/lookup-stat-frame/$nbt_name.c"
done
"${nbt_docker[@]}" "$nbt_compiler" "${nbt_flags[@]}" -E -P \
    -o /out/build-qnx/sdk_contract.i /src/tools/lookup-stat-frame/sdk_contract.c
"${nbt_docker[@]}" "$nbt_compiler" "${nbt_flags[@]}" -dM -E \
    /src/tools/lookup-stat-frame/sdk_contract.c > "$nbt_out/build-qnx/sdk_contract.macros.txt"
(cd "$nbt_out" && sha256sum -c SOURCE-SHA256SUMS)
python3 - "$nbt_out" <<'PY'
from pathlib import Path
import hashlib
import sys
root = Path(sys.argv[1])
files = sorted(p for p in root.rglob('*') if p.is_file() and p != root/'SHA256SUMS')
assert not any(p.read_bytes().startswith(b'\x7fELF') for p in files), 'Unexpected ELF output'
(root/'SHA256SUMS').write_text(''.join(
    hashlib.sha256(p.read_bytes()).hexdigest()+'  '+p.relative_to(root).as_posix()+'\n'
    for p in files))
PY
(cd "$nbt_out" && sha256sum -c SHA256SUMS)
tar -czf "$nbt_archive" -C "$(dirname -- "$nbt_out")" "$(basename -- "$nbt_out")"
sha256sum "$nbt_archive"
echo "Offline frame review archive ready: $nbt_archive"
echo 'No target ELF, ARM execution, BMW connection, forwarding or milestone-7 change.'
