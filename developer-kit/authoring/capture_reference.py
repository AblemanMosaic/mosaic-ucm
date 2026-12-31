"""Generate an R065 reference pair from a recorded R001 fixture operation."""

import argparse
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import struct
from zipfile import ZipFile


def main():
    options = argparse.ArgumentParser(description=__doc__)
    options.add_argument("fixture", type=Path)
    options.add_argument("library", type=Path)
    options.add_argument("operation", type=Path)
    options.add_argument("output", type=Path)
    args = options.parse_args()
    spec = importlib.util.spec_from_file_location("owner_fixture", args.fixture)
    api = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(api)
    with ZipFile(args.operation) as archive:
        contract = json.loads(archive.read("OPERATION-CONTRACT.json"))
        state = json.loads(archive.read("OPERATION-STATE.json"))
    workspace = sha256(b"mss developer kit r002 r065 comparison").digest()
    output = args.output.resolve()
    output.mkdir()
    journals = output / "owner"
    for role in ("coordinator", "custody"):
        (journals / role).mkdir(parents=True)
    library = args.library.resolve(strict=True)
    source = contract["request_root"]
    clock = {"source_seq": 1, "tick": 102, "source": source}
    claim = {**clock, "claim": contract["contract_root"], "permit": contract["permit"]["permit_root"],
             "scope": contract["idempotency_key"], "evidence": state["g1_root"]}
    intent = {**claim, "intent": state["dispatch_root"]}
    receipt = {**intent, "receipt": state["terminal_receipt_root"]}
    records = {}

    def invoke(verb, event=None):
        result = api.execute(library, journals, workspace.hex(), verb, event)
        if result["status"] != 0:
            raise ValueError(f"R065 reference refused {verb}: {result}")
        return result

    def capture(name):
        summary = invoke("inspect")["summary"]
        c = (journals / "coordinator/journal.bin").read_bytes()
        p = (journals / "custody/journal.bin").read_bytes()
        (output / (name + ".frame")).write_bytes(workspace + struct.pack("<Q", len(c)) + c + p)
        (output / (name + ".summary")).write_bytes(
            struct.pack("<8Q", *(summary[key] for key in ("coord_count", "custody_count",
                "claimed", "unknown", "refused", "terminal", "source_seq", "tick")))
            + b"".join(bytes.fromhex(summary[key]) for key in ("source", "coord_head", "custody_head")))
        records[name] = summary

    invoke("init")
    capture("genesis")
    invoke("append", {"kind": 1, **clock})
    capture("checkpoint")
    invoke("append", {"kind": 2, **claim})
    capture("claimed")
    invoke("append", {"kind": 3, **intent})
    capture("pending")
    invoke("append", {"kind": 5, **receipt})
    capture("witnessed")
    invoke("append", {"kind": 6, **receipt})
    capture("terminal")
    (output / "REFERENCE.json").write_text(json.dumps({
        "authority_effect": "NONE", "operation_archive_sha256": sha256(args.operation.read_bytes()).hexdigest(),
        "scope": "R085 fixture roots projected into R065 for a wire-format and reader comparison",
        "snapshots": records,
    }, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
