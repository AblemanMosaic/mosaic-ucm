#!/usr/bin/env python3
"""Build the exact double-click r048 convergence operator court."""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import os
from pathlib import Path, PurePosixPath
import shutil
import subprocess
import sys
import tempfile
import zipfile


ROOT = Path(__file__).resolve().parents[1]
CAMPAIGN = ROOT / "campaign/review-convergence-r048"
FIXED = (1980, 1, 1, 0, 0, 0)
BOUNDARY = {"standing": "INFORMATION_ONLY", "authority_effect": "NONE",
            "real_a5": False, "g0": "CLOSED"}


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False).encode("utf-8")


def sha(raw): return hashlib.sha256(raw).hexdigest()
def load(path): return json.loads(Path(path).read_text(encoding="utf-8"))


def safe(name):
    path = PurePosixPath(name)
    if (not name or name != path.as_posix() or path.is_absolute()
            or any(part in {"", ".", ".."} for part in path.parts)):
        raise SystemExit("UNSAFE_OPERATOR_MEMBER:" + name)
    return name


def zip_bytes(rows):
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, "w", compression=zipfile.ZIP_STORED) as archive:
        for name, raw in sorted(rows.items()):
            info = zipfile.ZipInfo(safe(name), FIXED); info.create_system = 3
            info.compress_type = zipfile.ZIP_STORED; info.external_attr = 0o100644 << 16
            archive.writestr(info, raw)
    return stream.getvalue()


def verify_self_contained_campaign_replay(kit_raw):
    staging_parent = ROOT / "staging"
    staging_parent.mkdir(parents=True, exist_ok=True)
    stage = Path(tempfile.mkdtemp(prefix=".r048-operator-replay-", dir=staging_parent))
    try:
        with zipfile.ZipFile(io.BytesIO(kit_raw)) as archive:
            archive.extractall(stage)
        env = os.environ.copy()
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        env["PYTHONPATH"] = str(stage / "src") + os.pathsep + str(stage)
        result = subprocess.run(
            [sys.executable, "-B", "tools/build_review_convergence_r048_campaign.py", "--check"],
            cwd=stage, env=env, capture_output=True, text=True, check=False)
        if result.returncode != 0:
            detail = sha((result.stdout + "\n" + result.stderr).encode("utf-8"))
            raise SystemExit("R048_OPERATOR_SELF_CONTAINED_REPLAY_FAILED:" + detail)
    finally:
        shutil.rmtree(stage, ignore_errors=False)


