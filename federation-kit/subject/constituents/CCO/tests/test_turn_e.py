"""Turn E invariants for the reserved packet, candidate custody and reviewer handoff."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from zipfile import ZipFile


ROOT = Path(__file__).resolve().parents[1]
QUAL = ROOT / "qualification"
ORIGINALS = os.environ.get("CCO_COMPILER_PACKETS")


def run_script(script, *args):
    return subprocess.run([sys.executable, "-E", "-s", "-B", str(QUAL / script), *map(str, args)],
                          capture_output=True, cwd=ROOT)


class TurnEQualification(unittest.TestCase):
    def test_producer_rebuilds_reserved_bytes_from_public_seed(self):
        manifest = json.loads((QUAL / "challenge.json").read_bytes())
        frozen = (QUAL / "fixtures" / manifest["archive"]).read_bytes()
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "reference.zip"
            proc = run_script("reference_producer.py", "--output", path, "--seed", manifest["seed"])
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertEqual(path.read_bytes(), frozen)
        self.assertEqual(hashlib.sha256(frozen).hexdigest(), manifest["archive_sha256"])

    def test_reference_missing_total_is_preserved_and_equality_is_within(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "example.zip"
            self.assertEqual(run_script("reference_producer.py", "--output", path, "--seed", 0).returncode, 0)
            with ZipFile(path) as z:
                carry, spill, unknown = json.loads(z.read("cases.json"))["records"]
            self.assertEqual(carry["total_bytes"], carry["ceiling_bytes"])
            self.assertEqual(carry["assessment"], "within_budget")
            self.assertGreater(spill["total_bytes"], spill["ceiling_bytes"])
            self.assertEqual(spill["assessment"], "budget_exceeded")
            self.assertIsNone(unknown["total_bytes"])
            self.assertEqual(unknown["assessment"], "size_unknown")

    def test_qualification_requires_originals_and_marks_blocked_checks(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = run_script("review.py", "--originals", tmp)
            self.assertEqual(result.returncode, 2, result.stderr)
            report = json.loads(result.stdout)
            self.assertEqual(report["status"], "FAIL")
            checks = report["receiver_qualification"]["cases"]
            self.assertEqual(checks["candidate"]["status"], "PASS")
            self.assertEqual(checks["reference-challenge"]["status"], "PASS")
            self.assertEqual(checks["T4-R003"]["status"], "FAIL")
            self.assertEqual(checks["changed-known"]["status"], "BLOCKED")
            self.assertNotIn("source_readback", report)

    def test_changed_candidate_blocks_execution(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            with ZipFile(QUAL / "fixtures/receiver-turn-d.zip") as archive:
                archive.extractall(tmp)
            candidate = base / "cco-workbench"
            readme = candidate / "README.md"
            readme.write_bytes(readme.read_bytes() + b"\nReviewer annotation\n")
            result = run_script("run.py", "--receiver", candidate, "--originals", tmp)
            self.assertNotEqual(result.returncode, 0)
            checks = json.loads(result.stdout)["cases"]
            self.assertEqual(checks["candidate"]["status"], "FAIL")
            self.assertEqual(checks["reference-challenge"]["status"], "BLOCKED")

    @unittest.skipUnless(ORIGINALS, "Set CCO_COMPILER_PACKETS to the four original evidence archives.")
    def test_complete_qualification_matches_committed_result(self):
        result = run_script("review.py", "--originals", Path(ORIGINALS).resolve())
        self.assertEqual(result.returncode, 0, (result.stderr, result.stdout[-950:]))
        report = json.loads(result.stdout)
        self.assertEqual(report, json.loads((ROOT / "receipts/turn-e.json").read_bytes()))
        self.assertEqual(report["status"], "PASS")
        self.assertEqual(len(report["source_readback"]["pairs"]), 12)
        self.assertEqual(len(report["source_readback"]["held"]), 4)
        self.assertEqual(report["native_corpus_recount"]["recorded_lane_outcomes_checked"], 4948)
        self.assertEqual([r["resource_disposition"] for r in report["reserved_resource_cases"]["records"]],
                         ["SATISFIED", "REFUSED", "HELD"])


if __name__ == "__main__":
    unittest.main()
