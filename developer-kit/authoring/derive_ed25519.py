"""Insert exact R060.4 curve constants and R060.2 SHA-512 constants into SH2."""

import argparse
from hashlib import sha256
from pathlib import Path
import re


HERE = Path(__file__).resolve().parent


def load(path, expected):
    data = path.read_bytes()
    if sha256(data).hexdigest() != expected:
        raise ValueError(f"Owner input differs: {path.name}")
    return data.decode("ascii")


def derive(curve, sha):
    entries = []

    def put(arena, start, numbers):
        entries.extend(f"   (put {arena} v (u64 {i}) (u64 {word}))"
                       for i, word in enumerate(numbers, start))

    for symbol, slot in (("prime", 0), ("d", 3), ("sqrtm1", 4)):
        values = re.search(r"\b" + symbol + r"=\{\{([^}]+)\}\}", curve).group(1)
        limbs = [int(value) for value in values.split(",")]
        if len(limbs) != 16:
            raise ValueError(f"Wrong curve extent: {symbol}")
        put("field", slot * 16, limbs)
    put("field", 16, [1])
    order = re.search(r"\bL\[32\]=\{([^}]+)\}", curve).group(1)
    put("order", 0, [int(value) for value in order.split(",")])
    for symbol, arena, count in (("iv512", "h", 8), ("k512", "k", 80)):
        raw = re.search(r"\b" + symbol + r"\[\d+\]=\{([^}]+)\}", sha).group(1)
        words = [int(value, 16) for value in re.findall(r"0x([a-f0-9]+)", raw)]
        if len(words) != count:
            raise ValueError(f"Wrong SHA extent: {symbol}")
        put(arena, 0, words)
    core = (HERE / "ed25519-core.hlir").read_text(encoding="ascii")
    start = core.index(" (fn pos ")
    initializer = (" (fn initialize (params) (locals) (returns u64)\n  (block\n"
                   + "\n".join(entries) + "\n   (return (u64 0))))\n")
    return ("(module mosaic_ed25519 (profile sh2) (entry main) (fuel 150000000) "
            "(effects bounded_stream) (input 4193) (output 1)\n"
            + core[:start] + initializer + core[start:] + ")\n").encode("ascii")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("curve", type=Path)
    parser.add_argument("sha_constants", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    curve = load(args.curve, "0aca8f727f7626894d802a2df4e59d7c510e4567c95271582a87e59fb5934f86")
    sha = load(args.sha_constants, "78e313c2868cf4e245a7c28c6afa209ba8c4f7327d03916534d8edcac1fd3a98")
    with args.output.open("xb") as output:
        output.write(derive(curve, sha))
