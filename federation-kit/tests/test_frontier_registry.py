import json
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
REGISTRY = ROOT / "registry" / "CLAUDEWORK-SYSTEM-HEADS.json"


class FrontierRegistryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registry = json.loads(REGISTRY.read_bytes())

    def test_every_entry_has_one_typed_identity(self):
        entries = self.registry["entries"]
        self.assertEqual(self.registry["entry_count"], len(entries))
        self.assertEqual(len({row["system_id"] for row in entries}), len(entries))
        fields = {"subject_root", "tree_identity", "artifact_identity"}
        for row in entries:
            self.assertEqual(sum(field in row for field in fields), 1, row["system_id"])
            self.assertIn(row["head_kind"], self.registry["head_kind_counts"])

    def test_identity_and_locator_separation(self):
        for row in self.registry["entries"]:
            self.assertFalse(row["locator_is_identity"])
            self.assertEqual(row["authority_effect"], "NONE")
        self.assertEqual(self.registry["authority_effect"], "NONE")

    def test_backend_observation_is_not_qualification(self):
        observed = [row for row in self.registry["entries"] if "backend_profile" in row]
        self.assertGreaterEqual(len(observed), 10)
        for row in observed:
            self.assertTrue(row["backend_profile"]["observation_only"])
            self.assertNotIn("qualified", row["backend_profile"])


if __name__ == "__main__":
    unittest.main()
