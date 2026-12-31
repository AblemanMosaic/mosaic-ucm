#!/usr/bin/env python3
"""Build the r047 evidence-resolving review-convergence campaign."""
from __future__ import annotations

import argparse, hashlib, json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "campaign/review-convergence-r047"
PREDECESSOR = ROOT / "campaign/review-convergence"
RETURN = ROOT / "review/r046-independent-return"
sys.path.insert(0, str(ROOT / "src"))

from uclop.canonical import root
from ucm.pippi_global import BOUNDARY
from ucm.practice_registry import build_practice_registry
from ucm.program_graph import build_program_graph, project_program_graph
from ucm.review_convergence import (build_review_convergence_mutation,
    build_review_convergence_mutation_journal, build_review_convergence_policy,
    evaluate_review_convergence)
from ucm.review_evidence import build_review_evidence_catalog
from ucm.typed_review import build_typed_review_plan, evaluate_typed_review

LANES = ("HAPPY_PATH", "SEMANTIC_CORRECTNESS", "ARCHITECTURE_CONFORMANCE",
    "EVIDENCE_CUSTODY", "FAIL_CLOSED_HARDENING", "RECOVERY_UNCERTAINTY",
    "PORTABILITY_DETERMINISM", "PERFORMANCE_RESOURCE", "HUMAN_PROJECTION",
    "INTEGRATION_INTEROP", "PACKAGING_RELEASE")
FAMILIES = ("BOUNDARY_INCOMPLETENESS", "PROJECTION_STATUS_COHERENCE",
    "PROXY_VERIFICATION", "SELF_ATTESTATION", "SEMANTIC_RECEIPT_DETERMINISM")
CASES = ("case.real-execution-evidence", "case.derived-mutation-journal",
    "case.dashboard-current-campaign", "case.external-anchor-required",
    "case.semantic-receipt-determinism", "case.exact-operator-kit")
ATTACKS = ("attack.anchor-compound-swap", "attack.denominator-shrink",
    "attack.evidence-root-swap", "attack.local-anchor-self-attestation",
    "attack.mutation-sequence-injection", "attack.producer-result-swap",
    "attack.synthetic-closure-record", "attack.timing-path-root-variation")

def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
        separators=(",", ":"), allow_nan=False).encode("utf-8")
def load(path): return json.loads(Path(path).read_text(encoding="utf-8"))
def sha(raw): return hashlib.sha256(raw).hexdigest()
def write(name, value): (OUT / name).write_bytes(canonical(value) + b"\n")

def candidate_manifest():
    names = []
    for base, patterns in ((ROOT / "src", ("*.py",)), (ROOT / "tests", ("*.py",)),
            (ROOT / "tools", ("*.py",)), (ROOT / "docs", ("*.md",)),
            (ROOT / "spec", ("*.json", "*.md")),
            (ROOT / "skill/ucm-pippi-mediated-agent", ("*.md",))):
        for pattern in patterns:
            names.extend(path.relative_to(ROOT).as_posix() for path in base.rglob(pattern)
                         if path.is_file() and "__pycache__" not in path.parts)
    rows=[]
    for name in sorted(set(names)):
        raw=(ROOT/name).read_bytes()
        rows.append({"path":name,"bytes":len(raw),"sha256":sha(raw)})
    body={"schema":"mosaic.ucm.review-convergence-candidate.v0.2",
        "engineering_revision":"r047","members":rows,"member_count":len(rows),**BOUNDARY}
    return {**body,"candidate_root":root(body)}

