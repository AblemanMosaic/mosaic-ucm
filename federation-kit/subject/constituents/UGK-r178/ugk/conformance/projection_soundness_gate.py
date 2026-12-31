"""Derived-projection no-inflation/loss gate. GATE_GROUP = "conformance"""
from __future__ import annotations
from dataclasses import replace

def run():
    from ugk.joint_admission.types import EpistemicPosition, AuthorityPosition, ProjectionEnvelope
    from ugk.joint_admission.verification import _seal_epistemic_chain, _seal_authority, verify_projection
    from ugk.joint_admission.projection_court import finalize_projection, audit_projection, ProjectionCourtRefusal, MANDATORY_OMISSIONS
    s='a'*64
    e=_seal_epistemic_chain(EpistemicPosition(s,'SUPPORTED','SPECULATIVE','SUPPORTED','e'*64,4,True,'p'*64,'SUPPORTED_ONLY',(), 'f'*64,'t'*64,'BASIC','court',True))
    a=_seal_authority(AuthorityPosition(s,'agent','session',1,'a'*64,True,True,'EXTERNAL_REVERSIBLE',True,('g'*64,),(),(),None,True))
    loss={'omitted_dimensions':sorted(MANDATORY_OMISSIONS['ESA'])}
    env=ProjectionEnvelope('ESA',s,(e.root,a.root),{'ceiling':e.ceiling,'maximum_claim':e.maximum_claim},loss,e.ceiling,a.effect_ceiling)
    out,rep=finalize_projection(env,epistemic=e,authority=a)
    fails=[]
    if not verify_projection(out) or not rep.no_inflation or not rep.declared_loss: fails.append('valid projection not sealed/sound')
    bad=replace(env,maximum_standing='ESTABLISHED')
    try: audit_projection(bad,epistemic=e,authority=a); fails.append('standing inflation admitted')
    except ProjectionCourtRefusal as x:
        if x.code!='PROJECTION_STANDING_INFLATION_REFUSED': fails.append('inflation wrong refusal '+x.code)
    bad2=replace(env,projection_loss={'omitted_dimensions':[]})
    try: audit_projection(bad2,epistemic=e,authority=a); fails.append('undisclosed projection loss admitted')
    except ProjectionCourtRefusal as x:
        if x.code!='PROJECTION_LOSS_UNDECLARED_REFUSED': fails.append('loss wrong refusal '+x.code)
    return (not fails, 'derived projection is court-sealed, standing/authority bounded, and mandatory information loss declared' if not fails else '; '.join(fails))

if __name__=='__main__':
    ok,d=run(); print('projection_soundness_gate:', 'PASS' if ok else 'FAIL', d)
