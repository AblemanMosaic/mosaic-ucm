#!/usr/bin/env python3
"""Prove a focused review can replay from its delivered consumer envelope.

The check builds a fresh kit, extracts only that kit, runs the carried
qualifier from the extracted tree, and compares its semantic receipt with the
builder-workspace receipt.  It is deliberately separate from the focused
qualification suite so it cannot recurse into itself.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile


ROOT = Path(__file__).resolve().parents[1]
BOUNDARY = {"standing": "INFORMATION_ONLY", "authority_effect": "NONE",
            "real_a5": False, "g0": "CLOSED"}


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False).encode("utf-8")


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def build_receipt() -> dict:
    sys.path.insert(0, str(ROOT / "tools"))
    from build_focused_review_closure_r045_operator_kit import build as build_kit
    expected = load(ROOT / "evidence/focused-review-closure-r045/FOCUSED-QUALIFICATION.json")
    with tempfile.TemporaryDirectory(prefix="ucm-review-consumer-") as raw:
        temp = Path(raw); output = temp / "output"; extracted = temp / "extracted"
        build_kit(output)
        kits = sorted(output.glob("*KIT.zip"))
        if len(kits) != 1:
            raise SystemExit("REVIEW_CONSUMER_KIT_SET_INVALID")
        kit_raw = kits[0].read_bytes()
        with zipfile.ZipFile(kits[0], "r") as archive:
            archive.extractall(extracted)
        program = extracted / "program/focused-review-closure-r045"
        subject = load(program / "SUBJECT-DENOMINATOR.json")
        dependency = load(program / "DEPENDENCY-DENOMINATOR.json")
        receipt_paths = [extracted / "CONSUMER-QUALIFICATION-1.json",
                         extracted / "CONSUMER-QUALIFICATION-2.json"]
        diagnostic_paths = [extracted / "CONSUMER-DIAGNOSTICS-1.json",
                            extracted / "CONSUMER-DIAGNOSTICS-2.json"]
        env = os.environ.copy()
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        env["PYTHONPATH"] = str(extracted / "src")
        completions = []
        for receipt_path, diagnostic_path in zip(receipt_paths, diagnostic_paths):
            completions.append(subprocess.run([
                sys.executable, "-B", "tools/qualify_focused_review_closure_r045.py",
                "--expected-subject-root", subject["subject_denominator_root"],
                "--expected-dependency-root", dependency["dependency_denominator_root"],
                "--out", str(receipt_path), "--diagnostics-out", str(diagnostic_path),
            ], cwd=extracted, env=env, capture_output=True, text=True))
        observed = [load(path) if path.is_file() else None for path in receipt_paths]
        diagnostics = [load(path) if path.is_file() else None for path in diagnostic_paths]
        status = ("PASS" if all(item.returncode == 0 for item in completions)
                  and observed == [expected, expected] else "FAIL")
        body = {
            "schema": "mosaic.ucm.review-consumer-closure-check.v0.1",
            "check_id": "review.consumer.exact-envelope-replay",
            "subject_root": expected["subject_denominator_root"],
            "dependency_denominator_root": expected["dependency_denominator_root"],
            "qualification_root": expected["qualification_root"],
            "operator_kit_sha256": sha(kit_raw),
            "consumer_receipt_sha256": [None if item is None
                                        else sha(canonical(item) + b"\n")
                                        for item in observed],
            "consumer_diagnostic_roots": [None if item is None
                                           else item["diagnostic_root"]
                                           for item in diagnostics],
            "semantic_receipts_equal": observed[0] is not None and observed[0] == observed[1],
            "exit_codes": [item.returncode for item in completions],
            "status": status,
            "effect_authorized": False,
            **BOUNDARY,
        }
        return {**body, "record_root": sha(canonical(body))}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    receipt = build_receipt()
    raw = canonical(receipt) + b"\n"
    if args.out is not None:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_bytes(raw)
    print(raw.decode("utf-8").rstrip())
    return 0 if receipt["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
