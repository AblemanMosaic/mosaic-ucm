"""Run the bounded T10 candidate suites and emit a path-neutral witness."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
EXCLUDED_TOP = {"evidence", "review", "dist", "pippi"}
EXCLUDED_NAMES = {
    "CANDIDATE-SOURCE-MANIFEST.json", "QUALIFICATION.json",
    "PROGRAM-GRAPH-PROJECTION.json", "TYPED-REVIEW.json", "HANDOFF.json",
}


def canonical(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False).encode("utf-8")


def rooted(domain: str, value: Any) -> str:
    return hashlib.sha256(domain.encode("ascii") + b"\0" + canonical(value)).hexdigest()


def source_rows() -> list[dict[str, Any]]:
    rows = []
    files = [path for path in ROOT.rglob("*") if path.is_file()]
    for item in sorted(files, key=lambda path: path.relative_to(ROOT).as_posix()):
        relative = item.relative_to(ROOT)
        if relative.parts[0] in EXCLUDED_TOP or "__pycache__" in relative.parts:
            continue
        if item.name in EXCLUDED_NAMES or item.suffix in {".pyc", ".pyo"}:
            continue
        raw = item.read_bytes()
        rows.append({"path": relative.as_posix(), "bytes": len(raw),
                     "sha256": hashlib.sha256(raw).hexdigest()})
    return rows


def source_root() -> tuple[str, int, int]:
    rows = source_rows()
    body = {"members": rows}
    return (rooted("UCM02.T10.CANDIDATE.SOURCE.V1", body), len(rows),
            sum(row["bytes"] for row in rows))


def run_suite(name: str, cwd: Path, start: str) -> dict[str, Any]:
    collector = r'''
import contextlib, io, json, sys, unittest
class SemanticResult(unittest.TestResult):
    def __init__(self):
        super().__init__(); self.rows=[]
    def addSuccess(self, test):
        super().addSuccess(test); self.rows.append({"test_id": test.id(), "status": "PASS"})
    def addSkip(self, test, reason):
        super().addSkip(test, reason); self.rows.append({"test_id": test.id(), "status": "SKIP"})
    def addFailure(self, test, err):
        super().addFailure(test, err); self.rows.append({"test_id": test.id(), "status": "FAIL"})
    def addError(self, test, err):
        super().addError(test, err); self.rows.append({"test_id": test.id(), "status": "ERROR"})
suite=unittest.defaultTestLoader.discover(sys.argv[1])
result=SemanticResult()
with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
    suite.run(result)
print(json.dumps({"tests": sorted(result.rows, key=lambda row: row["test_id"]),
                  "successful": result.wasSuccessful()}, sort_keys=True))
raise SystemExit(0 if result.wasSuccessful() else 1)
'''
    command = [sys.executable, "-c", collector, start]
    environment = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    result = subprocess.run(command, cwd=cwd, env=environment,
                            capture_output=True, text=True)
    output = result.stdout.strip().splitlines()
    if result.returncode or not output:
        raise RuntimeError(f"QUALIFICATION_SUITE_FAILED:{name}\n{result.stdout}\n{result.stderr}")
    payload = json.loads(output[-1])
    tests = payload["tests"]
    if not payload["successful"] or not tests:
        raise RuntimeError(f"QUALIFICATION_SUITE_FAILED:{name}")
    return {
        "suite": name,
        "logical_command": f"python semantic-unittest-collector {start}",
        "tests": tests,
        "pass_count": sum(row["status"] == "PASS" for row in tests),
        "skip_count": sum(row["status"] == "SKIP" for row in tests),
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--platform", required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    before = source_root()
    suites = [
        run_suite("frontier-registry", ROOT, "tests"),
        run_suite("ucm-v02-federation", ROOT / "subject" / "federation", "tests"),
    ]
    after = source_root()
    if before != after:
        raise RuntimeError("QUALIFICATION_SOURCE_CHANGED")
    body = {
        "schema": "ucm02.t10.qualification-witness.v0.1",
        "candidate": "UCM02.T10.R001-CANDIDATE",
        "platform": args.platform,
        "python": f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}",
        "source_root": before[0],
        "source_member_count": before[1],
        "source_logical_bytes": before[2],
        "suites": suites,
        "status": "PASS",
        "standing": "BUILDER_EVIDENCE",
        "authority_effect": "NONE",
    }
    record = {**body, "witness_root": rooted("UCM02.T10.QUALIFICATION.WITNESS.V0.1", body)}
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_bytes(json.dumps(record, indent=2, sort_keys=True).encode("utf-8") + b"\n")
    print(json.dumps({"status": "PASS", "platform": args.platform,
                      "tests": sum(len(x["tests"]) for x in suites),
                      "witness_root": record["witness_root"]}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