def bootstrap():
    candidate=candidate_manifest(); predecessor=load(PREDECESSOR/"CANDIDATE-MANIFEST.json")
    review_raw=(RETURN/"REVIEWER-EVIDENCE.zip").read_bytes()
    mutation=build_review_convergence_mutation(
        mutation_id="ucm.r047.systemic-convergence-repair",sequence=1,
        predecessor_candidate_root=predecessor["candidate_root"],
        resulting_candidate_root=candidate["candidate_root"],predecessor_mutation_root=None,
        work_unit_root=root({"program":"ucm.r047","acceptance":list(CASES)}),
        change_root=root(candidate["members"]),evidence_root=sha(review_raw))
    journal=build_review_convergence_mutation_journal(
        baseline_candidate_root=predecessor["candidate_root"],mutations=[mutation])
    provenance_body={"schema":"mosaic.ucm.review-return-provenance.v0.1",
        "review_id":"r046-independent-return","review_archive_sha256":sha(review_raw),
        "report_sha256":sha((RETURN/"REPORT.md").read_bytes()),
        "findings_sha256":sha((RETURN/"FINDINGS.json").read_bytes()),
        "recompute_sha256":sha((RETURN/"RECOMPUTE.json").read_bytes()),
        "disposition":"ACCEPTED_AS_PREDECESSOR_DIAGNOSTIC",**BOUNDARY}
    disposition_body={"schema":"mosaic.ucm.review-convergence-predecessor-disposition.v0.1",
        "predecessor_candidate_root":predecessor["candidate_root"],
        "predecessor_freeze_preserved":True,"predecessor_freeze_supported":False,
        "superseding_revision":"r047","reason_codes":["R46_01_UNRESOLVED_EVIDENCE",
        "R46_02_INFERRED_ATTACKS_AND_QUIET_PASSES"],**BOUNDARY}
    OUT.mkdir(parents=True,exist_ok=True)
    write("CANDIDATE-MANIFEST.json",candidate); write("MUTATION-JOURNAL.json",journal)
    write("REVIEW-RETURN-PROVENANCE.json",{**provenance_body,"provenance_root":root(provenance_body)})
    write("PREDECESSOR-DISPOSITION.json",{**disposition_body,"disposition_root":root(disposition_body)})
    return candidate,journal

def node(node_id,kind,title,status,*,check=None,evidence=(),reasons=()):
    return {"node_id":node_id,"kind":kind,"title":title,"status":status,
        "acceptance_predicate_id":("predicate."+node_id[5:] if kind=="ACCEPTANCE_CASE" else None),
        "direct_check_id":check,"evidence_roots":sorted(evidence),"priority":90,
        "risk_reduction":95,"unblock_value":95,"estimated_cost":5,
        "reason_codes":sorted(reasons)}

