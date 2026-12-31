#!/usr/bin/env python3
"""Build the exact r040 TSS double-click operator Tier 1 kit."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "dist" / "UCM-r040-TSS-OPERATOR-REVIEW-READY"
FIXED = (1980, 1, 1, 0, 0, 0)
BOUNDARY = {"standing": "INFORMATION_ONLY", "authority_effect": "NONE",
            "real_a5": False, "g0": "CLOSED"}


def canonical(value: object) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False).encode("utf-8")


def sha(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def package_rows() -> dict[str, bytes]:
    denominator = json.loads((ROOT / "program/tss-r040/SOURCE-DENOMINATOR.json")
                             .read_text(encoding="utf-8"))
    rows = {"RUN-TIER1.py": (ROOT / "tools/run_tss_r040_tier1.py").read_bytes()}
    for row in denominator["members"]:
        rows[row["path"]] = (ROOT / row["path"]).read_bytes()
    for path in sorted((ROOT / "program/tss-r040").glob("*.json")):
        rows[path.relative_to(ROOT).as_posix()] = path.read_bytes()
    qualification = ROOT / "evidence/tss-r040/POSITIVE-QUALIFICATION.json"
    rows["qualification/POSITIVE-QUALIFICATION.json"] = qualification.read_bytes()
    return rows


def build() -> dict:
    rows = package_rows()
    members = [{"path": name, "bytes": len(raw), "sha256": sha(raw)}
               for name, raw in sorted(rows.items())]
    body = {"schema": "mosaic.ucm.tss-r040-operator-kit-manifest.v0.1",
            "version": "v0.1", "engineering_revision": "r040",
            "builder_authored": True, "operator_executed": False,
            "tier1_executed": False, "adversarial_cases_executed": 0,
            "source_denominator_root": json.loads((ROOT / "program/tss-r040/SOURCE-DENOMINATOR.json").read_text(encoding="utf-8"))["source_denominator_root"],
            "qualification_root": json.loads((ROOT / "evidence/tss-r040/POSITIVE-QUALIFICATION.json").read_text(encoding="utf-8"))["qualification_root"],
            "members": members, "member_count": len(members), **BOUNDARY}
    manifest = {**body, "operator_kit_root": sha(canonical(body))}
    rows["KIT-MANIFEST.json"] = canonical(manifest) + b"\n"
    OUT.mkdir(parents=True, exist_ok=True)
    archive = OUT / "UCM-r040-TSS-OPERATOR-KIT.zip"
    with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as package:
        for name, raw in sorted(rows.items()):
            relative = PurePosixPath(name)
            if relative.is_absolute() or ".." in relative.parts:
                raise SystemExit("R040_KIT_PATH_REFUSED:" + name)
            info = zipfile.ZipInfo(name, FIXED); info.create_system = 3
            info.external_attr = 0o100644 << 16; info.compress_type = zipfile.ZIP_DEFLATED
            package.writestr(info, raw)

    sys.path.insert(0, str(ROOT / "tools"))
    from build_common_turn_r035_operator_kit import POWERSHELL
    ps = (POWERSHELL.replace("r035-COMMON-TURN", "r040-TSS")
          .replace("r035 common-turn closure", "r040 Temporal State Systems closure")
          .replace("r035-operator-launcher", "r040-tss-operator-launcher")
          .replace("__KIT_NAME__", archive.name)
          .replace("__KIT_SHA256__", sha(archive.read_bytes())))
    (OUT / "RUN.ps1").write_text(ps, encoding="utf-8", newline="\n")
    cmd = "@echo off\r\npowershell.exe -NoProfile -ExecutionPolicy Bypass -File \"%~dp0RUN.ps1\"\r\nset code=%ERRORLEVEL%\r\necho.\r\npause\r\nexit /b %code%\r\n"
    (OUT / "RUN.cmd").write_bytes(cmd.encode("ascii"))
    (OUT / "START-HERE.md").write_text(
        "# UCM v0.1 r040 TSS operator review\n\nDouble-click `RUN.cmd`. The launcher verifies and extracts the exact kit, runs a zero-attack custody preflight, then runs the builder-authored operator court with live progress. Evidence is copied beside the command and hash-verified before cleanup. PASS is printed only after cleanup succeeds and a sealed terminal receipt is written. The builder did not execute the adversarial cases.\n",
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
