from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import shutil
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "dist" / "UCM-r039-TSS-OPERATOR-REVIEW-READY-REPAIRED-r001"
FIXED = (1980, 1, 1, 0, 0, 0)
BOUNDARY = {"standing": "INFORMATION_ONLY", "authority_effect": "NONE",
            "real_a5": False, "g0": "CLOSED"}


def canonical(value: object) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False).encode()


def sha(raw: bytes) -> str: return hashlib.sha256(raw).hexdigest()


def rows() -> dict[str, bytes]:
    result = {"RUN-TIER1.py": (ROOT / "tools/run_tss_r039_tier1.py").read_bytes()}
    for source in sorted((ROOT / "src").rglob("*.py")):
        result["src/" + source.relative_to(ROOT / "src").as_posix()] = source.read_bytes()
    for relative in ("spec/TEMPORAL-STATE-CONTRACT.json", "spec/TEMPORAL-STATE-IR.json",
                     "examples/temporal-state-systems/DEMONSTRATION-SUITE.json",
                     "program/tss-r039/PROGRAM.json", "program/tss-r039/WORK-INVENTORY.json",
                     "evidence/r039-tss/POSITIVE-QUALIFICATION.json"):
        result[relative] = (ROOT / relative).read_bytes()
    predecessor = (ROOT / "dist" / "UCM-r039-TSS-OPERATOR-REVIEW-READY" /
                   "UCM-r039-TSS-TIER1-EVIDENCE-310329537c81adbd.zip")
    predecessor_raw = predecessor.read_bytes()
    with zipfile.ZipFile(predecessor) as archive:
        prior_result = json.loads(archive.read("TIER1-RESULT.json"))
    if (sha(predecessor_raw) != "78e3542f5503232f1d4ab38ebbd8fe7272386da5c0b0ae9fad077ab668bb2852"
            or prior_result.get("court_root") != "310329537c81adbd44c2030dfdb3001d46f47846fa6513db50727293a88eb64d"):
        raise ValueError("PREDECESSOR_TIER1_EVIDENCE_MISMATCH")
    repair_body = {
        "schema": "mosaic.ucm.tss-r039-tier1-repair.v0.1",
        "repair_id": "TSS-r039-TIER1-REPAIR-r001",
        "predecessor_operator_kit_root": prior_result["operator_kit_root"],
        "predecessor_court_root": prior_result["court_root"],
        "predecessor_evidence_sha256": sha(predecessor_raw),
        "failed_case_id": "CONTRACT-DENOMINATOR-SHRINK",
        "classification": "COURT_EXPECTATION_MISMATCH_PRODUCT_REFUSED_CORRECTLY",
        "observed_product_refusal": "TSS_CONTRACT_INVALID",
        "incorrect_prior_expected_code": "TSS_CONTRACT_MISMATCH",
        "repair_scope": ["RUN-TIER1.py", "tests/test_temporal_state.py"],
        **BOUNDARY,
    }
    result["program/tss-r039/TIER1-REPAIR-r001.json"] = canonical({
        **repair_body, "repair_root": sha(canonical(repair_body))}) + b"\n"
    result["predecessor/UCM-r039-TSS-TIER1-HOLD-EVIDENCE.zip"] = predecessor_raw
    members = [{"path": name, "sha256": sha(raw), "bytes": len(raw)} for name, raw in sorted(result.items())]
    body = {"schema": "mosaic.ucm.tss-r039-operator-kit-manifest.v0.1",
        "builder_authored": True, "operator_executed": False, "tier1_executed": False,
        "members": members, "member_count": len(members), **BOUNDARY}
    result["KIT-MANIFEST.json"] = canonical({**body, "operator_kit_root": sha(canonical(body))}) + b"\n"
    return result


