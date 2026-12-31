#!/usr/bin/env python3
"""Build the exact r041 Program Graph and Typed Review double-click operator kit."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "dist" / "UCM-r041-PROGRAM-REVIEW-OPERATOR-REVIEW-READY-REPAIRED-r005"
FIXED = (1980, 1, 1, 0, 0, 0)
BOUNDARY = {"standing": "INFORMATION_ONLY", "authority_effect": "NONE",
            "real_a5": False, "g0": "CLOSED"}


def canonical(value: object) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False).encode("utf-8")


def sha(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def package_rows() -> tuple[dict[str, bytes], dict, dict]:
    denominator = json.loads((ROOT / "program/program-review-r041/SOURCE-DENOMINATOR.json").read_text(encoding="utf-8"))
    rows = {"RUN-TIER1.py": (ROOT / "tools/run_program_review_r041_tier1.py").read_bytes()}
    for row in denominator["members"]:
        rows[row["path"]] = (ROOT / row["path"]).read_bytes()
    for path in sorted((ROOT / "program/program-review-r041").glob("*.json")):
        rows[path.relative_to(ROOT).as_posix()] = path.read_bytes()
    qualification = json.loads((ROOT / "evidence/program-review-r041/POSITIVE-QUALIFICATION.json").read_text(encoding="utf-8"))
    rows["qualification/POSITIVE-QUALIFICATION.json"] = canonical(qualification) + b"\n"
    return rows, denominator, qualification


def build() -> dict:
    rows, denominator, qualification = package_rows()
    members = [{"path": name, "bytes": len(raw), "sha256": sha(raw)} for name, raw in sorted(rows.items())]
    carried_paths = [
        "review/r039-r040-typed-demo/R039-FINDINGS.json",
        "review/r039-r040-typed-demo/R039-REPORT.md",
        "review/r039-r040-typed-demo/R040-FINDINGS.json",
        "review/r039-r040-typed-demo/R040-REPORT.md",
    ]
    body = {"schema": "mosaic.ucm.program-review-r041-operator-kit-manifest.v0.1",
            "version": "v0.1", "engineering_revision": "r041",
            "builder_authored": True, "operator_executed": False,
            "tier1_executed": False, "adversarial_cases_executed": 0,
            "source_denominator_root": denominator["source_denominator_root"],
            "qualification_root": qualification["qualification_root"],
            "carried_review_paths": carried_paths,
            "carried_review_root": sha(b"".join(rows[path] for path in carried_paths)),
            "members": members, "member_count": len(members), **BOUNDARY}
    manifest = {**body, "operator_kit_root": sha(canonical(body))}
    rows["KIT-MANIFEST.json"] = canonical(manifest) + b"\n"
    OUT.mkdir(parents=True, exist_ok=True)
    archive = OUT / "UCM-r041-PROGRAM-REVIEW-OPERATOR-KIT.zip"
    with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_STORED) as package:
        for name, raw in sorted(rows.items()):
            relative = PurePosixPath(name)
            if relative.is_absolute() or ".." in relative.parts:
                raise SystemExit("R041_KIT_PATH_REFUSED:" + name)
            info = zipfile.ZipInfo(name, FIXED); info.create_system = 3
            info.external_attr = 0o100644 << 16; info.compress_type = zipfile.ZIP_STORED
            package.writestr(info, raw)

    sys.path.insert(0, str(ROOT / "tools"))
    from build_common_turn_r035_operator_kit import POWERSHELL
    ps = (POWERSHELL.replace("r035-COMMON-TURN", "r041-PROGRAM-REVIEW")
          .replace("r035 common-turn closure", "r041 Program Graph and Typed Review closure")
          .replace("r035-operator-launcher", "r041-program-review-operator-launcher")
          .replace("__KIT_NAME__", archive.name)
          .replace("__KIT_SHA256__", sha(archive.read_bytes())))
    (OUT / "RUN.ps1").write_text(ps, encoding="utf-8", newline="\n")
    cmd = "@echo off\r\npowershell.exe -NoProfile -ExecutionPolicy Bypass -File \"%~dp0RUN.ps1\"\r\nset code=%ERRORLEVEL%\r\necho.\r\npause\r\nexit /b %code%\r\n"
    (OUT / "RUN.cmd").write_bytes(cmd.encode("ascii"))
    (OUT / "START-HERE.md").write_text(
        "# UCM v0.1 r041 Program Graph and Typed Review operator court\n\n"
        "Double-click `RUN.cmd`. The launcher verifies and extracts the exact sealed kit, runs a zero-attack custody preflight, then runs the builder-authored operator court with live progress. Evidence is copied beside the command and hash-verified before cleanup. PASS is printed only after cleanup succeeds and a sealed terminal receipt is written. The builder did not execute adversarial cases.\n",
        encoding="utf-8", newline="\n")
    return {"status": "PASS", "operator_kit_root": manifest["operator_kit_root"],
            "operator_kit_sha256": sha(archive.read_bytes()), "member_count": len(members),
            "output": str(OUT), "tier1_executed": False,
            "adversarial_cases_executed": 0, **BOUNDARY}


def main() -> int:
    argparse.ArgumentParser(description=__doc__).parse_args()
    print(json.dumps(build(), sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
