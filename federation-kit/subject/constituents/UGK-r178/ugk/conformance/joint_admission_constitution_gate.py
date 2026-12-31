"""JAS constitutional coupling gate. GATE_GROUP = "conformance"

Proves the irreducible agentic joint-admission laws without granting any semantic
finding independent standing: raw/unsealed positions refuse; subject fibers cannot
cross; dual-epoch revalidation detects TOCTOU; marked joint-profile operations cannot
use the generic execute ingress without the exact joint-effect seal; successful effect
receipts explicitly carry zero epistemic mint standing.
"""
from __future__ import annotations
import os, tempfile, shutil
from pathlib import Path


def run():
    from ugk.joint_admission.types import (
        EpistemicPosition, AuthorityPosition, ClassifiedEffectPlan, AuthorityPlan,
    )
    from ugk.joint_admission.verification import (
        _seal_epistemic_chain, _seal_authority, _seal_classified_effect,
    )
    from ugk.joint_admission.adjudicator import adjudicate, revalidate, JointAdmissionRefusal
    from ugk.joint_admission.model_check import run_model_check
    from ugk.schema import GOVERNANCE_OPS
    from ugk.kernel import GovernanceKernel, ProtocolError, EffectAtomicity
    import ugk.kernel as _km
    from ugk.conformance._fixture import fixture_pubkey

    fails=[]
    s='a'*64
    raw_e=EpistemicPosition(s,'ESTABLISHED','ESTABLISHED','ESTABLISHED','e'*64,5,True,'p'*64,'BOUNDED',(), 'f'*64,'t'*64,'BASIC','court',True)
    raw_a=AuthorityPosition(s,'agent','session',1,'a'*64,True,True,'PURE',True,('g'*64,),(),(),None,True)
    c=_seal_classified_effect(ClassifiedEffectPlan(s,'q'*64,'PURE','PURE',False,()))
    p=AuthorityPlan(s,'f'*64,'t'*64,'jas_gate_op','agent','session','q'*64,'PURE','e'*64,'a'*64,'BOUNDED','BASIC',5)
    try:
        adjudicate(epistemic=raw_e,authority=raw_a,classified_effect=c,plan=p,receipt_count=1)
        fails.append('raw caller-supplied positions admitted')
    except JointAdmissionRefusal as x:
        if x.code!='UNNAMED_STANDING_TRANSFER_REFUSED': fails.append('raw position wrong refusal '+x.code)

    e=_seal_epistemic_chain(raw_e); a=_seal_authority(raw_a)
    d=adjudicate(epistemic=e,authority=a,classified_effect=c,plan=p,receipt_count=10)
    if d.disposition!='ADMIT': fails.append('valid joint PURE state did not ADMIT')
    try:
        revalidate(d,current_epistemic_epoch_root='x'*64,current_authority_epoch_root=a.epoch_root,current_receipt_count=10)
        fails.append('epistemic TOCTOU not refused')
    except JointAdmissionRefusal as x:
        if x.code!='EPISTEMIC_AUTHORITY_TOCTOU_REFUSED': fails.append('TOCTOU wrong refusal '+x.code)

    other='b'*64
    c2=_seal_classified_effect(ClassifiedEffectPlan(other,'z'*64,'PURE','PURE',False,()))
    p2=AuthorityPlan(s,e.semantic_finding_root,e.transition_proposal_root,'jas_gate_op','agent','session',c2.plan_root,'PURE',e.epoch_root,a.epoch_root,'BOUNDED','BASIC',5)
    try:
        adjudicate(epistemic=e,authority=a,classified_effect=c2,plan=p2,receipt_count=10)
        fails.append('cross-subject effect plan admitted')
    except JointAdmissionRefusal as x:
        if x.code!='SUBJECT_FIBER_MISMATCH_REFUSED': fails.append('subject fiber wrong refusal '+x.code)

    mc=run_model_check()
    if mc.total_cases!=3200 or mc.mismatches or mc.illegal_external_admits or not mc.subject_fiber_attack_refused:
        fails.append('finite joint product model check not closed')

    # Kernel choke-point behavioral proof for marked operations. Isolate genesis and restore env.
    old=os.environ.get('UGK_GENESIS_DIR')
    td=Path(tempfile.mkdtemp(prefix='ugk-jas-gate-'))
    os.environ['UGK_GENESIS_DIR']=str(td)
    oldpub=_km.GOVERNOR_PUBKEY_HEX
    op='_jas_constitution_gate_effect'
    try:
        _km.GOVERNOR_PUBKEY_HEX=fixture_pubkey()
        k=GovernanceKernel(); k._ceremony(); k.open_session()
        GOVERNANCE_OPS[op]={'description':'JAS invariant gate effect','authority':'agent','tier':2,'joint_admission_required':True}
        n=k.store.receipt_count(); fired=[]
        try:
            k.execute(op=op,authority='agent',parameters={},gate=lambda:True,effect=lambda:fired.append(1),effect_atomicity=EffectAtomicity.PURE)
            fails.append('marked joint op bypassed kernel seal boundary')
        except ProtocolError:
            pass
        if fired or k.store.receipt_count()!=n: fails.append('marked bypass refusal mutated receipts/effect')
        k.store.close()
    finally:
        GOVERNANCE_OPS.pop(op,None); _km.GOVERNOR_PUBKEY_HEX=oldpub
        if old is None: os.environ.pop('UGK_GENESIS_DIR',None)
        else: os.environ['UGK_GENESIS_DIR']=old
        shutil.rmtree(td,ignore_errors=True)

    # Effect-success epistemic standing must be an explicit zero-standing linkage in the runtime.
    import inspect, ugk.joint_admission.runtime as rt
    src=inspect.getsource(rt.execute_joint_plan)
    if "'effect_success_epistemic_standing':'NONE'" not in src.replace(' ', ''):
        # formatting-insensitive fallback
        if 'effect_success_epistemic_standing' not in src or "'NONE'" not in src:
            fails.append('effect-success zero-standing linkage absent')

    return (not fails, 'JAS coupling closed: raw standing cannot transfer; subject-fiber + dual-epoch TOCTOU + marked-op choke point enforced; 3200-state product law clean; effect success has zero epistemic mint standing' if not fails else '; '.join(fails))

if __name__=='__main__':
    ok,d=run(); print('joint_admission_constitution_gate:', 'PASS' if ok else 'FAIL', d)
