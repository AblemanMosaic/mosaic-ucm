#!/bin/sh
# Opaque transport only. Fresh fixture compilation with caller-controlled seed.
# No Python, C compiler, assembler, external linker or hosted semantic projection.
# This does not admit the seed or authorize execution of arbitrary source/objects.
set -eu
LC_ALL=C; export LC_ALL
[ "$#" -eq 3 ] && [ "$1" = '--authorize-fixture-execution' ] || { echo 'usage: hlir-native-rebuild.sh --authorize-fixture-execution SEED_DIR NEW_OUT_DIR' >&2; exit 2; }
root=$(CDPATH='' cd -- "$(dirname -- "$0")/.." && pwd)
seed=$(CDPATH='' cd -- "$2" && pwd)
out_parent=$(CDPATH='' cd -- "$(dirname -- "$3")" && pwd)
out=$out_parent/$(basename -- "$3")
case "$(basename -- "$3")" in .|..) exit 2;; esac
case "$out" in "$root"|"$root"/*) echo 'output must be outside source' >&2; exit 2;; esac
[ ! -e "$out" ] || exit 2
mkdir -p "$out"
# All fields are bounded below signed shell arithmetic limits. POSIX printf %b
# octal escapes produce bytes, including zero; no command substitution of binary data.
word() {
    v=$1; i=0
    while [ "$i" -lt 8 ]; do
        printf '%b' "\\0$(printf '%03o' "$((v % 256))")"
        v=$((v / 256)); i=$((i + 1))
    done
}
name32() {
    case "$1" in ''|[!a-z]*|*[!a-z0-9_]*) exit 2;; esac
    [ "${#1}" -le 32 ] || exit 2
    printf '%s' "$1"; i=${#1}
    while [ "$i" -lt 32 ]; do printf '\000'; i=$((i + 1)); done
}
compile() (
    stage=$1; module=$2; fuel=$3; heap=$4; alloc=$5; depth=$6; loops=$7; input=$8; shift 8
    work=$out/work-$stage; mkdir "$work"
    count=$#; j=0
    for s in "$@"; do
        j=$((j+1)); "$seed/object.elf" < "$s" > "$work/$j.obj"
    done
    {
        printf 'MCCTREQ1'; name32 "$module"; name32 main; word "$count"; j=1
        while [ "$j" -le "$count" ]; do
            z=$(wc -c < "$work/$j.obj"); word "$z"; cat "$work/$j.obj"; j=$((j+1))
        done
    } > "$work/link.req"
    "$seed/link.elf" < "$work/link.req" > "$work/linked.bin"
    { printf 'MCCTGEN1'; word "$fuel"; word "$heap"; word "$alloc"; word "$depth"; word "$loops"; word "$input"; cat "$work/linked.bin"; } > "$work/backend.req"
    "$seed/backend.elf" < "$work/backend.req" > "$out/$stage.elf"
    chmod 755 "$out/$stage.elf"
    printf '%s %s bytes\n' "$stage" "$(wc -c < "$out/$stage.elf")"
)
compile object obj 1000000000 3000000 64 128 524288 65536 \
    "$root/fixtures/maturity4r1/scan.hlir" "$root/fixtures/maturity4r1/decl.hlir" \
    "$root/fixtures/maturity4r2/sem.hlir" "$root/fixtures/maturity4r3/obj.hlir"
compile link linker 1000000000 1000000 8192 128 524288 524288 \
    "$root/fixtures/maturity4r3/linker.hlir"
compile backend compiler 1000000000 4000000 64 128 524288 524288 \
    "$root/fixtures/maturity4r4/compiler.hlir" "$root/fixtures/maturity4r4/emit.hlir" \
    "$root/fixtures/maturity4r4/lower.hlir" "$root/fixtures/maturity4r4/rtlib.hlir" "$root/fixtures/maturity4r4/wire.hlir"
