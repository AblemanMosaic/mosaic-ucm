"""COMP-S-01 semantic preservation under decomposition/resource bounds. GATE_GROUP = "conformance"

Proves the constitutional boundary rather than a particular timeout or scheduler:
* work-plan truth conditions are independent of EnvironmentProfile and execution ordering;
* template hints are zero-authority and cannot upgrade concurrency;
* partial/resource-exhausted work is HOLD, never inferred PASS/FAIL;
* checkpoint/resume preserves exact plan+subject bindings, including across environment profiles;
* forged/missing/duplicate/dependency-inconsistent evidence refuses;
* the reference provider is serial and ugk.scale remains dormant/unactivated.
"""
from __future__ import annotations


def run():
    import json, sys, tempfile
    from pathlib import Path
    from ugk.orchestration.environment import derive_environment_profile, compare_environment_profiles
    from ugk.orchestration.policy import derive_orchestration_policy
    from ugk.orchestration.work import (
        WorkLeaf, GovernedWorkPlan, LeafEvidence, VerificationBundle,
        SemanticDisposition as D, verify_bundle,
    )
    from ugk.orchestration.provider import run_serial
    fails=[]

    chat=derive_environment_profile("chatgpt")
    if chat.authority_effect!="NONE" or chat.standing_effect!="NONE": fails.append("environment profile gained authority/standing")
    if chat.fact("exact_outer_timeout_seconds").value is not None: fails.append("chatgpt template invents exact timeout")
    if chat.template_version < 2: fails.append("chatgpt template custody refinement absent")
    if chat.fact("caller_cancellation_propagates").value is not None: fails.append("chatgpt template invents caller cancellation semantics")
    if chat.fact("durable_processes").value not in {"UNRELIABLE_OR_UNKNOWN", None}: fails.append("chatgpt template overclaims child-process custody")
    if chat.fact("outer_execution_bounded").basis!="TEMPLATE_HINT": fails.append("template hint misclassified as established fact")
    chat_pol=derive_orchestration_policy(chat,default_leaf_timeout_seconds=2)
    if chat_pol.orchestration_class!="BOUNDED_RESUMABLE" or not chat_pol.checkpoint_each_terminal_leaf: fails.append("bounded template did not derive conservative resumable policy")
    if chat_pol.max_leaf_attempts_per_invocation!=1 or not chat_pol.checkpoint_before_leaf_attempt or not chat_pol.checkpoint_after_terminal_leaf: fails.append("opaque bounded envelope did not derive one-attempt checkpointed quantum")
    if not chat_pol.isolate_leaf_subject: fails.append("unknown caller/process custody did not derive isolated subject policy")
    try:
        derive_orchestration_policy(chat,requested_concurrency=2)
        fails.append("template hint upgraded concurrency")
    except ValueError: pass

    local=derive_environment_profile("local-linux", observations={
        "outer_execution_bounded":False,"durable_processes":True,"parallelism":4,"checkpoint_storage":True,
    })
    local_pol=derive_orchestration_policy(local,requested_concurrency=2,default_leaf_timeout_seconds=2)
    if local_pol.max_concurrency!=2: fails.append("established parallelism not representable in derived policy")
    tr=compare_environment_profiles(chat,local)
    if tr.semantic_effect!="NONE" or tr.authority_effect!="NONE" or tr.standing_effect!="NONE": fails.append("environment transition changes semantics/authority/standing")

    a=WorkLeaf("a","A",("{python}","-c","print('a')"))
    b=WorkLeaf("b","B",("{python}","-c","print('b')"))
    c=WorkLeaf("c","C",("{python}","-c","print('c')"),dependencies=("a",))
    plan=GovernedWorkPlan("fixture","subject:fixed",(a,b,c))
    if plan.plan_root != GovernedWorkPlan("fixture","subject:fixed",(c,b,a)).plan_root:
        fails.append("plan root depends on leaf declaration order")

    def ev(leaf,disp=D.PASS,*,profile=chat,policy=chat_pol,deps=()):
        return LeafEvidence(leaf.leaf_id,leaf.leaf_root,plan.plan_root,plan.subject_root,disp,0 if disp==D.PASS else None,
                            "0"*64,"1"*64,profile.profile_root,policy.policy_root,"fixture",tuple(deps))
    ea=ev(a); eb=ev(b); ec=ev(c,deps=(("a",ea.evidence_root),))
    full=VerificationBundle(plan.plan_root,plan.subject_root,(ec,eb,ea))  # intentionally reverse-ish order
    vf=verify_bundle(plan,full)
    if vf.disposition!=D.PASS or vf.invalid: fails.append("full bundle/order invariance did not PASS")
    partial=VerificationBundle(plan.plan_root,plan.subject_root,(ea,))
    vp=verify_bundle(plan,partial)
    if vp.disposition!=D.HOLD_RESOURCE_ENVELOPE: fails.append("partial frontier not HOLD_RESOURCE_ENVELOPE")
    # Necessity mutant: the common weak rule "no observed failure => PASS" admits this exploit.
    mutant_pass = all(x.disposition!=D.FAIL for x in partial.leaves)
    if not mutant_pass or vp.disposition==D.PASS: fails.append("HOLD necessity mutant not load-bearing")

    hold=ev(b,D.HOLD_RESOURCE_ENVELOPE)
    vh=verify_bundle(plan,VerificationBundle(plan.plan_root,plan.subject_root,(ea,hold)))
    if vh.disposition!=D.HOLD_RESOURCE_ENVELOPE: fails.append("resource hold laundered into semantic verdict")
    wrong=VerificationBundle("bad-plan",plan.subject_root,(ea,eb,ec))
    if verify_bundle(plan,wrong).disposition!=D.REFUSE: fails.append("wrong plan root not refused")
    wrongsub=VerificationBundle(plan.plan_root,"different-subject",(ea,eb,ec))
    if verify_bundle(plan,wrongsub).disposition!=D.REFUSE: fails.append("wrong subject root not refused")
    dup=VerificationBundle(plan.plan_root,plan.subject_root,(ea,ea,eb,ec))
    if verify_bundle(plan,dup).disposition!=D.REFUSE: fails.append("duplicate evidence not refused")
    c_bad=ev(c,deps=())
    if verify_bundle(plan,VerificationBundle(plan.plan_root,plan.subject_root,(ea,eb,c_bad))).disposition!=D.REFUSE:
        fails.append("dependency-set laundering not refused")

    # Same work semantics, changed environment/profile/policy roots: aggregate remains PASS.
    ea2=ev(a,profile=local,policy=local_pol); eb2=ev(b,profile=local,policy=local_pol)
    ec2=ev(c,profile=local,policy=local_pol,deps=(("a",ea2.evidence_root),))
    if verify_bundle(plan,VerificationBundle(plan.plan_root,plan.subject_root,(ea2,eb2,ec2))).disposition!=D.PASS:
        fails.append("environment transition changed proof semantics")

    # Real checkpoint/resume on the serial provider; resume under a different environment profile.
    with tempfile.TemporaryDirectory() as td:
        d=Path(td)
        serial_chat=derive_orchestration_policy(chat,default_leaf_timeout_seconds=2)
        first=run_serial(plan,repo=Path.cwd(),profile=chat,policy=serial_chat,evidence_dir=d,stop_after_attempts=1)
        v1=verify_bundle(plan,first)
        if v1.disposition!=D.HOLD_RESOURCE_ENVELOPE or len(v1.completed_terminal)!=1: fails.append("provider checkpoint did not preserve partial HOLD")
        serial_local=derive_orchestration_policy(local,default_leaf_timeout_seconds=2)  # remains serial when concurrency not requested
        final=run_serial(plan,repo=Path.cwd(),profile=local,policy=serial_local,evidence_dir=d,resume_bundle=first)
        if verify_bundle(plan,final).disposition!=D.PASS: fails.append("cross-profile resume changed final semantics")
        ck=json.loads((d/"checkpoint.json").read_text())
        if ck.get("semantic_effect")!="NONE" or ck.get("authority_effect")!="NONE": fails.append("checkpoint gained semantics/authority")

    # Actual resource exhaustion fixture: timeout is a resumable HOLD, never terminal success/failure.
    slow=WorkLeaf("slow","slow",("{python}","-c","import time; time.sleep(2)"))
    sp=GovernedWorkPlan("slow-plan","slow-subject",(slow,))
    with tempfile.TemporaryDirectory() as td:
        tiny=derive_orchestration_policy(chat,default_leaf_timeout_seconds=1)
        sb=run_serial(sp,repo=Path.cwd(),profile=chat,policy=tiny,evidence_dir=Path(td))
        sv=verify_bundle(sp,sb)
        if sv.disposition!=D.HOLD_RESOURCE_ENVELOPE or sv.completed_terminal: fails.append("real timeout not represented as nonterminal HOLD")

    # Unknown caller custody must isolate the governed subject, not merely label the policy.
    with tempfile.TemporaryDirectory() as td:
        d=Path(td); live=d/"live"; live.mkdir(); marker=live/"marker.txt"; marker.write_text("LIVE")
        mut=WorkLeaf("mut","mut",("{python}","-c","from pathlib import Path; Path('marker.txt').write_text('MUTATED')"))
        mp=GovernedWorkPlan("mut-plan","mut-subject",(mut,))
        mb=run_serial(mp,repo=live,profile=chat,policy=chat_pol,evidence_dir=d/"ev")
        if verify_bundle(mp,mb).disposition!=D.PASS or marker.read_text()!="LIVE":
            fails.append("unknown-custody isolated-subject policy failed to protect live subject")

    # Model -> transition -> realization correspondence: the active implementation must remain bound
    # to the retained-schema Constitutionalizer continuation rather than becoming an unmodeled patch.
    root=Path(__file__).resolve().parents[2]
    try:
        model_dir=root/"construction/composition_sync/MODEL/COMPILED"
        idx=json.loads((model_dir/"MODEL-PACKAGE-INDEX.json").read_text())
        ceir=json.loads((model_dir/"CEIR-REALIZATION-OBLIGATIONS.json").read_text())
        gsol=json.loads((model_dir/"GSOL-TRANSITION-MODEL.json").read_text())
        if idx.get("standing")!="PROPOSED_ZERO_STANDING" or idx.get("standing_effect")!="NONE":
            fails.append("composition model inflated standing")
        if idx.get("compiler_mode")!="RETAINED_SCHEMA_CONTINUATION":
            fails.append("composition model compiler provenance untyped")
        ids={o.get("obligation_id") for o in ceir.get("correspondence_obligations",())}
        if ids!={f"COMP-31-{i:02d}" for i in range(1,18)}:
            fails.append("composition CEIR obligation set drift")
        tids={t.get("transition_id") for t in gsol.get("transitions",())}
        if tids!={"DERIVE_ENVIRONMENT","DERIVE_POLICY","DECLARE_PLAN","EXECUTE_LEAF","RESOURCE_HOLD","CHECKPOINT","RESUME","SWITCH_ENVIRONMENT","RUN_QUANTUM","REDECOMPOSE_COMPOSED_LEAF","COMPOSE_CONSTITUTIONAL_SUBLINKS","AGGREGATE"}:
            fails.append("composition GSOL transition set drift")
        goml=json.loads((model_dir/"GOML-DOMAIN-MODEL.json").read_text())
        obj={x.get("object_id") for x in goml.get("objects",())}
        if not {"INVOCATION_EXECUTION_QUANTUM","PROCESS_CUSTODY_POSTURE","DETERMINISTIC_COMMITMENT_SUBSTRATE","ORDERED_CONSTITUTIONAL_SUBLINK_CHAIN"} <= obj:
            fails.append("composition custody/quantum/commitment-substrate model objects absent")
        ledger=json.loads((root/"ugk/amendment_ledger.json").read_text())
        if len(ledger)!=31 or sorted(ledger[-1].get("invariants_added",())) != ["COMP-S-01","PED-S-02"]:
            fails.append("Amendment-31 composition law transition not bound")
    except Exception as e:
        fails.append("composition model correspondence unreadable:"+type(e).__name__)

    # Provider boundary / dormant scale. Merely importing orchestration must not activate scheduler.
    from ugk.scale import ScalePosture,is_enabled
    if is_enabled(ScalePosture()): fails.append("scale activated by compositional substrate")
    if "ugk.scale.scheduler" in sys.modules: fails.append("orchestration imported dormant scale scheduler")

    ok=not fails
    return ok, ("COMP-S-01: plan/environment separation, conservative environment derivation, HOLD semantics, exact checkpoint/resume bindings, order independence, pure aggregation and dormant-scale boundary established" if ok else "; ".join(fails))

if __name__=="__main__":
    ok,d=run(); print("compositional_orchestration_gate:","PASS" if ok else "FAIL",d)
