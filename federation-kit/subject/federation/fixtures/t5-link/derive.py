"""Recreate the qty.word input and reference result using a clean T4 checkout.

python -B derive.py /path/to/compiler-t4-r003
"""
import hashlib
import json
from pathlib import Path
import subprocess
import sys


EXPECTED_COMMIT = "a024f14fc08f195d978d163ae5e06cbdb8d9b957"


def derive(checkout):
    checkout = checkout.resolve(strict=True)
    commit = subprocess.check_output(["git", "-C", checkout, "rev-parse", "HEAD"]).decode().strip()
    clean = subprocess.check_output(["git", "-C", checkout, "status", "--porcelain"])
    if commit != EXPECTED_COMMIT or clean:
        raise ValueError("Expected a clean, exact T4 R003 checkout")
    sys.path.insert(0, str(checkout))
    sys.dont_write_bytecode = True
    from mcct_boot4r3 import model

    location = Path(__file__).resolve().parent
    source = (location / "qty.hlir").read_bytes()
    obj = model.raw(model.object_reference(source))
    request = model.frame([obj], ("qty", "word"))
    linked = model.raw(model.link_reference(request))
    if request != (location / "qty-word.bin").read_bytes():
        raise ValueError("Regenerated request differs from the frozen subject")

    def ref(raw):
        return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}

    return {"compiler_commit": commit, "source": ref(source), "object": ref(obj),
            "request": ref(request), "hosted_reference": ref(linked)}


if __name__ == "__main__":
    print(json.dumps(derive(Path(sys.argv[1])), sort_keys=True))
