#!/bin/bash
# Ubuntu-only host policy checks and QNX assembly. No target ELF or vehicle I/O.
set -euo pipefail
nbt_source=$(cd -- "$(dirname -- "$0")" && pwd)
cd "$nbt_source"
sha256sum -c SHA256SUMS
nbt_out=$(mktemp -d "$HOME/nbt-lookup-stat-review.XXXXXX")
nbt_archive="$nbt_out.tar.gz"
cp README.md DESIGN.md PREPARATION.json stat_policy.h stat_policy.c sdk_contract.c \
    test_policy.py build_review.sh "$nbt_out/"
cp SHA256SUMS "$nbt_out/SOURCE-SHA256SUMS"
python3 --version > "$nbt_out/python-version.txt" 2>&1
if python3 -B test_policy.py > "$nbt_out/host-tests.txt" 2>&1; then
    cat "$nbt_out/host-tests.txt"
else
    cat "$nbt_out/host-tests.txt"; exit 1
fi
nbt_compiler=arm-unknown-nto-qnx6.5.0eabi-gcc
nbt_flags=(-std=gnu99 -O2 -Wall -Wextra -Werror -D_QNX_SOURCE
    -march=armv7-a -mfpu=vfpv3 -mfloat-abi=softfp)
nbt_docker=(sudo docker run --rm --user "$(id -u):$(id -g)"
    -v "$nbt_source:/src:ro" -v "$nbt_out:/out" -w /src
    qnx65-armv7-toolchain:4.9)
"${nbt_docker[@]}" "$nbt_compiler" --version > "$nbt_out/compiler-version.txt"
for nbt_name in stat_policy sdk_contract; do
    "${nbt_docker[@]}" "$nbt_compiler" "${nbt_flags[@]}" -S \
        -o "/out/$nbt_name.s" "/src/$nbt_name.c"
done
"${nbt_docker[@]}" "$nbt_compiler" "${nbt_flags[@]}" -E -P \
    -o /out/sdk_contract.i /src/sdk_contract.c
"${nbt_docker[@]}" "$nbt_compiler" "${nbt_flags[@]}" -dM -E \
    /src/sdk_contract.c > "$nbt_out/sdk_contract.macros.txt"
(cd "$nbt_out" && sha256sum -c SOURCE-SHA256SUMS &&
    sha256sum README.md DESIGN.md PREPARATION.json stat_policy.h stat_policy.c sdk_contract.c \
      test_policy.py build_review.sh SOURCE-SHA256SUMS python-version.txt \
      host-tests.txt compiler-version.txt stat_policy.s sdk_contract.s \
      sdk_contract.i sdk_contract.macros.txt > SHA256SUMS &&
    sha256sum -c SHA256SUMS)
tar -czf "$nbt_archive" -C "$(dirname -- "$nbt_out")" "$(basename -- "$nbt_out")"
sha256sum "$nbt_archive"
echo "Offline stat policy review archive ready: $nbt_archive"
echo 'No target ELF, ARM execution, BMW connection or milestone-7 change.'
