"""One-time assembly of the R065 reader with the retained Mosaic SHA-256 core."""

from hashlib import sha256
from pathlib import Path
import sys


HERE = Path(__file__).resolve().parent
SHA_SOURCE = "28ac12929bb42e34d927d720f8a0d5915c3e20b9362a03025070d13d13d6b4c7"


def derive(source):
    if sha256(source).hexdigest() != SHA_SOURCE:
        raise ValueError("SHA-256 implementation differs from the R003 compiler stage")
    text = source.decode("ascii")
    implementation = text[text.index(" (arena k "):text.index(" (fn input_u64 ")]
    constants = text[text.index("   (put k v "):text.index("   (assign raw ")]
    initial = text[text.index("   (put h v "):text.index("   (if (not initial)")]
    compression = text[text.index("   (assign off (u64 0))"):text.index("   (return (u64 32))))")]
    compression = compression.replace("size total before final", "size total")
    compression = compression.replace("(while 1026", "(while 5").replace("(put output byte", "(put digest byte")
    reader = (HERE / "r065-reader-body.hlir").read_text(encoding="ascii")
    first_function = reader.index(" (fn le ")
    return (
        "(module r065_reader (profile sh2) (entry main) (fuel 150000000) "
        "(effects bounded_stream) (input 82088) (output 160)\n"
        + reader[:first_function]
        + implementation
        + """
 (fn pb (params (i u64) (size u64) (total u64)) (locals) (returns u8)
  (block (if (lt i size) (block (return (get message byte i))) (block))
   (if (eq i size) (block (return (u8 128))) (block))
   (if (not (lt i (sub total (u64 8)))) (block
    (return (cast u8 (lshr (mul size (u64 8)) (mul (sub (sub total (u64 1)) i) (u64 8)))))) (block))
   (return (u8 0))))
 (fn hash (params (size u64)) (locals (total u64) (off u64) (i u64) (j u64) (p u64)
   (a u32) (b u32) (c u32) (d u32) (e u32) (f u32) (g u32) (z u32)
   (x u32) (y u32) (s0 u32) (s1 u32) (t1 u32) (t2 u32)) (returns u64)
  (block (require (or (eq size (u64 56)) (eq size (u64 288))) 29)
"""
        + constants
        + initial
        + "   (assign total (mul (udiv (add size (u64 72)) (u64 64)) (u64 64)))\n"
        + compression
        + "   (return (u64 32))))\n"
        + reader[first_function:]
        + ")\n"
    ).encode("ascii")


def derive_append(reader):
    text = reader.decode("ascii")
    text = text.replace("(module r065_reader ", "(module r065_append ", 1)
    text = text.replace("(input 82088) (output 160)", "(input 82344) (output 82088)", 1)
    text = text.replace("(fn main (params) (locals (bytes u64) ", "(fn verify_pair (params (bytes u64)) (locals ", 1)
    text = text.replace("(block (assign bytes (len input))", "(block", 1)
    return (text.removesuffix(")\n") + (HERE / "r065-append-body.hlir").read_text(encoding="ascii") + ")\n").encode("ascii")


if __name__ == "__main__":
    with Path(sys.argv[2]).open("xb") as output:
        reader = derive(Path(sys.argv[1]).read_bytes())
        output.write(derive_append(reader) if sys.argv[3:] == ["--append"] else reader)
