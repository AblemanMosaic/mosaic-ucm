"""Agent-facing checks against the pinned GSM and the original exchange fixtures."""

import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile


ROOT = Path(__file__).resolve().parents[1]
ABI = "cco.query.v1"
HELD = {
    "T2.permit-join": ("T2", "T2.join"),
    "T4.physical-memory": ("T4", "T4.input_bytes"),
    "T6.live-or-target": ("T6", "T6.ugk_occurrences"),
    "T6.acceptance-admission": ("T6", "T6.admission"),
}


def run_cli(*args, payload=None, root=ROOT):
    return subprocess.run(
        [sys.executable, "-B", str(root / "cco.py"), *args],
        input=payload,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
        cwd=root,
    )


def request(op, edition="r002", target=None):
    query = {"abi": ABI, "op": op, "edition": edition}
    if target is not None:
        query["target"] = target
    return json.dumps(query).encode("utf-8")


class TurnBQueries(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pin = json.loads((ROOT / "baseline/pin.json").read_text())
        cls.closure = pin["closure_sha256"]
        with zipfile.ZipFile(ROOT / "baseline" / pin["file"]) as archive:
            index = json.loads(archive.read("indexes/CURRENT_OBJECT_INDEX.json"))
            cls.models = {key for key in index if key.startswith("M-")}
            cls.goml = {
                key: json.loads(archive.read(index[key]["path"]))
                for key in ("C-GOML", "C-GOML-JULY")
            }
        cls.observations = json.loads((ROOT / "evidence/observations.json").read_text())["observations"]
        cls.sources = json.loads((ROOT / "evidence/catalog.json").read_text())["sources"]

    def success(self, *args, **kwargs):
        process = run_cli(*args, **kwargs)
        self.assertEqual(0, process.returncode, (process.stderr, process.stdout))
        response = json.loads(process.stdout)
        self.assertEqual(ABI, response["abi"])
        self.assertEqual(self.closure, response["closure_sha256"])
        return response

    def test_agent_transports_produce_identical_bytes(self):
        human = run_cli("explain", "T4.physical-memory")
        self.assertEqual(0, human.returncode, (human.stderr, human.stdout))
        digest = json.loads(human.stdout)["edition_digest"]
        machine = run_cli("request", payload=request("explain", digest, "T4.physical-memory"))
        self.assertEqual(0, machine.returncode, (machine.stderr, machine.stdout))
        self.assertEqual(human.stdout, machine.stdout)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "request.json"
            path.write_bytes(request("explain", "r002", "T4.physical-memory"))
            from_file = run_cli("request", str(path))
        self.assertEqual(0, from_file.returncode, from_file.stderr)
        self.assertEqual(machine.stdout, from_file.stdout)

    def test_discovery_covers_the_complete_pinned_model_taxonomy(self):
        result = self.success("discover")["result"]
        reported = {item["key"]: item for item in result["projections"]}
        self.assertEqual(self.models, set(reported))
        self.assertEqual(13, len(reported))
        self.assertNotEqual(reported["M-GOV"]["scope"], reported["M-RES"]["scope"])
        self.assertEqual(172, len(result["objects"]))
        claims = result["judgments"]
        self.assertEqual(12, len({item["id"] for item in claims}))
        self.assertEqual(set(HELD), {item["id"] for item in claims if item["disposition"] == "HELD"})

    def test_projection_distinguishes_defined_concepts_from_observed_cases(self):
        empty = self.success("project", "M-FLO")["result"]
        self.assertTrue(empty["objects"])
        self.assertEqual([], empty["judgments"])
        scoped = self.success("project", "M-RES")["result"]
        self.assertIn("T4.physical-memory", {item["id"] for item in scoped["judgments"]})
        for item in scoped["judgments"]:
            self.assertIn("M-RES", item["projections"])

    def test_held_cases_recover_exact_turn_a_premises_and_observations(self):
        for identifier, (case, distinguishing_observation) in HELD.items():
            with self.subTest(identifier=identifier):
                fixture = json.loads((ROOT / "fixtures" / (case + ".json")).read_text())
                answer = next(row for row in fixture["finding"]["answers"]
                              if row["disposition"] == "HELD" and distinguishing_observation in row["support"])
                judgment = self.success("explain", identifier)["result"]["judgment"]
                self.assertEqual(answer["missing_premise"], judgment["missing_premise"])
                self.assertEqual("HELD", judgment["disposition"])
                self.assertEqual("INFORMATION_ONLY", judgment["standing"])
                self.assertEqual("NONE", judgment["authority_effect"])
                support = {row["id"]: row for row in judgment["observations"]}
                self.assertEqual(set(answer["support"]), set(support))
                for obs_id, row in support.items():
                    source = self.observations[obs_id]
                    for field in ("member", "value", "pointer", "line", "start"):
                        if field in source:
                            self.assertEqual(source[field], row[field], (obs_id, field))
                    self.assertIs(type(source["value"]), type(row["value"]))
                    archive = self.sources[source["source"]]
                    self.assertEqual(archive["sha256"], row["archive_sha256"])
                    self.assertEqual(archive["members"][source["member"]], row["member_sha256"])
                    self.assertEqual(archive["revision"], row["revision"])

    def test_original_and_july_goml_are_independently_addressable(self):
        for key, obj in self.goml.items():
            with self.subTest(key=key):
                by_key = self.success("inspect", key)["result"]
                by_address = self.success("inspect", obj["address"])["result"]
                self.assertEqual(by_key, by_address)
                self.assertEqual(obj, by_key["object"])
                self.assertTrue(by_key["sources"])
        self.assertNotEqual(self.goml["C-GOML"]["provenance"], self.goml["C-GOML-JULY"]["provenance"])

    def test_revision_preserves_the_earlier_observation_and_rule(self):
        claim = "T4.frontend-refusal"
        older = self.success("explain", claim, "--edition", "r001")
        newer = self.success("explain", claim, "--edition", "r002")
        self.assertNotEqual(older["edition_digest"], newer["edition_digest"])
        old = older["result"]["judgment"]
        new = newer["result"]["judgment"]
        self.assertNotEqual(old["rule"]["sha256"], new["rule"]["sha256"])
        self.assertEqual(old["standing"], new["standing"])
        self.assertEqual(old["disposition"], new["disposition"])
        before = {row["id"] for row in old["observations"]}
        after = {row["id"]: row for row in new["observations"]}
        self.assertEqual(before | {"T4.interpreter_selected"}, set(after))
        self.assertNotIn("T4.interpreter_selected", before)
        extra = after["T4.interpreter_selected"]
        self.assertEqual("/96/interpreter_selected", extra["pointer"])
        self.assertIs(False, extra["value"])
        reopened = self.success("request", payload=request("explain", older["edition_digest"], claim))
        self.assertEqual(older, reopened)

    def test_every_judgment_exposes_the_ir_and_scopes_the_amendment(self):
        required = {
            "subject", "operation", "property", "assumptions", "obligation",
            "observations", "claim", "disposition", "rule", "case", "scope",
        }
        discovery = self.success("discover")["result"]
        for summary in discovery["judgments"]:
            identifier = summary["id"]
            with self.subTest(identifier=identifier):
                old = self.success("inspect", identifier, "--edition", "r001")["result"]
                new = self.success("inspect", identifier, "--edition", "r002")["result"]
                self.assertEqual("judgment", new["kind"])
                self.assertTrue(required.issubset(new["judgment"]))
                changed = {field for field in required if old["judgment"][field] != new["judgment"][field]}
                if identifier == "T4.frontend-refusal":
                    self.assertEqual({"rule", "observations", "obligation", "claim"}, changed)
                else:
                    self.assertEqual(set(), changed)

    def test_invalid_queries_cannot_return_positive_findings(self):
        invalid = [
            b'{"abi":"unknown","op":"discover","edition":"r002"}',
            b'{"abi":"cco.query.v1","op":"discover"}',
            b'{"abi":"cco.query.v1","op":"discover","edition":"r002","extra":true}',
            b'{}broken',
            b'{"abi":"cco.query.v1","op":"discover","edition":"r001","edition":"r002"}',
            request("discover", "unknown"),
            request("explain", target="unknown"),
            request("explain"),
            request("project", target="C-GOML"),
            request("inspect", target=self.goml["C-GOML"]["address"][:-1] + "z"),
        ]
        for payload in invalid:
            with self.subTest(payload=payload):
                process = run_cli("request", payload=payload)
                self.assertEqual(2, process.returncode)
                response = json.loads(process.stdout)
                self.assertEqual("QUERY_ERROR", response["error"]["code"])
                self.assertNotIn("result", response)

    def test_tamper_to_new_edition_does_not_break_old_edition(self):
        with tempfile.TemporaryDirectory() as folder:
            clone = Path(folder) / "workbench"
            shutil.copytree(ROOT, clone, ignore=shutil.ignore_patterns(".git", "__pycache__"))
            amended = clone / "ontology_editions/r002-amendment.json"
            contents = amended.read_bytes()
            amended.write_bytes(contents.replace(b"T4.interpreter_selected", b"T4.different_evidence"))
            self.assertNotEqual(contents, amended.read_bytes())
            self.success("explain", "T4.frontend-refusal", "--edition", "r001", root=clone)
            failed = run_cli("explain", "T4.frontend-refusal", "--edition", "r002", root=clone)
            self.assertEqual(2, failed.returncode)
            self.assertNotIn("result", json.loads(failed.stdout))


if __name__ == "__main__":
    unittest.main()
