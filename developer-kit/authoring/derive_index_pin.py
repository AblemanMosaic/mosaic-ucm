"""Project the carried Mosaic SHA-256 stage onto the CRYSAD01 index window."""

from pathlib import Path
import sys
from hashlib import sha256

from derive_reader import SHA_SOURCE


def derive(source):
    if sha256(source).hexdigest() != SHA_SOURCE:
        raise ValueError("Mosaic SHA-256 source identity differs")
    text = source.decode("ascii")
    text = text.replace("(module sha256 ", "(module crys_index_pin ", 1)
    text = text.replace("(input 65577)", "(input 131073)", 1)
    text = text.replace("(get input byte (add (u64 41) i))", "(get input byte (add (u64 16) i))", 1)
    start = text.index("   (assign raw (len input))")
    end = text.index("   (put h v (u64 0)", start)
    return (text[:start] + """   (assign raw (len input))
   (require (and (not (lt raw (u64 17))) (lt raw (u64 131073))) 29)
   (require (and (and (eq (get input byte (u64 0)) (u8 67)) (eq (get input byte (u64 1)) (u8 82)))
    (and (and (eq (get input byte (u64 2)) (u8 89)) (eq (get input byte (u64 3)) (u8 83)))
     (and (and (eq (get input byte (u64 4)) (u8 65)) (eq (get input byte (u64 5)) (u8 68)))
          (and (eq (get input byte (u64 6)) (u8 48)) (eq (get input byte (u64 7)) (u8 49)))))) 29)
   (while 8 (lt i (u64 8)) (block
    (assign size (bor (shl size (u64 8)) (cast u64 (get input byte (add (u64 8) i)))))
    (assign i (add i (u64 1)))))
   (require (and (lt (u64 0) size) (not (lt (u64 65536) size))) 29)
   (require (not (lt (sub raw (u64 16)) size)) 29)
   (assign initial (eq (u64 1) (u64 1))) (assign final initial)
""" + text[end:]).encode("ascii")


if __name__ == "__main__":
    with Path(sys.argv[2]).open("xb") as target:
        target.write(derive(Path(sys.argv[1]).read_bytes()))
