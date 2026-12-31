"""Public Turn C reference cases, including runs generated independently of the shipped traces."""

from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
import unittest


ROOT = Path(__file__).resolve().parents[1]
ABI = "cco.resource.v1"
MODELS = {"byte-ceiling.v1", "versioned-output.v1"}
STAGE = {"subject": "build-input", "stage": "frontend", "revision": "rev1", "unit": "byte", "attempt": "q1"}


def invoke(*args, payload=None):
    return subprocess.run(
        [sys.executable, "-B", str(ROOT / "cco.py"), *args],
        input=payload, cwd=ROOT, capture_output=True, check=False,
    )


def fact(kind, value, **overrides):
    item = {"kind": kind, "value": value, "source": "meter-7", "scope": dict(STAGE)}
    item.update(overrides)
    return item


def byte_step(*facts, authority="GRANTED", assumptions=()):
    return {"operation": "check_bytes", "attempt": "q1", "actor": "A", "authority": authority,
            "accepted_assumptions": list(assumptions), "facts": list(facts)}


def byte_case(*steps):
    return {"abi": ABI, "profile": "byte-ceiling.v1", "resource": {
        "id": "build-input", "stage": "frontend", "revision": "rev1", "unit": "byte", "ceiling": 80,
    }, "steps": list(steps)}


def custody_case(*steps, grant_end=30):
    return {"abi": ABI, "profile": "versioned-output.v1", "resource": {
        "id": "slot-1", "provider": "provider-1", "initial_version": "C8",
        "grants": [{"actor": actor, "from_tick": 0, "until_tick": grant_end} for actor in ("A", "B")],
    }, "steps": list(steps)}


def event(op, tick, actor="A", **values):
    return dict(op=op, tick=tick, actor=actor, **values)


def acquire(tick=0, actor="A", until=10):
    return event("acquire", tick, actor, until_tick=until)


def write(tick, actor="A", epoch=1, predecessor="C8", new="C9", attempt="write-1", ack="received"):
    return event("write", tick, actor, epoch=epoch, expected_version=predecessor,
                 new_version=new, attempt=attempt, ack=ack)


def terminal(result="COMMITTED", **changes):
    item = {"kind": "terminal-attempt-record", "provider": "provider-1", "resource": "slot-1",
            "attempt": "write-1", "actor": "A", "epoch": 1, "expected_version": "C8",
            "new_version": "C9", "result": result}
    item.update(changes)
    return item


