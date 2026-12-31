#!/bin/sh
# Native computational stages; shell only frames opaque bytes. No Python or C.
# Caller owns exact seed and source custody. Only the declared source roster.
set -eu
set -f
LC_ALL=C; export LC_ALL
umask 077
[ "$#" -eq 6 ] && [ "$1" = '--authorize-fixture-execution' ] || {
    echo 'usage: hlir-portable-rebuild.sh --authorize-fixture-execution HOST TARGET RUNNER SEED_DIR NEW_OUT_DIR' >&2; exit 2; }
host=$2; target=$3; runner=$4
case "$target" in aarch64) magic=MCCTGEN1;; riscv64) magic=MCCTGEN2;; *) exit 2;; esac
case "$host" in x86_64) machine=62;; aarch64) machine=183;; riscv64) machine=243;; *) exit 2;; esac
[ "$(uname -s)" = Linux ] || { echo 'Linux required' >&2; exit 2; }
case "$runner" in
    native) actual=$(uname -m); [ "$actual" = "$host" ] || { echo 'native host mismatch' >&2; exit 2; };;
    qemu) [ "$host" != x86_64 ] || exit 2; qemu=$(command -v "qemu-$host") || { echo 'target emulator unavailable' >&2; exit 2; };;
    *) exit 2;;
esac
root=$(CDPATH='' cd -- "$(dirname -- "$0")/.." && pwd)
seed=$(CDPATH='' cd -- "$5" && pwd)
parent=$(CDPATH='' cd -- "$(dirname -- "$6")" && pwd)
out=$parent/$(basename -- "$6")
case "$(basename -- "$6")" in .|..) exit 2;; esac
case "$out" in "$root"|"$root"/*|"$seed"|"$seed"/*) echo 'output must be outside source and seed' >&2; exit 2;; esac
[ ! -e "$out" ] && [ ! -L "$out" ] || exit 2
# Basic target identity readback, not admission of the seed.
for stage in object link portable_lowerer encoder finalizer; do
    file=$seed/$stage.elf
    [ -f "$file" ] && [ -x "$file" ] && [ ! -L "$file" ] || exit 2
    set -- $(od -An -tu1 -j18 -N2 "$file")
    [ "$#" -eq 2 ] && [ "$1" = "$machine" ] && [ "$2" = 0 ] || { echo 'seed machine mismatch' >&2; exit 2; }
done
mkdir "$out"
run(){ if [ "$runner" = native ]; then "$1"; else "$qemu" "$1"; fi; }
word(){ v=$1; i=0; while [ "$i" -lt 8 ]; do printf '%b' "\\0$(printf '%03o' "$((v % 256))")"; v=$((v / 256)); i=$((i + 1)); done; }
name32(){ case "$1" in ''|[!a-z]*|*[!a-z0-9_]*) exit 2;; esac; [ "${#1}" -le 32 ] || exit 2; printf '%s' "$1"; i=${#1}; while [ "$i" -lt 32 ]; do printf '\000'; i=$((i+1)); done; }
compile(){ (
    stage=$1; module=$2; fuel=$3; heap=$4; alloc=$5; depth=$6; loops=$7; input=$8; shift 8
    work=$out/work-$stage; mkdir "$work"
    count=$#; j=0
    for s in "$@"; do j=$((j+1)); run "$seed/object.elf" < "$root/$s" > "$work/$j.obj"; done
    { printf 'MCCTREQ1'; name32 "$module"; name32 main; word "$count"; j=1
      while [ "$j" -le "$count" ]; do word "$(wc -c < "$work/$j.obj")"; cat "$work/$j.obj"; j=$((j+1)); done; } > "$work/link.req"
    run "$seed/link.elf" < "$work/link.req" > "$work/linked.bin"
    { printf '%s' "$magic"; word "$fuel"; word "$heap"; word "$alloc"; word "$depth"; word "$loops"; word "$input"; cat "$work/linked.bin"; } > "$work/lower.req"
    run "$seed/portable_lowerer.elf" < "$work/lower.req" > "$work/actions.bin"
    run "$seed/encoder.elf" < "$work/actions.bin" > "$work/plan.bin"
    run "$seed/finalizer.elf" < "$work/plan.bin" > "$out/$stage.elf"
    chmod 755 "$out/$stage.elf"
    printf '%s %s bytes\n' "$stage" "$(wc -c < "$out/$stage.elf")"
); }
while read -r stage module fuel heap alloc depth loops input files; do
    # Fixed, source-bound relative paths; spaces are only separators.
    compile "$stage" "$module" "$fuel" "$heap" "$alloc" "$depth" "$loops" "$input" $files
done < "$root/spec/maturity5r8-stages.tsv"
