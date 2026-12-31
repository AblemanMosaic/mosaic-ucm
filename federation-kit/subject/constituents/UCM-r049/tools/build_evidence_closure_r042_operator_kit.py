#!/usr/bin/env python3
"""Build, but never execute, the exact r042 double-click operator kit."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import sys
import zipfile


ROOT = Path(__file__).resolve().parents[1]
FIXED = (1980, 1, 1, 0, 0, 0)
BOUNDARY = {"standing": "INFORMATION_ONLY", "authority_effect": "NONE",
            "real_a5": False, "g0": "CLOSED"}


def canonical(value: object) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False).encode("utf-8")


def sha(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def build(release_dir: Path, campaign_dir: Path, output: Path) -> dict:
    source = json.loads((ROOT / "release/SOURCE-MANIFEST.json").read_text(encoding="utf-8"))
    qualification_path = release_dir / "UCM-v0.1-QUALIFICATION.json"
    qualification = json.loads(qualification_path.read_text(encoding="utf-8"))
    program = json.loads((ROOT / "program/evidence-closure-r042/PROGRAM.json").read_text(encoding="utf-8"))
    if qualification.get("status") != "PASS" or qualification.get("source_manifest_root") != source["root"]:
        raise SystemExit("R042_OPERATOR_QUALIFICATION_SUBJECT_MISMATCH")
    if any(check not in qualification.get("test_ids", []) for check in program["direct_closure_check_ids"]):
        raise SystemExit("R042_OPERATOR_ACCEPTANCE_CHECK_MISSING")
    rows = {"RUN-TIER1.py": (ROOT / "tools/run_evidence_closure_r042_tier1.py").read_bytes()}
    for row in source["members"]:
        rows[row["path"]] = (ROOT / PurePosixPath(row["path"])).read_bytes()
    rows["release/SOURCE-MANIFEST.json"] = (ROOT / "release/SOURCE-MANIFEST.json").read_bytes()
    rows["release/RELEASE-IDENTITY.json"] = (ROOT / "release/RELEASE-IDENTITY.json").read_bytes()
    rows["release/UCM-v0.1-QUALIFICATION.json"] = qualification_path.read_bytes()
    for path in sorted(campaign_dir.glob("*.json"), key=lambda item: item.name):
        rows[f"campaign/{path.name}"] = path.read_bytes()
    members = [{"path": name, "bytes": len(raw), "sha256": sha(raw)}
               for name, raw in sorted(rows.items())]
    body = {"schema": "mosaic.ucm.evidence-closure-r042-operator-kit-manifest.v0.1",
        "version": "v0.1", "engineering_revision": "r042",
        "builder_authored": True, "operator_executed": False, "tier1_executed": False,
        "adversarial_cases_executed": 0, "subject_root": source["root"],
        "qualification_root": qualification["root"], "program_root": program["program_root"],
        "acceptance_case_count": program["case_count"],
        "direct_closure_check_ids": program["direct_closure_check_ids"],
        "members": members, "member_count": len(members), **BOUNDARY}
    manifest = {**body, "operator_kit_root": sha(canonical(body))}
    rows["KIT-MANIFEST.json"] = canonical(manifest) + b"\n"
    output.mkdir(parents=True, exist_ok=True)
    archive = output / "UCM-r042-EVIDENCE-CLOSURE-OPERATOR-KIT.zip"
    with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_STORED) as package:
        for name, raw in sorted(rows.items()):
            relative = PurePosixPath(name)
            if relative.is_absolute() or ".." in relative.parts:
                raise SystemExit("R042_OPERATOR_KIT_PATH_REFUSED:" + name)
            info = zipfile.ZipInfo(name, FIXED); info.create_system = 3
            info.external_attr = 0o100644 << 16; info.compress_type = zipfile.ZIP_STORED
            package.writestr(info, raw)
    sys.path.insert(0, str(ROOT / "tools"))
    from build_common_turn_r035_operator_kit import POWERSHELL
    ps = (POWERSHELL.replace("r035-COMMON-TURN", "r042-EVIDENCE-CLOSURE")
          .replace("r035 common-turn closure", "r042 evidence-closure")
          .replace("r035-operator-launcher", "r042-evidence-closure-operator-launcher")
          .replace("__KIT_NAME__", archive.name)
          .replace("__KIT_SHA256__", sha(archive.read_bytes())))
    (output / "RUN.ps1").write_text(ps, encoding="utf-8", newline="\n")
    cmd = ("@echo off\r\npowershell.exe -NoProfile -ExecutionPolicy Bypass -File \"%~dp0RUN.ps1\"\r\n"
           "set code=%ERRORLEVEL%\r\necho.\r\npause\r\nexit /b %code%\r\n")
    (output / "RUN.cmd").write_bytes(cmd.encode("ascii"))
    (output / "START-HERE.md").write_text(
        "# UCM v0.1 r042 evidence-closure operator court\n\n"
        "Double-click `RUN.cmd`. The launcher verifies the exact sealed kit, extracts it into a disposable workspace, runs a zero-attack custody preflight, then runs the builder-authored operator court with live progress. The court binds the final source manifest, public qualification receipt, ten acceptance checks, P/PPI review catalog, Program Graph, Typed Review evaluation, and frozen r041 review return. Evidence is preserved and hash-verified before cleanup; PASS is emitted only after cleanup and a sealed terminal receipt. The builder did not execute the adversarial court cases.\n",
        encoding="utf-8", newline="\n")
    return {"status": "PASS", "operator_kit_root": manifest["operator_kit_root"],
        "operator_kit_sha256": sha(archive.read_bytes()), "subject_root": source["root"],
        "qualification_root": qualification["root"], "member_count": len(members),
        "output": str(output), "tier1_executed": False, "adversarial_cases_executed": 0,
        **BOUNDARY}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--release-dir", type=Path, required=True)
    parser.add_argument("--campaign-dir", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(build(args.release_dir.resolve(), args.campaign_dir.resolve(),
                           args.output.resolve()), sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
