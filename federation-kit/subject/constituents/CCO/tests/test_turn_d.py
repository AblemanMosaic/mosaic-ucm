"""Acceptance cases for the versioned compiler evidence receiver, using ordinary archival data."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from zipfile import ZipFile


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

ABI = "cco.receiver.v1"
CATALOG = json.loads((ROOT / "evidence/catalog.json").read_text())["sources"]
NATIVE_DIR = os.environ.get("CCO_COMPILER_PACKETS")
HELD = {"T2.permit-join", "T4.physical-memory", "T6.live-or-target", "T6.acceptance-admission"}


def invoke(*args, payload=None, expected=0, cli_root=ROOT):
    proc = subprocess.run(
        [sys.executable, "-B", str(cli_root / "cco.py"), *map(str, args)],
        input=json.dumps(payload).encode() if payload is not None else None,
        capture_output=True, check=False,
    )
    if proc.returncode != expected:
        raise AssertionError((proc.returncode, proc.stdout[:800], proc.stderr[:800]))
    return proc.stdout


def decoded(*args, **kwargs):
    return json.loads(invoke(*args, **kwargs))


def at_pointer(value, selector):
    if selector:
        for token in selector[1:].split("/"):
            key = token.replace("~1", "/").replace("~0", "~")
            value = value[int(key)] if isinstance(value, list) else value[key]
    return value


def native_value(archive, obs):
    raw = archive.read(obs["member"])
    if hashlib.sha256(raw).hexdigest() != obs["member_sha256"]:
        raise AssertionError("Member digest mismatch at " + obs["member"])
    if "pointer" in obs:
        return at_pointer(json.loads(raw), obs["pointer"])
    line = raw.decode().splitlines()[obs["line"] - 1]
    return line[obs["start"]:obs["start"] + len(obs["value"])]


def write_identity_packet(path, schema, revision):
    with ZipFile(path, "w") as archive:
        archive.writestr("summary.json", json.dumps({"schema": schema}))
        archive.writestr("REVIEW-HANDOFF.md", f"Source commit: `{revision}`\n")


class ReceiverWithoutOriginals(unittest.TestCase):
    def test_unavailable_is_an_explicit_source_result(self):
        with tempfile.TemporaryDirectory() as directory:
            missing = Path(directory) / "missing.zip"
            receipt = decoded("ingest", missing, expected=2)
        self.assertEqual("SOURCE_UNAVAILABLE", receipt["status"])
        self.assertFalse(receipt["judgments"])
        self.assertEqual("NONE", receipt["authority_effect"])

    def test_truncated_known_packet_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            damaged = Path(directory) / CATALOG["T4"]["archive"]
            damaged.write_bytes(b"archival transfer incomplete")
            receipt = decoded("ingest", damaged, expected=2)
        self.assertEqual("REJECTED_SOURCE_INTEGRITY", receipt["status"])
        self.assertFalse(receipt["judgments"])

    def test_unsupported_revision_holds_but_known_identity_mismatch_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "candidate.zip"
            write_identity_packet(path, "mcct.maturity6r3.summary.v1", "e" * 40)
            held = decoded("ingest", path)
            self.assertEqual("HELD_UNSUPPORTED_REVISION", held["status"])
            self.assertTrue(held["missing_premise"])
            self.assertFalse(held["observations"])
            self.assertFalse(held["judgments"])
            write_identity_packet(path, "mcct.maturity6r2.summary.v1", CATALOG["T6"]["revision"])
            rejected = decoded("ingest", path, expected=2)
            self.assertEqual("REJECTED_SOURCE_INTEGRITY", rejected["status"])
            self.assertFalse(rejected["observations"])

    def test_invalid_machine_request_does_not_emit_a_finding(self):
        for request in [
            {"abi": ABI, "op": "ingest"},
            {"abi": ABI, "op": "ingest", "packet": 2},
            {"abi": ABI, "op": "trace", "packet": "packet.zip"},
            {"abi": ABI, "op": "ingest", "packet": "packet.zip", "profile": "unexpected"},
        ]:
            with self.subTest(request=request):
                response = decoded("request", "-", payload=request, expected=2)
                self.assertEqual(ABI, response["abi"])
                self.assertIn("error", response)
                self.assertNotIn("judgments", response)

    def test_published_t4_readback_traces_in_both_directions(self):
        from receiver_views import explain, trace
        receipt = json.loads((ROOT / "receiver/examples/t4-r002-ingest.json").read_text())
        result = explain(receipt, "T4.physical-memory")["result"]
        self.assertEqual("HELD", result["judgment"]["disposition"])
        self.assertIn("memory pressure", result["judgment"]["missing_premise"])
        bytes_obs = result["observations"]["T4.input_bytes"]
        self.assertEqual(621214, bytes_obs["value"])
        self.assertEqual("/96/input/bytes", bytes_obs["pointer"])
        reverse = trace(receipt, bytes_obs["member"], bytes_obs["pointer"])["result"]
        self.assertIn("T4.physical-memory", reverse["judgment_ids"])
        self.assertIn("T4.frontend-refusal", reverse["judgment_ids"])
        self.assertEqual(reverse, trace(receipt, "T4.input_bytes")["result"])
        text_obs = receipt["observations"]["T4.ceiling_text"]
        by_range = trace(receipt, text_obs["member"], "line:23:515")["result"]
        self.assertEqual(text_obs, by_range["observations"]["T4.ceiling_text"])

    def test_investigation_export_retains_exact_archival_provenance(self):
        from receiver_views import export
        receipt = json.loads((ROOT / "receiver/examples/t4-r002-ingest.json").read_text())
        envelope = export(receipt, "receipt-investigation.v1")
        result = envelope["result"]
        self.assertEqual("INFORMATION_ONLY", envelope["standing"])
        self.assertEqual("NONE", envelope["authority_effect"])
        self.assertEqual(CATALOG["T4"]["sha256"], envelope["packet"]["sha256"])
        self.assertEqual("receipt-investigation.v1", result["profile"])
        self.assertEqual(set(receipt["judgments"]), set(result["findings"]))
        for jid, row in result["findings"].items():
            self.assertEqual(receipt["judgments"][jid]["disposition"], row["disposition"])
            self.assertEqual(receipt["judgments"][jid]["missing_premise"], row["missing_premise"])
            for key in row["observation_ids"]:
                self.assertEqual(receipt["observations"][key], result["observations"][key])
        self.assertEqual(receipt["identity_roots"], result["identity_roots"])


@unittest.skipUnless(NATIVE_DIR, "Set CCO_COMPILER_PACKETS to the original compiler ZIP directory.")
class ReceiverOriginalArchives(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.originals = Path(NATIVE_DIR)
        cls.paths = {key: cls.originals / src["archive"] for key, src in CATALOG.items()}
        cls.receipts = {key: decoded("ingest", path) for key, path in cls.paths.items()}

    def test_all_archival_conclusions_and_premises_match_the_reviewed_rules(self):
        from cco_editions import load_edition
        pinned = load_edition(ROOT, "r002")["judgments"]
        actual = {}
        for key, receipt in self.receipts.items():
            self.assertEqual("INGESTED", receipt["status"])
            self.assertEqual(CATALOG[key]["sha256"], receipt["packet"]["sha256"])
            self.assertEqual(CATALOG[key]["revision"], receipt["packet"]["revision"])
            self.assertTrue(receipt["reproduction"])
            self.assertIsNone(receipt["missing_premise"])
            self.assertTrue(set(actual).isdisjoint(receipt["judgments"]))
            actual.update(receipt["judgments"])
        self.assertEqual(set(pinned), set(actual))
        self.assertEqual(12, len(actual))
        self.assertEqual(HELD, {k for k, v in actual.items() if v["disposition"] == "HELD"})
        for jid, row in actual.items():
            for field in ["scope", "question", "claim", "disposition", "missing_premise", "authority_effect"]:
                self.assertEqual(pinned[jid][field], row[field], (jid, field))
            self.assertEqual(pinned[jid]["rule"]["sha256"], row["rule"]["sha256"])

    def test_every_observation_is_typed_and_recoverable_from_original_bytes(self):
        seen = set()
        expected_status = {"T2": "PASS_RECORDED_CANDIDATE_SHADOW", "T4": "PASS_BOUNDED", "T6": "PASS_BOUNDED"}
        for case, receipt in self.receipts.items():
            with ZipFile(self.paths[case]) as archive:
                for oid, obs in receipt["observations"].items():
                    val = native_value(archive, obs)
                    self.assertIs(type(val), type(obs["value"]), oid)
                    self.assertEqual(val, obs["value"], oid)
                    seen.add(oid)
            self.assertEqual(expected_status[case], receipt["observations"][case + ".status"]["value"])
        canonical = json.loads((ROOT / "evidence/observations.json").read_text())["observations"]
        self.assertTrue(set(canonical).union({"T4.interpreter_selected"}).issubset(seen))
        self.assertIs(False, self.receipts["T4"]["observations"]["T4.interpreter_selected"]["value"])
        self.assertEqual("INPUT_REFUSED", self.receipts["T4"]["observations"]["T4.expected"]["value"]["status"])

    def test_original_identity_roles_are_independently_bound(self):
        for case in ("T4", "T6"):
            roots = self.receipts[case]["identity_roots"]
            with ZipFile(self.paths[case]) as archive:
                observed = []
                for role in ("subject_root", "correspondence_root", "occurrence_root"):
                    row = roots[role]
                    self.assertEqual("/" + role, row["pointer"])
                    self.assertEqual(native_value(archive, row), row["value"])
                    observed.append(row["value"])
                self.assertEqual(3, len(set(observed)))

    def test_true_unsupported_packet_is_separate_from_a_valid_evidence_hold(self):
        path = self.originals / "MCCT-MATURITY-T6-R001-EVIDENCE.zip"
        held = decoded("ingest", path)
        self.assertEqual("HELD_UNSUPPORTED_REVISION", held["status"])
        self.assertEqual("mcct.maturity6r1.summary.v1", held["packet"]["schema"])
        self.assertEqual("87b7c76b9ca55253c067533895267f754fe93dfe", held["packet"]["revision"])
        self.assertTrue(held["missing_premise"])
        self.assertFalse(held["judgments"])
        self.assertEqual("HELD", self.receipts["T6"]["judgments"]["T6.live-or-target"]["disposition"])

    def test_local_edition_failure_is_not_attributed_to_a_verified_packet(self):
        with tempfile.TemporaryDirectory() as directory:
            checkout = Path(directory) / "copy"
            shutil.copytree(ROOT, checkout, ignore=shutil.ignore_patterns(".git", "__pycache__"))
            # An incomplete workbench checkout, paired with an intact producer packet.
            (checkout / "ontology_editions/judgments-v1.json").unlink()
            response = decoded("ingest", self.paths["T4"].resolve(), expected=2, cli_root=checkout)
        self.assertEqual("RECEIVER_ERROR", response["error"]["code"])
        self.assertNotIn("judgments", response)
        self.assertNotEqual("REJECTED_SOURCE_INTEGRITY", response.get("status"))

    def test_relocated_same_bytes_replay_and_changed_known_source_is_rejected(self):
        original = self.paths["T6"]
        with tempfile.TemporaryDirectory() as directory:
            copy = Path(directory) / "relocated-evidence.zip"
            shutil.copyfile(original, copy)
            self.assertEqual(self.receipts["T6"], decoded("ingest", copy))
            # A valid ZIP with an amended ordinary archive comment retains every native member.
            with ZipFile(copy, "a") as archive:
                archive.comment = b"review copy"
            failed = decoded("ingest", copy, expected=2)
            self.assertEqual("REJECTED_SOURCE_INTEGRITY", failed["status"])
            self.assertFalse(failed["judgments"])

    def test_machine_and_cli_explanations_traces_and_exports_are_identical(self):
        packet = self.paths["T4"]
        commands = [(("ingest", packet), {"op": "ingest"}),
                    (("receiver-explain", packet, "T4.physical-memory"), {"op": "explain", "target": "T4.physical-memory"}),
                    (("receiver-trace", packet, "T4.ceiling_text"), {"op": "trace", "target": "T4.ceiling_text"}),
                    (("receiver-export", packet, "--profile", "receipt-investigation.v1"), {"op": "export", "profile": "receipt-investigation.v1"})]
        obs = self.receipts["T4"]["observations"]["T4.input_bytes"]
        commands.append((("receiver-trace", packet, obs["member"], "--coordinate", obs["pointer"]),
                         {"op": "trace", "target": obs["member"], "coordinate": obs["pointer"]}))
        for args, query in commands:
            with self.subTest(op=query):
                request = dict(query, abi=ABI, packet=str(packet), edition="r002")
                self.assertEqual(invoke(*args), invoke("request", "-", payload=request))

    def test_native_case_roundtrip_does_not_conflate_case_and_campaign(self):
        packet = self.paths["T6"]
        trace = decoded("receiver-trace", packet, "control/rewrite-policy")["result"]
        exact = decoded("receiver-trace", packet, "cases.json", "--coordinate", "/1236")["result"]
        self.assertEqual(trace, exact)
        self.assertEqual("NATIVE_CASE", trace["selection"])
        self.assertEqual(["T6.control-refusal"], trace["judgment_ids"])
        result = decoded("receiver-explain", packet, "T6.control-refusal")["result"]
        self.assertIn("control/rewrite-policy", result["native_cases"])
        observation = decoded("receiver-trace", packet, "cases.json", "--coordinate", "/1236/id")["result"]
        self.assertEqual("OBSERVATION", observation["selection"])
        self.assertEqual("control/rewrite-policy", observation["observations"]["T6.case_id"]["value"])

    def test_native_replay_preserves_older_reading_and_offline_readback(self):
        old = decoded("ingest", self.paths["T4"], "--edition", "r001")
        new = self.receipts["T4"]
        self.assertEqual(new, json.loads((ROOT / "receiver/examples/t4-r002-ingest.json").read_text()))
        self.assertEqual(old["packet"], new["packet"])
        self.assertNotEqual(old["edition_digest"], new["edition_digest"])
        self.assertNotIn("T4.interpreter_selected", old["observations"])
        self.assertIs(False, new["observations"]["T4.interpreter_selected"]["value"])
        self.assertNotEqual(old["judgments"]["T4.frontend-refusal"]["rule"]["sha256"],
                            new["judgments"]["T4.frontend-refusal"]["rule"]["sha256"])


if __name__ == "__main__":
    unittest.main()
