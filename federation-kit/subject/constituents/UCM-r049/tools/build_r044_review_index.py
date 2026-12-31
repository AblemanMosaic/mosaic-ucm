#!/usr/bin/env python3
"""Build the compact r044 review index over separately carried exact blobs."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
BOUNDARY = {"standing": "INFORMATION_ONLY", "authority_effect": "NONE",
            "real_a5": False, "g0": "CLOSED"}


def canonical(value: object) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False).encode("utf-8")


def sha(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def write(path: Path, value: object) -> None:
    path.write_bytes(canonical(value) + b"\n")


VERIFY = r'''#!/usr/bin/env python3
import argparse, hashlib, json
from pathlib import Path

def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False).encode("utf-8")
def sha(raw): return hashlib.sha256(raw).hexdigest()
def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--index-root", type=Path, default=Path(__file__).resolve().parent)
    parser.add_argument("--blob-root", type=Path)
    args = parser.parse_args()
    root = args.index_root.resolve(); blobs = (args.blob_root or root.parent).resolve()
    manifest = json.loads((root / "INDEX-MANIFEST.json").read_text(encoding="utf-8"))
    body = {key: value for key, value in manifest.items() if key != "manifest_root"}
    if manifest.get("manifest_root") != sha(canonical(body)): raise SystemExit("INDEX_MANIFEST_ROOT_INVALID")
    expected = {row["path"]: row for row in manifest["members"]}
    observed = {}
    for path in sorted(root.rglob("*")):
        if path.is_file() and path.name != "INDEX-MANIFEST.json":
            name = path.relative_to(root).as_posix(); raw = path.read_bytes()
            observed[name] = {"path": name, "sha256": sha(raw), "bytes": len(raw)}
    if observed != expected: raise SystemExit("INDEX_MEMBER_SET_OR_BYTES_MISMATCH")
    external = json.loads((root / "EXTERNAL-BLOBS.json").read_text(encoding="utf-8"))
    external_body = {key: value for key, value in external.items() if key != "root"}
    if external.get("root") != sha(canonical(external_body)): raise SystemExit("EXTERNAL_BLOB_RECORD_ROOT_INVALID")
    checked = 0; missing = []
    for row in external["blobs"]:
        path = blobs.joinpath(*Path(row["path"]).parts)
        if not path.is_file(): missing.append(row["path"]); continue
        raw = path.read_bytes()
        if sha(raw) != row["sha256"] or len(raw) != row["bytes"]:
            raise SystemExit("EXTERNAL_BLOB_MISMATCH:" + row["path"])
        checked += 1
    print(json.dumps({"status": "PASS" if not missing else "PASS_INDEX_ONLY",
        "index_root": manifest["manifest_root"], "external_checked": checked,
        "external_missing": missing, "standing": "INFORMATION_ONLY",
        "authority_effect": "NONE", "real_a5": False, "g0": "CLOSED"}, sort_keys=True))
    return 0
if __name__ == "__main__": raise SystemExit(main())
'''


def build(output: Path, release: Path, operator: Path,
          portability: Path) -> dict[str, object]:
    output = output.resolve(); release = release.resolve()
    operator = operator.resolve(); portability = portability.resolve()
    if output.exists() and any(output.iterdir()):
        raise SystemExit("R044_REVIEW_INDEX_OUTPUT_NOT_EMPTY")
    output.mkdir(parents=True, exist_ok=True)
    blob_paths = [
        *sorted(path for path in release.iterdir() if path.is_file()),
        operator / "UCM-r044-PRACTICE-CLOSURE-OPERATOR-KIT.zip",
        portability / "WINDOWS-NATIVE-WITNESS.json",
        portability / "WSL-NATIVE-WITNESS.json",
        portability / "PORTABILITY-GATE.json",
    ]
    if any(not path.is_file() for path in blob_paths):
        missing = [str(path) for path in blob_paths if not path.is_file()]
        raise SystemExit("R044_REVIEW_EXTERNAL_BLOB_MISSING:" + "|".join(missing))
    common = output.parent
    blobs = [{"path": path.relative_to(common).as_posix(),
              "sha256": sha(path.read_bytes()), "bytes": path.stat().st_size}
             for path in blob_paths]
    external_body = {
        "schema": "mosaic.ucm.r044-review-external-blobs.v0.1",
        "engineering_revision": "r044", "blobs": blobs,
        "blob_count": len(blobs), **BOUNDARY,
    }
    external = {**external_body, "root": sha(canonical(external_body))}
    write(output / "EXTERNAL-BLOBS.json", external)
    (output / "VERIFY.py").write_text(VERIFY, encoding="utf-8", newline="\n")
    identity = json.loads((release / "UCM-v0.1-release.json").read_text(encoding="utf-8"))
    qualification = json.loads((release / "UCM-v0.1-QUALIFICATION.json").read_text(encoding="utf-8"))
    start = {
        "schema": "mosaic.ucm.r044-review-index-start.v0.1",
        "engineering_revision": "r044", "release_root": identity["root"],
        "qualification_root": qualification["root"],
        "source_manifest_root": qualification["source_manifest_root"],
        "external_blob_record_root": external["root"],
        "instructions": [
            "Run: python VERIFY.py --index-root . --blob-root ..",
            "PASS_INDEX_ONLY means the compact index is sound but one or more separately carried blobs were not supplied.",
            "No result grants publication, deployment, admission, or effect authority.",
        ], **BOUNDARY,
    }
    write(output / "START-HERE.json", start)
    members = []
    for path in sorted(output.iterdir(), key=lambda item: item.name):
        if path.is_file():
            raw = path.read_bytes()
            members.append({"path": path.name, "sha256": sha(raw), "bytes": len(raw)})
    manifest_body = {
        "schema": "mosaic.ucm.r044-review-index-manifest.v0.1",
        "engineering_revision": "r044", "members": members,
        "member_count": len(members), "external_blob_record_root": external["root"],
        **BOUNDARY,
    }
    manifest = {**manifest_body, "manifest_root": sha(canonical(manifest_body))}
    write(output / "INDEX-MANIFEST.json", manifest)
    return {"status": "PASS", "directory": str(output),
            "index_root": manifest["manifest_root"],
            "external_blob_record_root": external["root"],
            "external_blob_count": len(blobs), **BOUNDARY}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--release", type=Path, required=True)
    parser.add_argument("--operator", type=Path, required=True)
    parser.add_argument("--portability", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(build(args.output, args.release, args.operator,
                           args.portability), sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