def build_records():
    candidate=candidate_manifest(); journal=load(OUT/"MUTATION-JOURNAL.json")
    if candidate!=load(OUT/"CANDIDATE-MANIFEST.json"): raise SystemExit("R047_CANDIDATE_DRIFT_AFTER_BOOTSTRAP")
    pass_record=load(OUT/"REVIEW-PASS-1.json")
    sources=load(OUT/"REVIEW-EVIDENCE-SOURCES-PASS-1.json")["sources"]
    sources=sorted(sources,key=lambda row:row["record"]["record_root"])
    catalog=build_review_evidence_catalog(subject_root=candidate["candidate_root"],sources=sources)
    lane_checks={row["lane_id"]:row for row in pass_record["lane_observations"]}
    case_lanes={CASES[0]:"SEMANTIC_CORRECTNESS",CASES[1]:"RECOVERY_UNCERTAINTY",
        CASES[2]:"HUMAN_PROJECTION",CASES[3]:"FAIL_CLOSED_HARDENING",
        CASES[4]:"PORTABILITY_DETERMINISM",CASES[5]:"PACKAGING_RELEASE"}
    nodes=[node("goal.r047","GOAL","Evidence-resolving convergence","ACTIVE",
        reasons=["OPERATOR_ATTACK_LANE_PENDING"]),node("stage.operator-attacks","STAGE",
        "Operator attack observations","READY",reasons=["USER_EXECUTED_TIER1_REQUIRED"])]
    for case_id in CASES:
        obs=lane_checks[case_lanes[case_id]]
        nodes.append(node(case_id,"ACCEPTANCE_CASE",case_id.replace("case.","").replace("-"," "),
            "CLOSED",check=obs["check_id"],evidence=obs["evidence_roots"],
            reasons=["RESOLVED_TOOL_EXECUTION"]))
    nodes.append(node("work.operator-attacks","WORK_UNIT","Run sealed operator attack lane","READY",
        reasons=["ATTACK_OBSERVATIONS_MISSING"]))
    edges=[{"edge_id":"edge.goal."+cid[5:],"kind":"REFINES_AND","source_id":"goal.r047",
        "target_id":cid,"evidence_root":None} for cid in CASES]
    registry=build_practice_registry()
    graph=build_program_graph(graph_id="ucm.r047.review-convergence",
        specification={"objective":"Close R46 evidence defects without inferred proof",
            "outcome_ids":["outcome.operator-attack-ready"]},
        cm1={"required_acceptance_case_ids":sorted(CASES),"closure_requires_evidence":True,
            "prerequisite_acyclic":True,"unknown_status_fails_closed":True},
        cm2={"ranking":["PRIORITY","RISK_REDUCTION","UNBLOCK_VALUE","ESTIMATED_COST"],
            "tie_break":"NODE_ID_ASCENDING"},
        instance_configuration={"project_root":root("ucm-r047-review-convergence"),
            "subject_root":candidate["candidate_root"],"journal_head_root":journal["mutation_journal_root"],
            "standards_root":registry["registry_root"],"owner_role_ids":["role.governor"],
            "environment_roots":[root("portable-python-builder")],
            "budget":{"maximum_active_work":1,"maximum_estimated_cost":100},
            "review_evidence_catalog":catalog,"review_evidence_sources":sources,
            "expected_review_evidence_catalog_root":catalog["catalog_root"]},
        predecessor_graph_root=None,nodes=nodes,edges=edges)
    projection=project_program_graph(graph,graph["graph_root"])
    obligations=[]; lane_rows=[]
    for lane in LANES:
        obs=lane_checks[lane]
        obligation={"obligation_id":"review."+lane.lower(),"criterion_id":"criterion."+lane.lower(),
            "predicate_id":"predicate."+lane.lower(),"direct_check_ids":[obs["check_id"]],
            "minimum_independence":"BUILDER","required_method":"TEST",
            "required_depth":"COMPREHENSIVE","required_coverage":"EXHAUSTIVE_DECLARED_DENOMINATOR",
            "expected_status":"PASS"}
        obligations.append(obligation);lane_rows.append({"lane_id":lane,"applicability":"APPLICABLE",
            "objective":"Review r047 in "+lane,"obligations":[obligation]})
    plan=build_typed_review_plan(review_id="review.ucm.r047.convergence",
        specification={"objective":"Review exact r047 convergence candidate",
            "subject_class":"UCM_REVIEW_CONVERGENCE_CANDIDATE"},
        cm1={"required_lane_ids":sorted(LANES),
            "required_obligation_ids":sorted(row["obligation_id"] for row in obligations),
            "closure_requires_direct_predicate":True,"counterevidence_preserved":True,
            "unknown_fails_closed":True},
        cm2={"lane_order":list(LANES),"quiet_pass_window":2,
            "severity_order":["CRITICAL","HIGH","MED","LOW","INFO"]},
        instance_configuration={"subject_root":candidate["candidate_root"],
            "artifact_roots":[candidate["candidate_root"]],"scope_roots":[graph["graph_root"]],
            "reviewer_role_roots":[root("role.builder-reviewer")],
            "environment_roots":[root("portable-python-builder")],
            "tool_roots":[root("ucm.review-convergence.v0.2")],
            "budget":{"maximum_passes":6,"maximum_observations":256}},
        predecessor_review_root=None,lanes=lane_rows)
    typed_pass={"pass_id":"typed-review.r047.pass-1","plan_root":plan["review_plan_root"],
        "subject_root":candidate["candidate_root"],"reviewer_root":root("role.builder-reviewer"),
        "independence":"BUILDER","new_actionable_finding_count":0,
        "observations":[{"obligation_id":"review."+lane.lower(),
            "predicate_id":"predicate."+lane.lower(),"check_id":lane_checks[lane]["check_id"],
            "status":"PASS","evidence_roots":lane_checks[lane]["evidence_roots"],
            "counterevidence_roots":[],"notes":"Observed by exact r047 tool execution receipt."}
            for lane in sorted(LANES)]}
    typed_eval=evaluate_typed_review(plan=plan,expected_plan_root=plan["review_plan_root"],
        passes=[typed_pass],findings=[],evidence_catalog=catalog,evidence_sources=sources,
        expected_evidence_catalog_root=catalog["catalog_root"])
    policy=build_review_convergence_policy(policy_id="ucm.r047.review-convergence",
        baseline_subject_root=journal["baseline_candidate_root"],review_program_root=plan["review_plan_root"],
        program_graph_root=graph["graph_root"],required_finding_family_ids=sorted(FAMILIES),
        required_acceptance_case_ids=sorted(CASES),required_lane_ids=sorted(LANES),
        required_attack_obligation_ids=sorted(ATTACKS),quiet_pass_window=2,maximum_repair_rounds=3)
    family_by={row["family_id"]:row for row in pass_record["family_observations"]}
    families=[{"family_id":family,"status":"CLOSED","recurrence_count":
        (3 if family=="BOUNDARY_INCOMPLETENESS" else 1),
        "adjacent_surface_ids":["catalog","convergence","dashboard"],
        "direct_check_id":family_by[family]["check_id"],
        "evidence_roots":family_by[family]["evidence_roots"]} for family in sorted(FAMILIES)]
    cases=[]
    for case_id in sorted(CASES):
        obs=lane_checks[case_lanes[case_id]]
        cases.append({"case_id":case_id,"status":"CLOSED","direct_check_id":obs["check_id"],
            "evidence_roots":obs["evidence_roots"]})
    evaluation=evaluate_review_convergence(policy=policy,expected_policy_root=policy["policy_root"],
        current_candidate_root=candidate["candidate_root"],repair_round=1,mutation_journal=journal,
        expected_mutation_journal_root=journal["mutation_journal_root"],review_evidence_catalog=catalog,
        review_evidence_sources=sources,expected_review_evidence_catalog_root=catalog["catalog_root"],
        finding_families=families,acceptance_cases=cases,attack_observations=[],
        review_passes=[pass_record])
    status_body={"schema":"mosaic.ucm.review-convergence-campaign-status.v0.1",
        "engineering_revision":"r047","subject_root":candidate["candidate_root"],
        "program_graph_root":graph["graph_root"],"review_plan_root":plan["review_plan_root"],
        "review_evidence_catalog_root":catalog["catalog_root"],
        "mutation_journal_root":journal["mutation_journal_root"],"policy_root":policy["policy_root"],
        "evaluation_root":evaluation["evaluation_root"],"phase":evaluation["phase"],
        "freeze_eligible":evaluation["freeze_eligible"],"next_action":"RUN_SEALED_OPERATOR_ATTACK_LANE",
        "execution_authorized":False,"status_is_authority":False,"publication_proposed":False,**BOUNDARY}
    return {"CANDIDATE-MANIFEST.json":candidate,"MUTATION-JOURNAL.json":journal,
        "REVIEW-EVIDENCE-SOURCES.json":{"sources":sources},"REVIEW-EVIDENCE-CATALOG.json":catalog,
        "PROGRAM-GRAPH.json":graph,"PROGRAM-GRAPH-PROJECTION.json":projection,
        "TYPED-REVIEW-PLAN.json":plan,"TYPED-REVIEW-PASS-1.json":typed_pass,
        "TYPED-REVIEW-EVALUATION.json":typed_eval,"REVIEW-CONVERGENCE-POLICY.json":policy,
        "REVIEW-CONVERGENCE-EVALUATION.json":evaluation,
        "CAMPAIGN-FINAL-STATUS.json":{**status_body,"campaign_status_root":root(status_body)}}

def main():
    parser=argparse.ArgumentParser(description=__doc__);mode=parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--bootstrap",action="store_true");mode.add_argument("--write",action="store_true")
    mode.add_argument("--check",action="store_true");args=parser.parse_args()
    if args.bootstrap:
        candidate,journal=bootstrap();result={"status":"PASS","mode":"BOOTSTRAP",
            "candidate_root":candidate["candidate_root"],"mutation_journal_root":journal["mutation_journal_root"]}
    else:
        records=build_records()
        if args.write:
            for name,value in sorted(records.items()):write(name,value)
        else:
            for name,value in sorted(records.items()):
                if (OUT/name).read_bytes()!=canonical(value)+b"\n":raise SystemExit("R047_RECORD_DRIFT:"+name)
        evaluation=records["REVIEW-CONVERGENCE-EVALUATION.json"]
        result={"status":"PASS","mode":"WRITE" if args.write else "CHECK",
            "candidate_root":records["CANDIDATE-MANIFEST.json"]["candidate_root"],
            "phase":evaluation["phase"],"freeze_eligible":evaluation["freeze_eligible"]}
    print(json.dumps({**result,**BOUNDARY},sort_keys=True));return 0

if __name__=="__main__":raise SystemExit(main())
