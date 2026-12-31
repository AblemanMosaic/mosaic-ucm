#!/usr/bin/env python3
"""Build a self-contained exact-source r040 TSS review transport."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import zipfile

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "dist/UCM-r040-TSS-SELF-CONTAINED-REVIEW-TRANSPORT.zip"
FIXED = (1980, 1, 1, 0, 0, 0)
BOUNDARY = {"standing": "INFORMATION_ONLY", "authority_effect": "NONE",
            "real_a5": False, "g0": "CLOSED"}


def canonical(value: object) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False).encode("utf-8")


def sha(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def build(output: Path) -> dict:
    source = json.loads((ROOT / "release/SOURCE-MANIFEST.json").read_text(encoding="utf-8"))
    source_body = {key: value for key, value in source.items() if key != "root"}
    if source.get("root") != sha(canonical(source_body)):
        raise SystemExit("R040_REVIEW_SOURCE_MANIFEST_INVALID")
    rows: dict[str, bytes] = {}
    for member in source["members"]:
        relative = PurePosixPath(member["path"])
        if relative.is_absolute() or ".." in relative.parts:
            raise SystemExit("R040_REVIEW_SOURCE_PATH_REFUSED")
        raw = ROOT.joinpath(*relative.parts).read_bytes()
        if sha(raw) != member["sha256"] or len(raw) != member["bytes"]:
            raise SystemExit("R040_REVIEW_SOURCE_MEMBER_MISMATCH:" + member["path"])
        rows["subject/" + relative.as_posix()] = raw
    for name in ("SOURCE-MANIFEST.json", "RELEASE-IDENTITY.json",
                 "PREDECESSOR-r036-RELEASE-IDENTITY.json",
                 "PREDECESSOR-r036-QUALIFICATION.json"):
        rows["release/" + name] = (ROOT / "release" / name).read_bytes()
    rows["qualification/POSITIVE-QUALIFICATION.json"] = (
        ROOT / "evidence/tss-r040/POSITIVE-QUALIFICATION.json").read_bytes()
    operator = ROOT / "dist/UCM-r040-TSS-OPERATOR-REVIEW-READY"
    for path in sorted(operator.iterdir()):
        if path.is_file():
            rows["operator/" + path.name] = path.read_bytes()
    start = ("# UCM v0.1 r040 TSS self-contained review transport\n\n"
             "The exact public source appears under `subject/`; its externally supplied source manifest and release identity appear under `release/`. The focused positive qualification and unexecuted operator kit are carried separately. This transport grants no authority and does not represent an independent review.\n").encode("utf-8")
    rows["START-HERE.md"] = start
    members = [{"path": name, "bytes": len(raw), "sha256": sha(raw)}
               for name, raw in sorted(rows.items())]
    body = {"schema": "mosaic.ucm.tss-r040-self-contained-review-transport.v0.1",
            "version": "v0.1", "engineering_revision": "r040",
            "source_manifest_root": source["root"],
            "members": members, "member_count": len(members),
            "operator_tier1_executed": False, "independent_review_status": "NOT_PERFORMED",
            **BOUNDARY}
    manifest = {**body, "transport_root": sha(canonical(body))}
    rows["TRANSPORT-MANIFEST.json"] = canonical(manifest) + b"\n"
    output.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as package:
        for name, raw in sorted(rows.items()):
            info = zipfile.ZipInfo(name, FIXED); info.create_system = 3
            info.external_attr = 0o100644 << 16; info.compress_type = zipfile.ZIP_DEFLATED
            package.writestr(info, raw)
    return {"status": "PASS", "transport": str(output),
            "transport_sha256": sha(output.read_bytes()),
            "transport_root": manifest["transport_root"],
            "member_count": len(members), **BOUNDARY}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=OUT)
    args = parser.parse_args()
    print(json.dumps(build(args.output.resolve()), sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
