"""The planning ABI identifies the owner of each operation and its native interface."""
import os
from pathlib import Path
import tempfile
import unittest

import provider_catalog as providers


def expanded_distribution():
    locations = [providers.HERE.parent]
    if os.environ.get("UCM02_DISTRIBUTION"):
        locations.insert(0, Path(os.environ["UCM02_DISTRIBUTION"]))
    return next((p for p in locations if (p / "constituents/CCO").is_dir()), None)


class ProviderCatalogTests(unittest.TestCase):
    def test_distinct_interfaces_and_unbound_authorities(self):
        data = providers.read_registry()
        routes = data["routes"]
        self.assertEqual(len(routes), 11)
        for operation, profile in (("cco.query", "cco.query.v1"),
                                   ("cco.resource", "cco.resource.v1"),
                                   ("cco.receiver", "cco.receiver.v1")):
            self.assertEqual(routes[operation]["native_profile"], profile)
            self.assertEqual(routes[operation]["binding_status"], "BOUND")
        for operation, first in (("journal.preference", "rsc-selection"), ("journal.graph", "graph-worker"),
                                 ("journal.learning-lineage", "thr")):
            self.assertEqual(routes[operation]["native_contract_ids"][0], first)
        for operation in ("journal.current-use", "journal.live"):
            self.assertEqual(routes[operation]["native_contract_ids"], [])
            self.assertEqual(routes[operation]["binding_status"], "UNBOUND")
            self.assertTrue(routes[operation]["required_authority"])

    def test_changed_donor_cannot_reuse_its_contract_binding(self):
        first = providers.read_registry()["contracts"]["cco"]["files"][0]["path"]
        with tempfile.TemporaryDirectory() as tmp:
            file = Path(tmp) / first
            file.parent.mkdir(parents=True)
            file.write_bytes(b'{}')
            with self.assertRaisesRegex(ValueError, "source digest mismatch"):
                providers.catalog(tmp)

    @unittest.skipUnless(expanded_distribution(), "Expanded upstream constituents are required")
    def test_public_discovery_binds_exact_source_bytes(self):
        catalog = providers.catalog(expanded_distribution())
        self.assertEqual(catalog["cco.query"]["adapter"], "cco_query")
        self.assertEqual(catalog["cco.query"]["native_profile"], "cco.query.v1")
        self.assertEqual(catalog["cco.resource"]["native_contracts"][0]["owner"], "CCO")
        self.assertEqual(catalog["cco.receiver"]["native_contracts"][0]["owner"], "CCO")
        graph = catalog["journal.graph"]
        self.assertEqual([c["owner"] for c in graph["native_contracts"]], ["MCCT", "ACLab", "CGRE"])
        for contract in graph["native_contracts"]:
            self.assertTrue(contract["source"]["archive_sha256"])
            self.assertTrue(contract["files"])
        self.assertEqual(catalog["journal.learning-lineage"]["native_contracts"][-1]["owner"],
                         "CMBA-wheel-contents")
        self.assertEqual(catalog["journal.current-use"]["native_contracts"], [])
        self.assertIn("monotonic", graph["effective_budget"]["timeout_seconds"])


if __name__ == "__main__":
    unittest.main()
