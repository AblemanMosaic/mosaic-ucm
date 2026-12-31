"""Exercise the fresh-evidence receiver with independent file pins and process captures."""
import hashlib
import json
from pathlib import Path
import shutil
import tempfile
import unittest

from integration.receiver import receive


ROOT = Path(__file__).resolve().parents[1]
EXCHANGE = ROOT / "integration" / "exchange"
OBLIGATION = "66f4814a114327aa9dd87967f5c801459c6e57c7ae8f3c2ea6accf973e1b0563"
OCCURRENCE = "2ee5882a0d38ec22621ad8fe6f7cb8cebb271a90e47033a51906fad73f23b350"


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def write_json(path, obj):
    raw = (json.dumps(obj, indent=2) + "\n").encode()
    path.write_bytes(raw)
    return sha(raw)


class FreshExchangeTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.exchange = Path(tmp.name) / "exchange"
        shutil.copytree(EXCHANGE, self.exchange)
        self.manifest = self.exchange / "occurrence.json"
        self.data = json.loads(self.manifest.read_bytes())

    def verify(self, occurrence=OCCURRENCE):
        return receive(self.exchange, OBLIGATION, occurrence)

    def test_lawful_resource_refusal_matches_a_frozen_expectation(self):
        report = self.verify()
        self.assertEqual(report["status"], "MATCHED", report)
        self.assertEqual([case["disposition"] for case in report["cases"]], ["MATCHED"] * 2)
        self.assertEqual(report["authority_effect"], "NONE")

    def test_missing_empty_capture_is_a_missing_witness(self):
        (self.exchange / self.data["cases"][1]["stdout"]["path"]).unlink()
        self.assertEqual(self.verify()["status"], "HELD")

    def test_stream_content_change_with_original_pin_rejects_binding(self):
        (self.exchange / self.data["cases"][0]["stdout"]["path"]).write_bytes(b"different")
        self.assertEqual(self.verify()["status"], "REJECTED_INTEGRITY")

    def test_duplicate_attempt_identity_rejected_even_if_manifest_is_repinned(self):
        self.data["cases"][1]["attempt_id"] = self.data["cases"][0]["attempt_id"]
        self.assertEqual(self.verify(write_json(self.manifest, self.data))["status"], "REJECTED_INTEGRITY")

    def test_different_native_process_exit_disagrees_even_with_authentic_empty_streams(self):
        self.data["cases"][1]["exit_code"] = 2
        report = self.verify(write_json(self.manifest, self.data))
        self.assertEqual(report["status"], "DISAGREED", report)

    def test_missing_native_observation_is_held(self):
        self.data["cases"].pop()
        report = self.verify(write_json(self.manifest, self.data))
        self.assertEqual(report["status"], "HELD", report)

    def test_missing_hosted_reference_is_held(self):
        (self.exchange / self.data["cases"][1]["producer_reference"]["path"]).unlink()
        self.assertEqual(self.verify()["status"], "HELD")

    def test_changed_build_record_rejected_even_with_intact_streams(self):
        ref = json.loads((self.exchange / "obligation.json").read_bytes())["producer"]["build"]
        path = self.exchange / ref["path"]
        path.write_bytes(path.read_bytes() + b" ")
        self.assertEqual(self.verify()["status"], "REJECTED_INTEGRITY")

    def test_reference_disagreement_is_visible_despite_correct_native_exit(self):
        ref = self.data["cases"][1]["producer_reference"]
        ref["sha256"] = write_json(self.exchange / ref["path"], {"status": "REFUSED", "reason": "BOUNDS"})
        report = self.verify(write_json(self.manifest, self.data))
        self.assertEqual(report["status"], "DISAGREED", report)

    def test_different_executable_cannot_inherit_this_abi_binding(self):
        self.data["producer_executable_sha256"] = "0" * 64
        report = self.verify(write_json(self.manifest, self.data))
        self.assertEqual(report["status"], "REJECTED_INTEGRITY")


if __name__ == "__main__":
    unittest.main()