def launcher(archive_name: str, expected: str) -> str:
    return f'''$ErrorActionPreference='Stop'
$here=Split-Path -Parent $MyInvocation.MyCommand.Path
$archive=Join-Path $here '{archive_name}'
$temp=Join-Path ([IO.Path]::GetTempPath()) ('UCM-r039-TSS-'+[guid]::NewGuid().ToString('N'))
try {{
  Write-Host 'UCM r039 Temporal State Systems operator Tier 1 court'
  Write-Host '[1/7] Verifying the sealed operator kit...'
  if((Get-FileHash -Algorithm SHA256 -LiteralPath $archive).Hash.ToLower() -ne '{expected}'){{throw 'OPERATOR_KIT_HASH_MISMATCH'}}
  Write-Host '[2/7] Extracting into a disposable review workspace...'
  New-Item -ItemType Directory -Path $temp|Out-Null; Expand-Archive -LiteralPath $archive -DestinationPath $temp
  $python=$null
  foreach($candidate in @(@('py','-3.12'),@('python',''))){{try{{if($candidate[0] -eq 'py'){{& py -3.12 -c 'import sys;assert sys.version_info[:2]>=(3,12)' 2>$null}}else{{& python -c 'import sys;assert sys.version_info[:2]>=(3,12)' 2>$null}};if($LASTEXITCODE -eq 0){{$python=$candidate;break}}}}catch{{}}}}
  if($null -eq $python){{throw 'PYTHON_3_12_OR_NEWER_REQUIRED'}}
  Write-Host '[3/7] Running custody preflight (zero attack cases)...'
  if($python[0] -eq 'py'){{& py -3.12 -B (Join-Path $temp 'RUN-TIER1.py') --kit-root $temp --out-dir (Join-Path $temp 'evidence') --preflight-only}}else{{& python -B (Join-Path $temp 'RUN-TIER1.py') --kit-root $temp --out-dir (Join-Path $temp 'evidence') --preflight-only}}
  if($LASTEXITCODE -ne 0){{throw 'CUSTODY_PREFLIGHT_FAILED'}}
  Write-Host '[4/7] Running operator cases with live progress...'
  if($python[0] -eq 'py'){{& py -3.12 -B (Join-Path $temp 'RUN-TIER1.py') --kit-root $temp --out-dir (Join-Path $temp 'evidence')}}else{{& python -B (Join-Path $temp 'RUN-TIER1.py') --kit-root $temp --out-dir (Join-Path $temp 'evidence')}}
  $code=$LASTEXITCODE; $evidence=Get-ChildItem -LiteralPath (Join-Path $temp 'evidence') -Filter '*.zip'|Select-Object -First 1
  if($null -eq $evidence){{throw 'TIER1_EVIDENCE_MISSING'}}
  $dest=Join-Path $here $evidence.Name; Copy-Item -LiteralPath $evidence.FullName -Destination $dest -Force
  Write-Host ('[5/7] Preserved evidence: '+$dest)
  if($code -ne 0){{throw 'TIER1_HOLD_FOR_REPAIR'}}
  Write-Host '[6/7] Court status PASS.'; Write-Host 'PASS - sealed operator evidence was written beside this command.'
}} catch {{ Write-Host ('HOLD_FOR_REPAIR - '+$_.Exception.Message); $global:LASTEXITCODE=3 }} finally {{
  Write-Host '[7/7] Removing disposable review files...'; if(Test-Path -LiteralPath $temp){{Remove-Item -LiteralPath $temp -Recurse -Force}}
  Write-Host ''; Write-Host 'Press any key to continue . . .'; $null=$Host.UI.RawUI.ReadKey('NoEcho,IncludeKeyDown')
}}
'''


def main() -> int:
    argparse.ArgumentParser().parse_args(); OUT.mkdir(parents=True, exist_ok=True)
    package = rows(); archive = OUT / "UCM-r039-TSS-OPERATOR-KIT-REPAIRED-r001.zip"
    with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as output:
        for name, raw in sorted(package.items()):
            info = zipfile.ZipInfo(name, FIXED); info.create_system = 3
            info.external_attr = 0o100644 << 16; info.compress_type = zipfile.ZIP_DEFLATED
            output.writestr(info, raw)
    digest = sha(archive.read_bytes()); ps = launcher(archive.name, digest)
    (OUT / "RUN.ps1").write_text(ps, encoding="utf-8", newline="\r\n")
    (OUT / "RUN.cmd").write_text('@echo off\r\npowershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0RUN.ps1"\r\n', encoding="utf-8", newline="")
    (OUT / "START-HERE.md").write_text("# UCM r039 TSS operator review — repaired r001\n\nDouble-click `RUN.cmd`. It verifies and extracts the exact repaired kit, runs a zero-attack custody preflight, then executes the builder-authored operator court with live progress. The prior HOLD evidence is preserved inside the kit. The repair corrects the court's typed-code expectation; the TSS compiler already refused the denominator-shrunk contract. Evidence is preserved beside the launcher and disposable files are removed. The builder did not execute the adversarial cases.\n", encoding="utf-8", newline="\n")
    print(json.dumps({"status":"PASS","operator_kit_sha256":digest,"directory":str(OUT),**BOUNDARY},sort_keys=True));return 0


if __name__ == "__main__": raise SystemExit(main())
