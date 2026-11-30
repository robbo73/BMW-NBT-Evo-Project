#!/bin/bash
# Ubuntu-only SDK capture. No linking, ARM execution or BMW connection.
set -euo pipefail
nbt_source=$(cd -- "$(dirname -- "$0")" && pwd)
cd "$nbt_source"
sha256sum -c SHA256SUMS

nbt_out=$(mktemp -d "$HOME/nbt-lookup-api-review.XXXXXX")
nbt_archive="$nbt_out.tar.gz"
nbt_compiler=arm-unknown-nto-qnx6.5.0eabi-gcc
nbt_flags=(-std=gnu99 -O2 -Wall -Wextra -Werror -D_QNX_SOURCE
    -march=armv7-a -mfpu=vfpv3 -mfloat-abi=softfp)
nbt_docker=(sudo docker run --rm --user "$(id -u):$(id -g)"
    -v "$nbt_source:/src:ro" -v "$nbt_out:/out" -w /src
    qnx65-armv7-toolchain:4.9)

cp lookup_api.c capture_review.sh README.md DESIGN.md "$nbt_out/"
cp SHA256SUMS "$nbt_out/SOURCE-SHA256SUMS"
"${nbt_docker[@]}" "$nbt_compiler" --version > "$nbt_out/compiler-version.txt"
"${nbt_docker[@]}" "$nbt_compiler" "${nbt_flags[@]}" -E -P \
    -o /out/lookup_api.i /src/lookup_api.c
"${nbt_docker[@]}" "$nbt_compiler" "${nbt_flags[@]}" -dM -E \
    /src/lookup_api.c > "$nbt_out/lookup_api.macros.txt"
"${nbt_docker[@]}" "$nbt_compiler" "${nbt_flags[@]}" -S \
    -o /out/lookup_api.s /src/lookup_api.c

(cd "$nbt_out" && sha256sum -c SOURCE-SHA256SUMS &&
    sha256sum lookup_api.c capture_review.sh README.md DESIGN.md \
      SOURCE-SHA256SUMS compiler-version.txt lookup_api.i \
      lookup_api.macros.txt lookup_api.s > SHA256SUMS &&
    sha256sum -c SHA256SUMS)
tar -czf "$nbt_archive" -C "$(dirname -- "$nbt_out")" "$(basename -- "$nbt_out")"
sha256sum "$nbt_archive"
echo "SDK review archive ready: $nbt_archive"
echo 'Preprocessing/assembly only; no ELF, project edits, BMW connection or ARM execution.'
