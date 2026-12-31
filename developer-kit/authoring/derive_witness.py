"""Reuse the R065 reader and the carried SHA-256 core for R072 custody proof."""

from pathlib import Path
import sys


def derive(reader, body):
    text = reader.decode("ascii")
    for old, new in (
        ("(module r065_reader ", "(module r072_witness "),
        ("(input 82088)", "(input 86184)"),
        ("(arena message 288 ", "(arena message 4096 "),
        ("(fn main (params) (locals (bytes u64) ", "(fn verify_pair (params (bytes u64)) (locals "),
        ("(block (assign bytes (len input))", "(block"),
        ("(require (or (eq size (u64 56)) (eq size (u64 288))) 29)",
         "(require (and (lt (u64 0) size) (lt size (u64 4097))) 29)"),
        ("(while 5 (lt off total)", "(while 65 (lt off total)"),
    ):
        if text.count(old) != 1:
            raise ValueError(f"R065 source splice changed at {old}")
        text = text.replace(old, new, 1)
    return (text.removesuffix(")\n") + body.decode("ascii") + ")\n").encode("ascii")


if __name__ == "__main__":
    reader = Path(sys.argv[1])
    with Path(sys.argv[2]).open("xb") as target:
        target.write(derive(reader.read_bytes(), Path(__file__).with_name("r072-witness-body.hlir").read_bytes()))