class TurnCReference(unittest.TestCase):
    def evaluate(self, case):
        r = invoke("resource-evaluate", "-", payload=json.dumps(case).encode("utf-8"))
        self.assertEqual(0, r.returncode, r.stdout + r.stderr)
        result = json.loads(r.stdout)
        self.assertEqual(ABI, result["abi"])
        self.assertEqual(case["profile"], result["profile"])
        self.assertEqual("INFORMATION_ONLY", result["standing"])
        self.assertEqual("NONE", result["authority_effect"])
        self.assertRegex(result["case_sha256"], "^[0-9a-f]{64}$")
        self.assertRegex(result["profile_sha256"], "^[0-9a-f]{64}$")
        pin = json.loads((ROOT / "baseline/pin.json").read_text(encoding="utf-8"))
        self.assertEqual(pin["closure_sha256"], result["closure_sha256"])
        self.assertEqual(len(case["steps"]), len(result["outcomes"]))
        for index, row in enumerate(result["outcomes"]):
            self.assertEqual(index, row["step"])
            self.assertTrue(row["evidence"])
            if row["disposition"] == "HELD":
                self.assertTrue(row["missing_premise"])
        return result

    def test_all_published_cases_replay_byte_for_byte_through_both_inputs(self):
        paths = sorted((ROOT / "resources/cases").glob("*.json"))
        self.assertEqual(MODELS, {json.loads(p.read_text())["profile"] for p in paths})
        named = invoke("resource-cases")
        profiles = invoke("resource-profiles")
        self.assertEqual(0, named.returncode, named.stdout)
        self.assertEqual(0, profiles.returncode, profiles.stdout)
        self.assertEqual({p.stem for p in paths}, {r["id"] for r in json.loads(named.stdout)["cases"]})
        declarations = json.loads(profiles.stdout)["profiles"]
        self.assertEqual(MODELS, {row["profile"] for row in declarations})
        for row in declarations:
            self.assertIn("M-RES", row["projections"])
            self.assertEqual("C-GOML", row["goml"]["source_claim"])
            self.assertEqual("C-GSOL", row["gsol"]["source_claim"])
        for path in paths:
            with self.subTest(path=path.stem):
                by_name = invoke("resource-replay", path.stem)
                by_file = invoke("resource-evaluate", str(path))
                via_pipe = invoke("resource-evaluate", "-", payload=path.read_bytes())
                for result in (by_name, by_file, via_pipe):
                    self.assertEqual(0, result.returncode, result.stderr + result.stdout)
                self.assertEqual(by_name.stdout, by_file.stdout)
                self.assertEqual(by_name.stdout, via_pipe.stdout)

    def test_inclusive_byte_boundary_and_authority_as_separate_decisions(self):
        for quantity, code in [(0, "WITHIN_BYTE_LIMIT"), (79, "WITHIN_BYTE_LIMIT"),
                               (80, "WITHIN_BYTE_LIMIT"), (81, "BYTE_LIMIT_EXCEEDED")]:
            with self.subTest(quantity=quantity):
                row = self.evaluate(byte_case(byte_step(fact("OBSERVATION", quantity))))["outcomes"][0]
                self.assertEqual(code, row["code"])
                self.assertEqual("REFUSED" if quantity > 80 else "SATISFIED", row["disposition"])
        for authority, code in [("DENIED", "AUTHORITY_DENIED"), ("UNKNOWN", "AUTHORITY_UNESTABLISHED")]:
            with self.subTest(authority=authority):
                row = self.evaluate(byte_case(byte_step(fact("OBSERVATION", 60), authority=authority)))["outcomes"][0]
                self.assertEqual(code, row["code"])
                self.assertEqual("WITHIN_BYTE_LIMIT", row["byte_decision"]["code"])
        both = self.evaluate(byte_case(byte_step(fact("OBSERVATION", 81), authority="UNKNOWN")))["outcomes"][0]
        self.assertEqual(("UNKNOWN", "BYTE_LIMIT_EXCEEDED", "REFUSED"),
                         (both["authority"], both["code"], both["disposition"]))
        self.assertTrue(both["authority_missing_premise"])

    def test_declarations_commitments_and_conditional_bounds(self):
        conservative = fact("UPPER_BOUND", 80, assumptions=["batch sealed"])
        uninformative = fact("UPPER_BOUND", 81, assumptions=["batch sealed"])
        for step, expected in [
            (byte_step(fact("DECLARATION", 1)), "BYTE_USE_UNESTABLISHED"),
            (byte_step(fact("PROVIDER_COMMITMENT", 1)), "BYTE_USE_UNESTABLISHED"),
            (byte_step(conservative), "BYTE_USE_UNESTABLISHED"),
            (byte_step(conservative, assumptions=["batch sealed"]), "WITHIN_PROVEN_BOUND"),
            (byte_step(uninformative, assumptions=["batch sealed"]), "BYTE_USE_UNESTABLISHED"),
            (byte_step(conservative, fact("OBSERVATION", 81), assumptions=["batch sealed"]), "BYTE_EVIDENCE_CONFLICT"),
        ]:
            with self.subTest(expected=expected, step=step):
                row = self.evaluate(byte_case(step))["outcomes"][0]
                self.assertEqual(expected, row["code"])

    def test_byte_fact_scope_requires_all_measurement_coordinates(self):
        for key, unrelated in [("stage", "backend"), ("revision", "rev2"), ("subject", "host-memory"),
                               ("unit", "page"), ("attempt", "unrelated")]:
            with self.subTest(key=key):
                scoped = fact("OBSERVATION", 2000, scope=dict(STAGE, **{key: unrelated}))
                row = self.evaluate(byte_case(byte_step(scoped)))["outcomes"][0]
                self.assertEqual("HELD", row["disposition"])
                self.assertEqual("BYTE_USE_UNESTABLISHED", row["code"])

    def test_contention_then_stale_predecessor_then_success(self):
        case = custody_case(acquire(0, "B"), acquire(1, "A"), write(2, "B"),
                            event("release", 3, "B", epoch=1), acquire(4, "A"),
                            write(5, "A", epoch=2, new="C10", attempt="write-2"),
                            write(6, "A", epoch=2, predecessor="C9", new="C10", attempt="write-3"))
        r = self.evaluate(case)
        self.assertEqual(["ACQUIRED", "CUSTODY_CONFLICT", "WRITE_COMMITTED", "RELEASED",
                          "ACQUIRED", "STALE_PREDECESSOR", "WRITE_COMMITTED"],
                         [row["code"] for row in r["outcomes"]])
        self.assertEqual("C10", r["final_state"]["version"])
        prefix = deepcopy(case)
        prefix["steps"] = prefix["steps"][:-1]
        self.assertEqual("C9", self.evaluate(prefix)["final_state"]["version"])

    def test_epoch_and_expiry_apply_at_the_mutation_tick(self):
        case = custody_case(acquire(until=2), write(2), acquire(3, until=8),
                            write(4, epoch=1, attempt="stale"), write(5, epoch=2, attempt="current"))
        r = self.evaluate(case)
        self.assertEqual(["ACQUIRED", "CUSTODY_EXPIRED", "ACQUIRED", "STALE_EPOCH", "WRITE_COMMITTED"],
                         [row["code"] for row in r["outcomes"]])
        self.assertEqual("C9", r["final_state"]["version"])

    def test_live_grant_checked_at_write_after_an_admitted_acquire(self):
        case = custody_case(acquire(until=15), write(5), grant_end=5)
        r = self.evaluate(case)
        self.assertEqual("AUTHORITY_DENIED", r["outcomes"][-1]["code"])
        self.assertEqual("C8", r["final_state"]["version"])

    def test_uncertain_write_stays_held_until_witness_binds_to_attempt(self):
        start = [acquire(until=3), write(1, ack="lost")]
        for bad_witness in [None, terminal(provider="other"), terminal(attempt="other"), terminal(new_version="C10")]:
            with self.subTest(witness=bad_witness):
                case = custody_case(*start, event("reconcile", 7, attempt="write-1", witness=bad_witness))
                r = self.evaluate(case)
                self.assertEqual("PENDING_RECONCILIATION", r["outcomes"][1]["code"])
                self.assertEqual("HELD", r["outcomes"][2]["disposition"])
                self.assertIsNone(r["final_state"]["version"])
                self.assertEqual("C8", r["final_state"]["last_confirmed_version"])
        for recorded, final in [("COMMITTED", "C9"), ("NOT_COMMITTED", "C8")]:
            with self.subTest(recorded=recorded):
                case = custody_case(*start, event("reconcile", 7, attempt="write-1", witness=terminal(recorded)))
                r = self.evaluate(case)
                self.assertEqual("RECONCILED_" + recorded, r["outcomes"][2]["code"])
                self.assertEqual(final, r["final_state"]["version"])

    def test_lost_ack_retry_cannot_change_request_or_self_confirm_its_write(self):
        case = custody_case(acquire(), write(1, ack="lost"), write(2, ack="received"),
                            write(3, new="C10"), write(4, new="next", attempt="next"),
                            event("reconcile", 5, "B", attempt="write-1", witness=terminal()))
        r = self.evaluate(case)
        self.assertEqual(["PENDING_RECONCILIATION", "PENDING_RECONCILIATION", "ATTEMPT_ID_CONFLICT",
                          "PENDING_RECONCILIATION", "AUTHORITY_DENIED"],
                         [row["code"] for row in r["outcomes"][1:]])
        self.assertEqual("write-1", r["final_state"]["pending_attempt"])
        self.assertIsNone(r["final_state"]["version"])

    def test_repeated_attempt_does_not_mutate_after_another_write(self):
        case = custody_case(acquire(until=5), write(1),
                            write(2, predecessor="C9", new="C10", attempt="second"),
                            write(8), write(9, new="C11"))
        r = self.evaluate(case)
        self.assertEqual("SATISFIED", r["outcomes"][3]["disposition"])
        self.assertEqual("ATTEMPT_ID_CONFLICT", r["outcomes"][4]["code"])
        self.assertEqual("C10", r["final_state"]["version"])

    def test_negative_witness_settles_reconciliation_and_refuses_replayed_write(self):
        case = custody_case(acquire(until=3), write(1, ack="lost"),
                            event("reconcile", 3, attempt="write-1", witness=terminal("NOT_COMMITTED")),
                            write(10))
        r = self.evaluate(case)
        self.assertEqual("SATISFIED", r["outcomes"][2]["disposition"])
        self.assertEqual("REFUSED", r["outcomes"][3]["disposition"])
        self.assertTrue(r["outcomes"][3]["replayed"])
        self.assertEqual("C8", r["final_state"]["version"])

    def test_conflicting_terminal_records_preserve_the_dispute_and_prior_record(self):
        case = custody_case(acquire(), write(1, ack="lost"),
                            event("reconcile", 2, attempt="write-1", witness=terminal()),
                            event("reconcile", 3, attempt="write-1", witness=terminal("NOT_COMMITTED")))
        r = self.evaluate(case)
        conflict = r["outcomes"][-1]
        self.assertEqual("WITNESS_CONFLICT", conflict["code"])
        self.assertEqual("HELD", conflict["disposition"])
        for step in (2, 3):
            self.assertTrue(any(p == f"/steps/{step}" or p.startswith(f"/steps/{step}/")
                                for p in conflict["evidence"]), conflict)
        self.assertEqual("C9", r["final_state"]["version"])

    def test_pregrant_refusal_cannot_be_repurposed_after_the_grant_opens(self):
        case = custody_case(write(0), acquire(1), write(2))
        case["resource"]["grants"][0]["from_tick"] = 1
        r = self.evaluate(case)
        self.assertEqual(["AUTHORITY_DENIED", "ACQUIRED", "AUTHORITY_DENIED"],
                         [row["code"] for row in r["outcomes"]])
        self.assertTrue(r["outcomes"][2]["replayed"])
        self.assertEqual("C8", r["final_state"]["version"])

    def test_unknown_profile_and_ill_typed_trace_emit_no_outcomes(self):
        bad_values = [byte_case(byte_step(fact("OBSERVATION", False))),
                      custody_case(acquire(), write(1, epoch=True))]
        absent = byte_case(byte_step())
        del absent["steps"][0]["authority"]
        bad_values.append(absent)
        unknown = byte_case(byte_step())
        unknown["profile"] = "byte-ceiling.v99"
        bad_values.append(unknown)
        for bad in bad_values:
            with self.subTest(bad=bad):
                result = invoke("resource-evaluate", "-", payload=json.dumps(bad).encode("utf-8"))
                self.assertEqual(2, result.returncode)
                self.assertNotIn("outcomes", json.loads(result.stdout))


if __name__ == "__main__":
    unittest.main()
