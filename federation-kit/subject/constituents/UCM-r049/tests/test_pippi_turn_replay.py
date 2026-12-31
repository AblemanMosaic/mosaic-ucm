from __future__ import annotations

from copy import deepcopy
from pathlib import Path
import tempfile
import unittest

from uclop.canonical import canonical_bytes, root
from ucm.capabilities import invoke
from ucm.pippi_adaptive import (_build_turn_report, _r036_mediation_library,
    build_migrated_turn_report,
    build_turn_report, mediation_library, mediation_library_history,
    negotiate_host_mode, prepare_turn, replay_turn_opening, validate_turn_opening)
from ucm.pippi_global import PippiHub, build_onboarding, build_project
from ucm.pippi_portability import build_execution_context
from ucm.pippi_turn_record import build_turn_record
from ucm.pippi_turn_workflow import (build_turn_bundle, build_turn_submission,
    validate_turn_bundle)
from ucm.system import capability_registry


ROOT = Path(__file__).resolve().parents[1]
CASE = "1" * 64
HEAD = "2" * 64


class PippiTurnReplayTests(unittest.TestCase):
    def current_opening(self):
        project = build_project(project_id="turn-replay", title="Turn Replay",
            workspace=str(ROOT), github_url=None, application_command=None,
            verification_command=None, revision="r038")
        host = negotiate_host_mode(host_id="codex-local", requested_mode="EXECUTABLE_LOCAL",
            capability_ids=["ARTIFACT_EXCHANGE", "FILESYSTEM_READ", "PROCESS_EXECUTION"],
            adapter_root=None)
        context = build_execution_context(host_family="WINDOWS", shell_family="POWERSHELL",
            path_flavour="WINDOWS", filesystem_class="WINDOWS_NATIVE", case_sensitive=False,
            python_implementation="CPython", python_version="3.12.3",
            source="DECLARED_EXTERNAL_HOST", wsl_distribution=None)
        return prepare_turn(project=project, host_profile=host, sequence=1,
            previous_turn_root=None, scenario="CODING", requested_rule_ids=[],
            acceptance_case_roots=[CASE], journal_head=HEAD, execution_context=context)

    def predecessor_opening(self):
        opening = deepcopy(self.current_opening())
        library = _r036_mediation_library()
        rules = {row["rule_id"]: row for row in library["rules"]}
        opening["rule_ids"] = [rule_id for rule_id in opening["rule_ids"] if rule_id in rules]
        opening["context"] = [rules[rule_id] for rule_id in opening["rule_ids"]]
        opening["mediation_library_root"] = library["mediation_library_root"]
        opening["turn_opening_root"] = root({key: value for key, value in opening.items()
                                              if key != "turn_opening_root"})
        return opening

    def replay(self):
        old = _r036_mediation_library()
        return replay_turn_opening(opening=self.predecessor_opening(),
            predecessor_mediation_library=old,
            expected_predecessor_library_root=old["mediation_library_root"],
            expected_successor_library_root=mediation_library()["mediation_library_root"])

    def test_exact_predecessor_validates_and_history_is_append_only(self):
        opening = self.predecessor_opening()
        self.assertEqual(validate_turn_opening(opening), opening)
        history = mediation_library_history()
        self.assertEqual(history["libraries"][0], _r036_mediation_library())
        self.assertEqual(history["libraries"][-1], mediation_library())
        self.assertTrue(history["history_is_append_only"])

    def test_additive_replay_preserves_opening_and_adds_current_context(self):
        opening = self.predecessor_opening()
        before = canonical_bytes(opening)
        replay = self.replay()
        self.assertEqual(replay["status"], "PASS_ADDITIVE_SUCCESSOR_CONTEXT")
        self.assertEqual(replay["added_rule_ids"], [
            "CONSTITUTIONAL_PRACTICE_DISCIPLINE",
            "EVIDENCE_SCOPE_AND_REQUALIFICATION_DISCIPLINE",
            "PROGRAM_GRAPH_DISCIPLINE",
            "QUALIFICATION_LANE_DISCIPLINE",
            "TEMPORAL_STATE_DISCIPLINE",
            "TOOL_RESPONSE_CONTEXT_DISCIPLINE",
            "TYPED_REVIEW_DISCIPLINE",
        ])
        self.assertIn("QUALIFICATION_LANE_DISCIPLINE", replay["effective_rule_ids"])
        self.assertFalse(replay["opening_bytes_rewritten"])
        self.assertFalse(replay["operation_redispatched"])
        self.assertFalse(replay["journal_replayed"])
        self.assertEqual(canonical_bytes(opening), before)

    def test_migrated_report_requires_replay_as_evidence(self):
        opening, replay = self.predecessor_opening(), self.replay()
        with self.assertRaisesRegex(ValueError, "PIPPI_TURN_OPENING_REPLAY_REQUIRED"):
            build_turn_report(opening=opening, summary="old", changed_paths=[],
                artifact_roots=[], evidence_roots=[], unresolved_items=[],
                next_action="replay", claim_class="CONFORMANCE")
        with self.assertRaisesRegex(ValueError,
                                    "PIPPI_TURN_OPENING_REPLAY_EVIDENCE_REQUIRED"):
            build_migrated_turn_report(opening=opening, turn_opening_replay=replay,
                summary="old", changed_paths=[], artifact_roots=[], evidence_roots=[],
                unresolved_items=[], next_action="replay", claim_class="CONFORMANCE")

    def test_migrated_report_and_common_bundle_are_exact(self):
        opening, replay = self.predecessor_opening(), self.replay()
        request = {"opening": opening, "turn_opening_replay": replay,
            "summary": "Closed the historical turn without rewriting it.",
            "changed_paths": [], "artifact_roots": [],
            "evidence_roots": [replay["turn_opening_replay_root"]],
            "unresolved_items": [], "next_action": "Open a current-library turn.",
            "claim_class": "CONFORMANCE"}
        bundle = build_turn_submission(request)
        self.assertEqual(validate_turn_bundle(bundle), bundle)
        self.assertEqual(bundle["report"]["schema"],
                         "mosaic.ucm.pippi-migrated-turn-report.v0.1")
        self.assertTrue(bundle["report"]["predecessor_opening_preserved"])

    def test_public_abi_exposes_history_replay_and_migrated_report(self):
        registry = capability_registry()
        names = {row["name"] for row in registry["surfaces"]}
        required = {"DISCOVER_PIPPI_MEDIATION_LIBRARY_HISTORY",
                    "REPLAY_PIPPI_TURN_OPENING", "BUILD_PIPPI_MIGRATED_TURN_REPORT"}
        self.assertTrue(required <= names)
        profile = {"schema": "mosaic.ucm.product-profile-selection.v0.1",
                   "profile_id": "AUTHORING", "capability_registry_root": registry["root"]}
        response = invoke({"schema": "mosaic.ucm.request.v0.2",
            "surface": "DISCOVER_PIPPI_MEDIATION_LIBRARY_HISTORY", "payload": {},
            "request_id": "turn-replay:history", "profile_selection": profile})
        self.assertEqual(response["result"], mediation_library_history())

    def test_hub_preserves_legacy_custody_but_requires_replay_for_new_submission(self):
        opening = self.predecessor_opening()
        legacy_report = _build_turn_report(opening=opening, summary="Frozen legacy report.",
            changed_paths=[], artifact_roots=[], evidence_roots=[], unresolved_items=[],
            next_action="Migrate the next report.", claim_class="CONFORMANCE",
            require_current_library=False)
        legacy_record = build_turn_record(opening=opening, report=legacy_report,
            claims=[], evidence=[], coverage=[], objectives=[], acceptance_dispositions=[],
            native_turn_roots=[])
        legacy_bundle = build_turn_bundle(opening=opening, report=legacy_report,
                                          turn_record=legacy_record)
        self.assertEqual(validate_turn_bundle(legacy_bundle), legacy_bundle)
        with tempfile.TemporaryDirectory(prefix="ucm-r038-turn-replay-", dir=ROOT.parent) as td:
            hub = PippiHub(Path(td) / "hub")
            hub.initialize(build_onboarding(governor_label="test", mosaic_id=None,
                dkn_public_key=None, github_account=None, github_credential_reference=None))
            hub.add_project(build_project(project_id="turn-replay", title="Turn Replay",
                workspace=str(ROOT), github_url=None, application_command=None,
                verification_command=None, revision="r038"))
            with hub._lock():
                hub._store_project_record_locked(project_id="turn-replay",
                    record_kind="turn-record", record=legacy_bundle,
                    root_field="turn_bundle_root", event_type="TURN_RECORD_SUBMITTED")
            target = deepcopy(opening)
            target["acceptance_case_roots"] = ["3" * 64]
            target["turn_opening_root"] = root({key: value for key, value in target.items()
                                                if key != "turn_opening_root"})
            old = _r036_mediation_library()
            replay = replay_turn_opening(opening=target, predecessor_mediation_library=old,
                expected_predecessor_library_root=old["mediation_library_root"],
                expected_successor_library_root=mediation_library()["mediation_library_root"])
            request = {"opening": target, "turn_opening_replay": replay,
                "summary": "Migrated report.", "changed_paths": [], "artifact_roots": [],
                "evidence_roots": [replay["turn_opening_replay_root"]],
                "unresolved_items": [], "next_action": "Open a current turn.",
                "claim_class": "CONFORMANCE"}
            migrated = build_turn_submission(request)
            self.assertEqual(hub.store_turn_bundle_atomic(migrated)["record"], migrated)
            target_legacy_report = _build_turn_report(opening=target,
                summary="New legacy report.", changed_paths=[], artifact_roots=[],
                evidence_roots=[], unresolved_items=[], next_action="Not admissible.",
                claim_class="CONFORMANCE", require_current_library=False)
            target_legacy_record = build_turn_record(opening=target, report=target_legacy_report,
                claims=[], evidence=[], coverage=[], objectives=[], acceptance_dispositions=[],
                native_turn_roots=[])
            target_legacy_bundle = build_turn_bundle(opening=target,
                report=target_legacy_report, turn_record=target_legacy_record,
                supersedes_turn_bundle_root=migrated["turn_bundle_root"])
            with self.assertRaisesRegex(ValueError, "PIPPI_TURN_OPENING_REPLAY_REQUIRED"):
                hub.store_turn_bundle_atomic(target_legacy_bundle)

    def test_documentation_and_skill_name_the_replay_boundary(self):
        guide = (ROOT / "docs/PIPPI-TURN-MIGRATION.md").read_text(encoding="utf-8")
        skill = (ROOT / "skill/ucm-pippi-mediated-agent/SKILL.md").read_text(encoding="utf-8")
        for term in ("turn-opening-replay", "predecessor", "never rewrites"):
            self.assertIn(term, guide)
        self.assertIn("PIPPI_TURN_OPENING_REPLAY_REQUIRED", skill)
        self.assertIn("$ucm-workflow-crystallization", skill)


if __name__ == "__main__":
    unittest.main()
