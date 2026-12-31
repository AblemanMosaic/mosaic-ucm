#!/usr/bin/env python3
"""UGK deep-verification ORCHESTRATOR (COMP-S-01 realization).

This program does not decide deep-verification truth by process lifetime.  It builds an exact
GovernedWorkPlan, derives a zero-authority EnvironmentProfile + OrchestrationPolicy, executes leaf
courts through a provider, persists checkpoint/bundle evidence after every attempt, and finally
passes the bundle to the pure verifier.

Use ``tools/verify_deep_bundle.py`` for verifier-only consumption with no execution.
"""
from __future__ import annotations
import argparse, json, os, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path: sys.path.insert(0,str(ROOT))
from ugk.orchestration.deep_plan import build_deep_plan
from ugk.orchestration.environment import derive_environment_profile
from ugk.orchestration.policy import derive_orchestration_policy
from ugk.orchestration.provider import run_serial
from ugk.orchestration.work import VerificationBundle, SemanticDisposition, verify_bundle



def _load_bundle(path: Path) -> VerificationBundle:
    return VerificationBundle.from_dict(json.loads(path.read_text(encoding="utf-8")))


def main(argv=None)->int:
    ap=argparse.ArgumentParser(description="Governed resumable deep verification")
    ap.add_argument("--environment-template", default=os.environ.get("UGK_ENVIRONMENT_TEMPLATE","generic"),
                    help="non-authoritative environment template hint (e.g. chatgpt, local-windows)")
    ap.add_argument("--evidence-dir", default=str(ROOT/"construction/deep_orchestration/runtime/current"))
    ap.add_argument("--resume", action="store_true", help="resume exact compatible bundle in evidence-dir")
    ap.add_argument("--leaf-timeout", type=int, default=int(os.environ.get("UGK_DEEP_LEAF_TIMEOUT","300")))
    ap.add_argument("--stop-after-attempts", type=int, default=None, help=argparse.SUPPRESS)
    ap.add_argument("--json", action="store_true")
    ns=ap.parse_args(argv)
    edir=Path(ns.evidence_dir).resolve(); edir.mkdir(parents=True,exist_ok=True)
    # Writable checkpoint storage is directly observed for this execution.  The environment
    # family/template itself remains only a hint unless independently established.
    observations={"checkpoint_storage":True}
    profile=derive_environment_profile(ns.environment_template, observations=observations)
    policy=derive_orchestration_policy(profile, default_leaf_timeout_seconds=ns.leaf_timeout)
    plan=build_deep_plan(ROOT)
    (edir/"environment-profile.json").write_text(json.dumps(profile.as_dict(),indent=2,sort_keys=True)+"\n")
    (edir/"orchestration-policy.json").write_text(json.dumps(policy.as_dict(),indent=2,sort_keys=True)+"\n")
    (edir/"plan.json").write_text(json.dumps(plan.as_dict(),indent=2,sort_keys=True)+"\n")
    prior=None
    if ns.resume and (edir/"bundle.json").exists():
        prior=_load_bundle(edir/"bundle.json")
    bundle=run_serial(plan, repo=ROOT, profile=profile, policy=policy, evidence_dir=edir,
                      resume_bundle=prior, stop_after_attempts=ns.stop_after_attempts)
    verdict=verify_bundle(plan,bundle)
    result={
        "schema":"ugk.deep-verification.orchestration-result.v1",
        "plan_root":plan.plan_root,"subject_root":plan.subject_root,
        "environment_profile_root":profile.profile_root,"orchestration_policy_root":policy.policy_root,
        "bundle_root":bundle.bundle_root,"verdict":verdict.as_dict(),
        "release_acceptance_surface":"verify_release.py",
        "deep_surface_claim":"construction/archive confidence; not a mint authority",
    }
    if ns.json: print(json.dumps(result,indent=2,sort_keys=True))
    else:
        print("================================================================")
        print(" UGK verify_deep — governed decomposed deep verification")
        print("================================================================")
        print(f" environment template : {profile.template_id} (hint; zero authority)")
        print(f" orchestration class   : {policy.orchestration_class}")
        print(f" subject_root          : {plan.subject_root}")
        print(f" plan_root             : {plan.plan_root}")
        print(f" completed terminal    : {len(verdict.completed_terminal)}/{len([x for x in plan.leaves if x.required])}")
        print(f" remaining frontier    : {', '.join(verdict.remaining_frontier) or 'none'}")
        print(f" VERIFY_DEEP           : {verdict.disposition.value}")
        print(f" detail                : {verdict.detail}")
        if verdict.invalid: print(" refusal detail        : "+", ".join(verdict.invalid))
        print(" evidence              : "+str(edir))
        print("================================================================")
    if verdict.disposition == SemanticDisposition.PASS: return 0
    if verdict.disposition == SemanticDisposition.HOLD_RESOURCE_ENVELOPE: return 3
    if verdict.disposition in {SemanticDisposition.REFUSE,SemanticDisposition.NOT_ESTABLISHED}: return 2
    return 1

if __name__=="__main__": raise SystemExit(main())
