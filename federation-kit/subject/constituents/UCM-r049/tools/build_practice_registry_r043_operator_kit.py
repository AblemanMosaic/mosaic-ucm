#!/usr/bin/env python3
"""Build the compact double-click r043 practice-registry operator kit."""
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


def build(output):
    program_dir = ROOT / "program/practice-registry-r043"
    campaign_dir = ROOT / "campaign/practice-registry-r043"
    qualification = ROOT / "evidence/practice-registry-r043/POSITIVE-QUALIFICATION.json"
    denominator = json.loads((program_dir / "SOURCE-DENOMINATOR.json").read_text(encoding="utf-8"))
    rows = {}
    for member in denominator["members"]:
        source = ROOT / PurePosixPath(member["path"])
        raw = source.read_bytes()
        if sha(raw) != member["sha256"] or len(raw) != member["bytes"]:
            raise SystemExit("PRACTICE_R043_SOURCE_DENOMINATOR_DRIFT:" + member["path"])
        rows[member["path"]] = raw
    for directory, prefix in ((program_dir, "program/practice-registry-r043"),
                              (campaign_dir, "campaign/practice-registry-r043")):
        for source in sorted(directory.glob("*.json")):
            rows[f"{prefix}/{source.name}"] = source.read_bytes()
    rows["evidence/practice-registry-r043/POSITIVE-QUALIFICATION.json"] = qualification.read_bytes()
    rows["release/SOURCE-MANIFEST.json"] = (ROOT / "release/SOURCE-MANIFEST.json").read_bytes()
    rows["RUN-TIER1.py"] = (ROOT / "tools/run_practice_registry_r043_tier1.py").read_bytes()
    members = [{"path": name, "sha256": sha(raw), "bytes": len(raw)}
               for name, raw in sorted(rows.items())]
    manifest_body = {"schema": "mosaic.ucm.practice-registry-r043-operator-kit.v0.1",
        "engineering_revision": "r043", "members": members,
        "member_count": len(members),
        "subject_root": json.loads(rows["evidence/practice-registry-r043/POSITIVE-QUALIFICATION.json"])["source_manifest_root"],
        "release_source_root": json.loads(rows["release/SOURCE-MANIFEST.json"])["root"],
        "qualification_root": json.loads(rows["evidence/practice-registry-r043/POSITIVE-QUALIFICATION.json"])["root"],
        "builder_authored": True, "operator_executed": False,
        "tier1_executed": False, **BOUNDARY}
    manifest = {**manifest_body, "manifest_root": sha(canonical(manifest_body))}
    rows["KIT-MANIFEST.json"] = canonical(manifest) + b"\n"
    archive = io.BytesIO()
    with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED,
                         compresslevel=9) as package:
        for name, raw in sorted(rows.items()):
            info = zipfile.ZipInfo(name, FIXED); info.create_system = 3
            info.compress_type = zipfile.ZIP_DEFLATED; info.external_attr = 0o100644 << 16
            package.writestr(info, raw)
    kit_raw = archive.getvalue(); output = Path(output).resolve()
    if output.exists() and any(output.iterdir()):
        raise SystemExit("PRACTICE_R043_OPERATOR_OUTPUT_NOT_EMPTY")
    output.mkdir(parents=True, exist_ok=True)
    kit_name = "UCM-r043-PRACTICE-REGISTRY-OPERATOR-KIT.zip"
    (output / kit_name).write_bytes(kit_raw)
    kit_sha = sha(kit_raw)
    ps1 = f'''$ErrorActionPreference = 'Stop'
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$kit = Join-Path $here '{kit_name}'
$expected = '{kit_sha}'
$temp = Join-Path ([IO.Path]::GetTempPath()) ('UCM-r043-PRACTICE-' + [guid]::NewGuid().ToString('N'))
$python = $null
Write-Host 'UCM r043 Constitutional Practice Registry operator Tier 1 court'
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
        '@echo off\r\npowershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0RUN.ps1"\r\nset "RC=%ERRORLEVEL%"\r\necho.\r\npause\r\nexit /b %RC%\r\n',
        encoding="utf-8", newline="")
    start = {"schema": "mosaic.ucm.practice-registry-r043-operator-launch.v0.1",
        "operator_kit": kit_name, "operator_kit_sha256": kit_sha,
        "operator_kit_root": manifest["manifest_root"],
        "subject_root": manifest["subject_root"],
        "qualification_root": manifest["qualification_root"],
        "launch": "Double-click RUN.cmd on Windows.", **BOUNDARY}
    (output / "START-HERE.json").write_bytes(canonical(start) + b"\n")
    return {"status": "PASS", "directory": str(output), "kit_sha256": kit_sha,
        "operator_kit_root": manifest["manifest_root"], "members": len(members), **BOUNDARY}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path,
        default=ROOT / "dist/UCM-r043-PRACTICE-REGISTRY-OPERATOR-REVIEW-READY")
    args = parser.parse_args(); print(json.dumps(build(args.output), sort_keys=True)); return 0


if __name__ == "__main__":
    raise SystemExit(main())
