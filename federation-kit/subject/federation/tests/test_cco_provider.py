"""CCO first-class provider contract and lifecycle tests."""
import copy
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

import cco_provider as provider


ROOT = Path(__file__).resolve().parents[2]


class CCOProviderTests(unittest.TestCase):
    def query_request(self):
        return {
            "schema": provider.REQUEST_SCHEMA,
            "surface": "query",
            "request": {"abi": "cco.query.v1", "op": "project",
                        "edition": "r002", "target": "M-RES"},
        }

    def test_discover_closure_and_reconstruct(self):
        discovery = provider.discover(ROOT)
        self.assertEqual(discovery["provider_id"], "CCO")
        self.assertGreater(discovery["closure"]["member_count"], 100)
        reconstruction = provider.reconstruct(ROOT)
        self.assertEqual(reconstruction["provider_id"], "CCO")
        self.assertEqual(len(reconstruction["edition_catalog"]), 2)

    def test_query_run_verify_and_compare(self):
        request = self.query_request()
        result = provider.run(ROOT, request)
        self.assertEqual(result["result"]["abi"], "cco.query.v1")
        self.assertEqual(provider.verify(ROOT, request, result)["status"], "PASS")
        self.assertEqual(provider.compare(result, copy.deepcopy(result))["status"],
                         "SAME_SEMANTIC_RESULT")

    def test_resource_profiles_and_replay(self):
        profiles = provider.run(ROOT, {"schema": provider.REQUEST_SCHEMA,
            "surface": "resource", "request": {"abi": "cco.resource.v1", "op": "profiles"}})
        self.assertEqual(len(profiles["result"]["profiles"]), 2)
        replay = provider.run(ROOT, {"schema": provider.REQUEST_SCHEMA,
            "surface": "resource", "request": {"abi": "cco.resource.v1", "op": "replay",
                                                    "case_id": "byte-observations"}})
        self.assertEqual(replay["result"]["standing"], "INFORMATION_ONLY")

    def test_receiver_profiles_and_packet_pin(self):
        profiles = provider.run(ROOT, {"schema": provider.REQUEST_SCHEMA,
            "surface": "receiver", "request": {"abi": "cco.receiver.v1", "op": "profiles"}})
        self.assertEqual(profiles["result"]["status"], "AVAILABLE")
        with TemporaryDirectory() as work:
            packet = Path(work) / "packet.zip"
            packet.write_bytes(b"not a real packet")
            request = {"schema": provider.REQUEST_SCHEMA, "surface": "receiver",
                       "request": {"abi": "cco.receiver.v1", "op": "ingest",
                                   "packet": str(packet)},
                       "expected_packet_sha256": "0" * 64}
            with self.assertRaisesRegex(ValueError, "CCO_PROVIDER_PACKET_PIN_MISMATCH"):
                provider.run(ROOT, request)

    def test_resealed_result_and_request_refuse(self):
        request = self.query_request()
        result = provider.run(ROOT, request)
        changed = copy.deepcopy(result)
        changed["result"]["edition"] = "r001"
        with self.assertRaisesRegex(ValueError, "CCO_PROVIDER_RESULT_MISMATCH"):
            provider.verify(ROOT, request, changed)
        bad = copy.deepcopy(request)
        bad["unexpected"] = True
        with self.assertRaisesRegex(ValueError, "CCO_PROVIDER_REQUEST_FIELD_UNKNOWN"):
            provider.run(ROOT, bad)

    def test_contract_keeps_realization_claims_distinct(self):
        item = provider.contract()
        realizations = item["realizations"]
        self.assertEqual(realizations["python_reference"]["status"], "IMPLEMENTED")
        self.assertEqual(realizations["native_control"]["status"],
                         "COMPATIBLE_FENCED_PYTHON_WORKER")
        self.assertEqual(realizations["c_backend"]["status"],
                         "NOT_JUSTIFIED_BY_CURRENT_ACCEPTANCE_CASE")

    def test_provider_cli_and_federation_discovery(self):
        environment = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
        cli = subprocess.run(
            [sys.executable, "provider_cli.py", "--provider", "CCO",
             "--distribution", "..", "discover"],
            cwd=ROOT / "federation", env=environment, check=True,
            capture_output=True, text=True,
        )
        discovery = json.loads(cli.stdout)
        self.assertEqual(discovery["provider_id"], "CCO")
        self.assertEqual(set(discovery["contract"]["surfaces"]),
                         {"query", "resource", "receiver"})
        bootstrap = subprocess.run(
            [sys.executable, "federation_bootstrap.py", "discover",
             "--distribution", ".."],
            cwd=ROOT / "federation", env=environment, check=True,
            capture_output=True, text=True,
        )
        public = json.loads(bootstrap.stdout)
        self.assertEqual(public["providers"]["CCO"]["provider_id"], "CCO")
        self.assertEqual(set(public["provider_registry"]["providers"]["CCO"]["surfaces"]),
                         {"query", "resource", "receiver"})


if __name__ == "__main__":
    unittest.main()