def build(output):
    candidate = load(CAMPAIGN / "CANDIDATE-MANIFEST.json")
    journal = load(CAMPAIGN / "MUTATION-JOURNAL.json")
    evaluation = load(CAMPAIGN / "REVIEW-CONVERGENCE-EVALUATION.json")
    freeze = load(CAMPAIGN / "REVIEW-CONVERGENCE-FREEZE.json")
    admission = load(CAMPAIGN / "REVIEW-PACKAGING-ADMISSION.json")
    if (evaluation["phase"] != "FREEZE_READY" or not evaluation["freeze_eligible"]
            or admission["freeze_root"] != freeze["freeze_root"]
            or freeze["frozen_candidate_root"] != candidate["candidate_root"]):
        raise SystemExit("R048_SUCCESSOR_PACKAGING_NOT_ADMITTED")
    rows = {}
    for member in candidate["members"]:
        path = ROOT / member["path"]
        raw = path.read_bytes()
        if len(raw) != member["bytes"] or sha(raw) != member["sha256"]:
            raise SystemExit("R048_CANDIDATE_MEMBER_DRIFT:" + member["path"])
        rows[member["path"]] = raw
    for path in sorted(CAMPAIGN.glob("*.json"), key=lambda item: item.as_posix()):
        rows[path.relative_to(ROOT).as_posix()] = path.read_bytes()
    rows["RUN-TIER1.py"] = (ROOT / "tools/run_review_convergence_r048_tier1.py").read_bytes()
    members = [{"path": name, "bytes": len(raw), "sha256": sha(raw)}
               for name, raw in sorted(rows.items())]
    manifest_body = {
        "schema": "mosaic.ucm.r048-review-convergence-operator-kit.v0.1",
        "engineering_revision": "r048", "subject_root": candidate["candidate_root"],
        "mutation_journal_root": journal["mutation_journal_root"],
        "convergence_evaluation_root": evaluation["evaluation_root"],
        "freeze_root": freeze["freeze_root"],
        "packaging_admission_root": admission["admission_root"],
        "members": members, "member_count": len(members),
        "builder_authored": True, "operator_executed": False,
        "tier1_executed": False, **BOUNDARY}
    manifest = {**manifest_body, "manifest_root": sha(canonical(manifest_body))}
    rows["KIT-MANIFEST.json"] = canonical(manifest) + b"\n"
    kit_raw = zip_bytes(rows); kit_sha = sha(kit_raw)
    verify_self_contained_campaign_replay(kit_raw)
    output = Path(output).resolve()
    if output.exists() and any(output.iterdir()):
        raise SystemExit("R048_OPERATOR_OUTPUT_NOT_EMPTY")
    handoff = output / "handoff"; handoff.mkdir(parents=True, exist_ok=False)
    kit_name = "UCM-r048-REVIEW-CONVERGENCE-OPERATOR-KIT.zip"
    (handoff / kit_name).write_bytes(kit_raw)
    ps1 = rf'''$ErrorActionPreference = 'Stop'
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$kit = Join-Path $here '{kit_name}'
$expected = '{kit_sha}'
$temp = Join-Path ([IO.Path]::GetTempPath()) ('UCM-r048-CONVERGENCE-' + [guid]::NewGuid().ToString('N'))
$python = $null
$env:PYTHONDONTWRITEBYTECODE = '1'
Write-Host 'UCM r048 institutional review convergence operator Tier 1 court'
try {{
  Write-Host '[1/7] Verifying the sealed operator kit...'
  if ((Get-FileHash -Algorithm SHA256 -LiteralPath $kit).Hash.ToLowerInvariant() -ne $expected) {{ throw 'OPERATOR_KIT_HASH_MISMATCH' }}
  Write-Host '[2/7] Extracting into a disposable review workspace...'
  New-Item -ItemType Directory -Path $temp | Out-Null
  Expand-Archive -LiteralPath $kit -DestinationPath $temp
  foreach ($candidate in @("$env:LocalAppData\Programs\Python\Python313\python.exe", "$env:LocalAppData\Programs\Python\Python312\python.exe", 'python')) {{
    if ($null -eq $python) {{ if ($candidate -eq 'python') {{ $python = $candidate }} elseif (Test-Path -LiteralPath $candidate) {{ $python = $candidate }} }}
  }}
  Write-Host '[3/7] Running custody preflight (zero attack cases)...'
  & $python (Join-Path $temp 'RUN-TIER1.py') --kit-root $temp --preflight-only
  if ($LASTEXITCODE -ne 0) {{ throw 'CUSTODY_PREFLIGHT_FAILED' }}
  Write-Host '[4/7] Running direct operator cases with live progress...'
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
    (handoff / "RUN.ps1").write_text(ps1, encoding="utf-8", newline="\r\n")
    (handoff / "RUN.cmd").write_text(
        '@echo off\r\npowershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0RUN.ps1"\r\nset "RC=%ERRORLEVEL%"\r\necho.\r\npause\r\nexit /b %RC%\r\n',
        encoding="utf-8", newline="")
    start = {"schema": "mosaic.ucm.r048-review-convergence-operator-launch.v0.1",
             "operator_kit": kit_name, "operator_kit_sha256": kit_sha,
             "operator_kit_root": manifest["manifest_root"],
             "subject_root": candidate["candidate_root"],
             "freeze_root": freeze["freeze_root"],
             "packaging_admission_root": admission["admission_root"],
             "launch": "Double-click RUN.cmd on Windows.", **BOUNDARY}
    (handoff / "START-HERE.json").write_bytes(canonical(start) + b"\n")
    artifacts = []
    for name in (kit_name, "RUN.ps1", "RUN.cmd", "START-HERE.json"):
        raw = (handoff / name).read_bytes()
        artifacts.append({"source_path": (handoff / name).resolve().as_posix(),
                          "destination_path": name, "sha256": sha(raw),
                          "required_by": "r048 operator launch"})
    boundary_body = {"schema": "codex.exact-artifact-boundary.v1",
        "boundary_id": "ucm-r048-review-convergence-operator",
        "artifacts": artifacts,
        "runner_required_paths": sorted(row["destination_path"] for row in artifacts),
        "allow_extra_artifacts": False,
        "policy": {"maximum_transfers": 1, "maximum_invocations": 1,
                   "maximum_retries": 0, "preserve_prior_custody": True,
                   "terminal_capture": ["stdout", "stderr", "exit_code", "terminal_receipt"]}}
    boundary = {**boundary_body, "boundary_root": sha(canonical(boundary_body))}
    (output / "EXACT-ARTIFACT-BOUNDARY.json").write_bytes(canonical(boundary) + b"\n")
    return {"status": "PASS", "directory": str(handoff), "kit_sha256": kit_sha,
            "operator_kit_root": manifest["manifest_root"], "members": len(members),
            "boundary_root": boundary["boundary_root"], **BOUNDARY}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path,
        default=ROOT / "dist/UCM-r048-REVIEW-CONVERGENCE-OPERATOR-REVIEW-READY")
    args = parser.parse_args(); print(json.dumps(build(args.output), sort_keys=True)); return 0


if __name__ == "__main__":
    raise SystemExit(main())

