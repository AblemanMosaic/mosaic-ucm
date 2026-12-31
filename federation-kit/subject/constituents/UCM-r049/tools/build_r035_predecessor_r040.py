#!/usr/bin/env python3
"""Build or verify a successor-safe exact r035 reconstruction envelope.

The earlier r036 delta reused unchanged successor files.  That was sufficient
for r036, but it was not stable once later successors changed those same
paths.  This envelope stores an exact preimage for every r035 member whose
current r040 bytes differ, so reconstruction never depends on an intermediate
successor remaining unchanged.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import shutil


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "review" / "r035-predecessor-r040"
EXPECTED_SOURCE_ROOT = "b91652b352cbf12b9a0e4083121439f19ae96ca6224caadab874f8f30c5d29aa"
BOUNDARY = {"standing": "INFORMATION_ONLY", "authority_effect": "NONE",
            "real_a5": False, "g0": "CLOSED"}


def canonical(value: object) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False).encode("utf-8")


def sha(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def _manifest(path: Path) -> dict:
    value = json.loads(path.read_bytes())
    body = {key: item for key, item in value.items() if key != "root"}
    if value.get("root") != EXPECTED_SOURCE_ROOT or sha(canonical(body)) != value.get("root"):
        raise SystemExit("R035_SOURCE_MANIFEST_INVALID")
    return value


def write(predecessor: Path, *, refresh: bool = False) -> dict:
    if OUT.exists() and any(OUT.iterdir()) and not refresh:
        raise SystemExit("R035_R040_ENVELOPE_OUTPUT_NOT_EMPTY")
    manifest_path = predecessor / "release" / "SOURCE-MANIFEST.json"
    manifest = _manifest(manifest_path)
    existing = {}
    if refresh and (OUT / "RECONSTRUCTION.json").is_file():
        prior = json.loads((OUT / "RECONSTRUCTION.json").read_bytes())
        existing = {row["path"]: row for row in prior.get("changed_members", [])}
    changed = []
    for row in manifest["members"]:
        source = predecessor / row["path"]
        raw = source.read_bytes()
        if len(raw) != row["bytes"] or sha(raw) != row["sha256"]:
            raise SystemExit("R035_PREDECESSOR_MEMBER_DRIFT:" + row["path"])
        current = ROOT / row["path"]
        if current.is_file() and current.read_bytes() == raw and row["path"] not in existing:
            continue
        target = OUT / "preimages" / row["path"]
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(raw)
        changed.append({"path": row["path"],
                        "preimage_path": target.relative_to(ROOT).as_posix(),
                        "bytes": row["bytes"], "sha256": row["sha256"]})
    OUT.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(manifest_path, OUT / "SOURCE-MANIFEST.json")
    body = {"schema": "mosaic.ucm.r035-successor-safe-reconstruction.v0.1",
            "predecessor_revision": "r035",
            "successor_revision": "r042",
            "predecessor_source_root": EXPECTED_SOURCE_ROOT,
            "predecessor_member_count": len(manifest["members"]),
            "changed_members": changed,
            "changed_member_count": len(changed),
            "reconstruction": "CURRENT_EQUAL_BYTES_OR_EXACT_R035_PREIMAGE",
            **BOUNDARY}
    record = {**body, "reconstruction_root": sha(canonical(body))}
    (OUT / "RECONSTRUCTION.json").write_bytes(canonical(record) + b"\n")
    return check()


def refresh_from_successor_baseline(baseline: Path) -> dict:
    """Add exact r035 preimages for paths first changed after r040.

    The baseline is accepted only member-by-member: its bytes must equal the
    frozen r035 manifest.  Existing preimages remain untouched.  This lets a
    later successor update a formerly unchanged live path without depending
    on a complete historical checkout.
    """
    manifest = _manifest(OUT / "SOURCE-MANIFEST.json")
    record = json.loads((OUT / "RECONSTRUCTION.json").read_bytes())
    existing = {row["path"]: row for row in record.get("changed_members", [])}
    added = []
    for expected in manifest["members"]:
        if expected["path"] in existing:
            continue
        current = ROOT / expected["path"]
        if (current.is_file() and len(current.read_bytes()) == expected["bytes"]
                and sha(current.read_bytes()) == expected["sha256"]):
            continue
        source = baseline / expected["path"]
        if not source.is_file():
            raise SystemExit("R035_SUCCESSOR_BASELINE_MEMBER_MISSING:" + expected["path"])
        raw = source.read_bytes()
        if len(raw) != expected["bytes"] or sha(raw) != expected["sha256"]:
            raise SystemExit("R035_SUCCESSOR_BASELINE_MEMBER_MISMATCH:" + expected["path"])
        target = OUT / "preimages" / expected["path"]
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(raw)
        row = {"path": expected["path"],
               "preimage_path": target.relative_to(ROOT).as_posix(),
               "bytes": expected["bytes"], "sha256": expected["sha256"]}
        existing[expected["path"]] = row
        added.append(expected["path"])
    body = {key: value for key, value in record.items()
            if key not in {"reconstruction_root", "changed_members",
                           "changed_member_count", "successor_revision"}}
    rows = [existing[path] for path in sorted(existing)]
    body.update({"successor_revision": "r045", "changed_members": rows,
                 "changed_member_count": len(rows)})
    updated = {**body, "reconstruction_root": sha(canonical(body))}
    (OUT / "RECONSTRUCTION.json").write_bytes(canonical(updated) + b"\n")
    result = check()
    return {**result, "new_preimage_paths": sorted(added)}


def check() -> dict:
    manifest = _manifest(OUT / "SOURCE-MANIFEST.json")
    record = json.loads((OUT / "RECONSTRUCTION.json").read_bytes())
    body = {key: item for key, item in record.items() if key != "reconstruction_root"}
    if record.get("reconstruction_root") != sha(canonical(body)):
        raise SystemExit("R035_R040_RECONSTRUCTION_ROOT_INVALID")
    rows = record.get("changed_members")
    if not isinstance(rows, list) or record.get("changed_member_count") != len(rows):
        raise SystemExit("R035_R040_RECONSTRUCTION_DENOMINATOR_INVALID")
    mapping = {row["path"]: row for row in rows}
    if len(mapping) != len(rows):
        raise SystemExit("R035_R040_RECONSTRUCTION_DUPLICATE_PATH")
    used = set()
    for expected in manifest["members"]:
        row = mapping.get(expected["path"])
        path = ROOT / row["preimage_path"] if row else ROOT / expected["path"]
        raw = path.read_bytes()
        if len(raw) != expected["bytes"] or sha(raw) != expected["sha256"]:
            raise SystemExit("R035_R040_RECONSTRUCTION_MEMBER_MISMATCH:" + expected["path"])
        if row:
            if row["bytes"] != expected["bytes"] or row["sha256"] != expected["sha256"]:
                raise SystemExit("R035_R040_RECONSTRUCTION_ROW_MISMATCH:" + expected["path"])
            used.add(expected["path"])
    if used != set(mapping):
        raise SystemExit("R035_R040_RECONSTRUCTION_UNUSED_PREIMAGE")
    actual_preimages = {path.relative_to(ROOT).as_posix()
                        for path in (OUT / "preimages").rglob("*") if path.is_file()}
    if actual_preimages != {row["preimage_path"] for row in rows}:
        raise SystemExit("R035_R040_RECONSTRUCTION_PREIMAGE_SET_MISMATCH")
    return {"status": "PASS", "predecessor_source_root": EXPECTED_SOURCE_ROOT,
            "predecessor_member_count": len(manifest["members"]),
            "changed_member_count": len(rows),
            "reconstruction_root": record["reconstruction_root"], **BOUNDARY}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--refresh", action="store_true")
    mode.add_argument("--refresh-successor-baseline", action="store_true")
    mode.add_argument("--check", action="store_true")
    parser.add_argument("--predecessor", type=Path)
    parser.add_argument("--baseline", type=Path)
    args = parser.parse_args()
    if args.refresh_successor_baseline:
        if args.baseline is None:
            raise SystemExit("R035_SUCCESSOR_BASELINE_PATH_REQUIRED")
        result = refresh_from_successor_baseline(args.baseline.resolve())
    elif args.write or args.refresh:
        if args.predecessor is None:
            raise SystemExit("R035_PREDECESSOR_PATH_REQUIRED")
        result = write(args.predecessor.resolve(), refresh=args.refresh)
    else:
        result = check()
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
