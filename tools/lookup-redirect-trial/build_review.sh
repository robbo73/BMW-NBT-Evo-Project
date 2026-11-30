#!/bin/bash
# Offline owner review only: host tests and cross-build; never run ARM code.
set -euo pipefail
nbt_tool=$(cd -- "$(dirname -- "$0")" && pwd)
nbt_prep=$(cd -- "$nbt_tool/../.." && pwd)
cd "$nbt_prep"
sha256sum -c SHA256SUMS
nbt_out=$(mktemp -d "$HOME/nbt-lookup-trial-review.XXXXXX")
nbt_archive="$nbt_out.tar.gz"
cp README.md PREPARATION.json "$nbt_out/"
cp -R tools "$nbt_out/"
cp SHA256SUMS "$nbt_out/SOURCE-SHA256SUMS"
python3 --version > "$nbt_out/python-version.txt" 2>&1
for nbt_suite in lookup-reply-prototype lookup-redirect-trial; do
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
    -I/src/tools/lookup-reply-prototype)
nbt_docker=(sudo docker run --rm --user "$(id -u):$(id -g)"
    -v "$nbt_prep:/src:ro" -v "$nbt_out:/out" -w /src
    qnx65-armv7-toolchain:4.9)
nbt_main=/src/tools/lookup-redirect-trial/lookup_trial.c
nbt_proto=/src/tools/lookup-reply-prototype
nbt_binary="$nbt_out/build-qnx/nbt_lookup_redirect_trial"
"${nbt_docker[@]}" "$nbt_compiler" --version > "$nbt_out/compiler-version.txt"
"${nbt_docker[@]}" "$nbt_compiler" "${nbt_flags[@]}" -o /out/build-qnx/nbt_lookup_redirect_trial \
    "$nbt_main" "$nbt_proto/redirect_reply.c" "$nbt_proto/sdk_contract.c"
"${nbt_docker[@]}" "$nbt_compiler" "${nbt_flags[@]}" -E -P \
    -o /out/build-qnx/lookup_trial.i "$nbt_main"
"${nbt_docker[@]}" "$nbt_compiler" "${nbt_flags[@]}" -S \
    -o /out/build-qnx/lookup_trial.s "$nbt_main"
readelf -h "$nbt_binary" > "$nbt_binary.header.txt"
readelf -l "$nbt_binary" > "$nbt_binary.programs.txt"
readelf -d "$nbt_binary" > "$nbt_binary.dynamic.txt"
readelf -r --wide "$nbt_binary" > "$nbt_binary.relocations.txt"
readelf --dyn-syms --wide "$nbt_binary" > "$nbt_binary.symbols.txt"
python3 - "$nbt_binary" <<'PY'
from pathlib import Path
import sys
data = Path(sys.argv[1]).read_bytes()
assert data.startswith(b'\x7fELF'), 'Missing ELF output'
for forbidden in (b'host-standin', b'NBT_TEST_CASE', b'NBT_TEST_WAIT',
                  b'NBT_TEST_CLOCK', b'HOST_UNOWNED_SIGNAL'):
    assert forbidden not in data, 'Host fixture marker in target binary'
print('Target ELF produced; host stand-in/fault markers absent. No ARM execution.')
PY
(cd "$nbt_out" && sha256sum -c SOURCE-SHA256SUMS)
python3 - "$nbt_out" <<'PY'
import hashlib
from pathlib import Path
import sys
root = Path(sys.argv[1])
paths = sorted(p for p in root.rglob('*') if p.is_file() and p != root/'SHA256SUMS')
(root/'SHA256SUMS').write_text(''.join(
    hashlib.sha256(p.read_bytes()).hexdigest() + '  ' + p.relative_to(root).as_posix() + '\n'
    for p in paths))
PY
(cd "$nbt_out" && sha256sum -c SHA256SUMS)
tar -czf "$nbt_archive" -C "$(dirname -- "$nbt_out")" "$(basename -- "$nbt_out")"
sha256sum "$nbt_archive"
echo "Offline trial review archive ready: $nbt_archive"
echo 'No milestone-7 changes, BMW connection, target execution or installation performed.'
