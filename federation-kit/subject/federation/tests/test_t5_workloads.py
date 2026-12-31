"""Host-level tests for two-profile scheduling, invocation identities and passive replay."""
from pathlib import Path
import tempfile
import unittest

import lifecycle
import workloads as w


def node(name, effect="PURE_LOCAL_FIXTURE", dependencies=()):
    return {"id": name, "attempt_id": "slot-" + name, "depends_on": list(dependencies), "effect": effect}


def plan(*nodes):
    return {"plan_root": "0" * 64, "workload": w.LINK, "nodes": list(nodes), "external_holds": []}


class LocalProvider:
    def __init__(self, status="MATCHED"):
        self.status = status
        self.calls = []

    def execute(self, node, plan, out, recorded, prior):
        self.calls.append((node["id"], node["invocation_id"], recorded is not None))
        if self.status == "ERROR":
            raise ValueError("fixture provider unavailable")
        return {"id": node["id"], "attempt_id": node["attempt_id"], "status": self.status}


class HostTests(unittest.TestCase):
    def test_repeated_same_plan_gets_new_invocations_while_slots_remain_stable(self):
        p = plan(node("inspect"))
        provider = LocalProvider()
        with tempfile.TemporaryDirectory() as tmp:
            first, second = [w.run_occurrence(provider, p, Path(tmp) / name) for name in ("first", "second")]
        a, b = first["rows"][0], second["rows"][0]
        self.assertEqual(a["slot_id"], b["slot_id"])
        self.assertNotEqual(a["invocation_id"], b["invocation_id"])
        self.assertNotEqual(first["occurrence_root"], second["occurrence_root"])

    def test_a_failed_provider_has_an_invocation_but_blocked_dependents_do_not(self):
        p = plan(node("inspect"), node("consumer", dependencies=("inspect",)))
        provider = LocalProvider("ERROR")
        result = w.reconstruct(provider, p, w.start_record(p), None)
        failure, blocked = result["rows"]
        self.assertEqual(failure["status"], "PROVIDER_FAILURE")
        self.assertEqual(failure["invocation_id"], provider.calls[0][1])
        self.assertEqual(blocked["status"], "DEPENDENCY_HELD")
        self.assertIsNone(blocked["invocation_id"])
        self.assertEqual(len(provider.calls), 1)

    def test_hold_returned_by_invoked_provider_retains_invocation(self):
        p = plan(node("inspect"))
        provider = LocalProvider("HELD")
        row = w.reconstruct(provider, p, w.start_record(p), None)["rows"][0]
        self.assertEqual(row["status"], "HELD")
        self.assertEqual(row["invocation_id"], provider.calls[0][1])

    def test_held_authority_has_decision_identity_without_invocation(self):
        p = plan(node("current", "EXTERNAL_AUTHORITY"),
                 node("activate", "EXTERNAL_EFFECT", ("current",)))
        provider = LocalProvider()
        recorded = w.reconstruct(provider, p, w.start_record(p), None)
        self.assertEqual(provider.calls, [])
        current, activate = recorded["rows"]
        self.assertEqual((current["status"], activate["status"]), ("HELD", "DEPENDENCY_HELD"))
        self.assertIsNone(current["invocation_id"])
        self.assertIsNone(activate["invocation_id"])
        self.assertNotEqual(current["decision_id"], activate["decision_id"])

    def test_passive_readback_preserves_original_invocation_and_rejects_other_pin(self):
        p = plan(node("inspect"))
        provider = LocalProvider()
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "run"
            recorded = w.run_occurrence(provider, p, out)
            self.assertEqual(w.verify_occurrence(provider, p, out, recorded["occurrence_root"]), recorded)
            with self.assertRaisesRegex(ValueError, "pin"):
                w.verify_occurrence(provider, p, out, expected_root="f" * 64)
        self.assertEqual(provider.calls[0][:2], provider.calls[1][:2])
        self.assertEqual([call[2] for call in provider.calls], [False, True])

    def test_duplicate_row_does_not_satisfy_the_evidence_roster(self):
        p = plan(node("inspect"))
        start = w.start_record(p)
        row = w.reconstruct(LocalProvider(), p, start, None)["rows"][0]
        with self.assertRaisesRegex(ValueError, "roster"):
            w.reconstruct(LocalProvider(), p, start, None, [row, row])

    def test_link_profile_has_no_journal_evidence_directory(self):
        p = plan(node("inspect"))
        provider = LocalProvider()
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "run"
            record = w.run_occurrence(provider, p, out)
            (out / "SHA256SUMS").unlink()
            (out / "rehearsal").mkdir()
            (out / "rehearsal" / "working-note.txt").write_text("An unrelated working note.")
            lifecycle.seal(out)
            with self.assertRaises(ValueError):
                w.verify_occurrence(provider, p, out, expected_root=record["occurrence_root"])


if __name__ == "__main__":
    unittest.main()
