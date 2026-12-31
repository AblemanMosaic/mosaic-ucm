#!/usr/bin/env python3
"""Build the compact double-click r045 focused-review operator kit."""
from __future__ import annotations

import argparse
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import zipfile


ROOT = Path(__file__).resolve().parents[1]
FIXED = (1980, 1, 1, 0, 0, 0)
BOUNDARY = {"standing": "INFORMATION_ONLY", "authority_effect": "NONE",
            "real_a5": False, "g0": "CLOSED"}


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False).encode("utf-8")


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def build(output):
    program_dir = ROOT / "program/focused-review-closure-r045"
    campaign_dir = ROOT / "campaign/focused-review-closure-r045"
    evidence_dir = ROOT / "evidence/focused-review-closure-r045"
    dependency = load(program_dir / "DEPENDENCY-DENOMINATOR.json")
    rows = {}
    for member in dependency["members"]:
        source = ROOT.joinpath(*PurePosixPath(member["path"]).parts)
        raw = source.read_bytes()
        if sha(raw) != member["sha256"] or len(raw) != member["bytes"]:
            raise SystemExit("FOCUSED_R045_DEPENDENCY_DRIFT:" + member["path"])
        rows[member["path"]] = raw
    for directory, prefix in ((program_dir, "program/focused-review-closure-r045"),
                              (campaign_dir, "campaign/focused-review-closure-r045"),
                              (evidence_dir, "evidence/focused-review-closure-r045")):
        for source in sorted(directory.glob("*.json"), key=lambda path: path.as_posix()):
            rows[f"{prefix}/{source.name}"] = source.read_bytes()
    runner = ROOT / "tools/run_focused_review_closure_r045_tier1.py"
    rows["RUN-TIER1.py"] = runner.read_bytes()
    qualification = load(evidence_dir / "FOCUSED-QUALIFICATION.json")
    diagnostics = load(evidence_dir / "FOCUSED-DIAGNOSTICS.json")
    anchors = load(campaign_dir / "EXTERNAL-ANCHORS.json")
    verdict = load(campaign_dir / "REVIEW-VERDICT-AXES.json")
    program = load(program_dir / "PROGRAM.json")
    members = [{"path": name, "sha256": sha(raw), "bytes": len(raw)}
               for name, raw in sorted(rows.items())]
    manifest_body = {
        "schema": "mosaic.ucm.focused-review-r045-operator-kit.v0.1",
        "engineering_revision": "r045", "members": members,
        "member_count": len(members),
        "subject_root": anchors["subject_root"],
        "dependency_denominator_root": qualification["dependency_denominator_root"],
        "qualification_root": anchors["qualification_root"],
        "diagnostic_root": diagnostics["diagnostic_root"],
        "evidence_catalog_root": anchors["evidence_catalog_root"],
        "review_plan_root": anchors["review_plan_root"],
        "program_graph_root": anchors["program_graph_root"],
        "program_status_root": anchors["program_status_root"],
        "anchor_root": anchors["anchor_root"],
        "verdict_root": verdict["verdict_root"],
        "program_root": program["program_root"],
        "builder_authored": True, "operator_executed": False,
        "tier1_executed": False, **BOUNDARY,
    }
    manifest = {**manifest_body, "manifest_root": sha(canonical(manifest_body))}
    rows["KIT-MANIFEST.json"] = canonical(manifest) + b"\n"
    archive = io.BytesIO()
    with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_STORED) as package:
        for name, raw in sorted(rows.items()):
            info = zipfile.ZipInfo(name, FIXED); info.create_system = 3
            info.compress_type = zipfile.ZIP_STORED; info.external_attr = 0o100644 << 16
            package.writestr(info, raw)
    kit_raw = archive.getvalue(); output = Path(output).resolve()
    if output.exists() and any(output.iterdir()):
        raise SystemExit("FOCUSED_R045_OPERATOR_OUTPUT_NOT_EMPTY")
    output.mkdir(parents=True, exist_ok=True)
    kit_name = "UCM-r045-FOCUSED-REVIEW-CLOSURE-OPERATOR-KIT.zip"
    (output / kit_name).write_bytes(kit_raw); kit_sha = sha(kit_raw)
    ps1 = f'''$ErrorActionPreference = 'Stop'
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$kit = Join-Path $here '{kit_name}'
$expected = '{kit_sha}'
$temp = Join-Path ([IO.Path]::GetTempPath()) ('UCM-r045-FOCUSED-REVIEW-' + [guid]::NewGuid().ToString('N'))
$python = $null
$env:PYTHONDONTWRITEBYTECODE = '1'
Write-Host 'UCM r045 focused-review closure operator Tier 1 court'
try {{
  Write-Host '[1/7] Verifying the sealed operator kit...'
  if ((Get-FileHash -Algorithm SHA256 -LiteralPath $kit).Hash.ToLowerInvariant() -ne $expected) {{ throw 'OPERATOR_KIT_HASH_MISMATCH' }}
  Write-Host '[2/7] Extracting into a disposable review workspace...'
  New-Item -ItemType Directory -Path $temp | Out-Null
  Expand-Archive -LiteralPath $kit -DestinationPath $temp
  foreach ($candidate in @("$env:LocalAppData\\Programs\\Python\\Python313\\python.exe", "$env:LocalAppData\\Programs\\Python\\Python312\\python.exe", 'python')) {{
    if ($null -eq $python) {{ if ($candidate -eq 'python') {{ $python = $candidate }} elseif (Test-Path -LiteralPath $candidate) {{ $python = $candidate }} }}
  }}
  Write-Host '[3/7] Running custody preflight (zero attack cases)...'
  & $python (Join-Path $temp 'RUN-TIER1.py') --kit-root $temp --preflight-only
  if ($LASTEXITCODE -ne 0) {{ throw 'CUSTODY_PREFLIGHT_FAILED' }}
  Write-Host '[4/7] Running operator cases with live progress...'
  & $python (Join-Path $temp 'RUN-TIER1.py') --kit-root $temp --out-dir $here
  if ($LASTEXITCODE -ne 0) {{ throw 'TIER1_HOLD_FOR_REPAIR' }}
  Write-Host '[5/7] Evidence preserved beside this command.'
  Write-Host '[6/7] Court status PASS.'
  Write-Host 'PASS - sealed operator evidence was written beside this command.'
}} catch {{
  Write-Host ('HOLD_FOR_REPAIR - ' + $_.Exception.Message)
  exit 1
}} finally {{
  Write-Host '[7/7] Removing disposable review files...'
  if (Test-Path -LiteralPath $temp) {{ Remove-Item -LiteralPath $temp -Recurse -Force }}
}}
'''
    (output / "RUN.ps1").write_text(ps1, encoding="utf-8", newline="\r\n")
    (output / "RUN.cmd").write_text(
        '@echo off\r\npowershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0\\RUN.ps1"\r\nset "RC=%ERRORLEVEL%"\r\necho.\r\npause\r\nexit /b %RC%\r\n',
        encoding="utf-8", newline="")
    start = {"schema": "mosaic.ucm.focused-review-r045-operator-launch.v0.1",
        "operator_kit": kit_name, "operator_kit_sha256": kit_sha,
        "operator_kit_root": manifest["manifest_root"],
        "subject_root": manifest["subject_root"],
        "qualification_root": manifest["qualification_root"],
        "diagnostic_root": manifest["diagnostic_root"],
        "anchor_root": manifest["anchor_root"],
        "verdict_root": manifest["verdict_root"],
        "launch": "Double-click RUN.cmd on Windows.", **BOUNDARY}
    (output / "START-HERE.json").write_bytes(canonical(start) + b"\n")
    return {"status": "PASS", "directory": str(output), "kit_sha256": kit_sha,
        "operator_kit_root": manifest["manifest_root"], "members": len(members),
        **BOUNDARY}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path,
        default=ROOT / "dist/UCM-r045-FOCUSED-REVIEW-CLOSURE-OPERATOR-REVIEW-READY")
    args = parser.parse_args(); print(json.dumps(build(args.output), sort_keys=True)); return 0


if __name__ == "__main__":
    raise SystemExit(main())
