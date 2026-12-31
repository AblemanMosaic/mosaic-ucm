"""LEG-S-05 — Era / separate RefoundingRecord boundary gate. GATE_GROUP = \"conformance\""""
from __future__ import annotations


def run():
    from ugk.governance.era import EraRecord, classify_era_transition, propose_refounding
    from ugk.legitimacy.records import RefoundingRecord, surface_from_record
    from ugk.legitimacy.policy import CURRENT_ERA_ID
    from ugk.amendment import AmendmentRecord, is_admissible
    f=[]
    a=EraRecord(CURRENT_ERA_ID,'order:a','remainder:a','recognition:a')
    b=EraRecord('UGK-ERA-2','order:b','remainder:b','recognition:b')
    if classify_era_transition(a,a,requested_kind='ordinary').disposition!='INTRA_ERA_ORDINARY': f.append('intra-era ordinary classification failed')
    x=classify_era_transition(a,b,requested_kind='ordinary')
    if x.refusal_code!='REFOUNDING_LAUNDERED_AS_AMENDMENT_REFUSED': f.append('cross-era ordinary amendment not refused')
    p=propose_refounding(a,b,proposal_basis_roots=('1'*64,),reason='fixture')
    if p.ordinary_amendment_eligible or p.standing_effect!='NONE': f.append('refounding proposal acquired ordinary-amendment standing')
    rr=RefoundingRecord(CURRENT_ERA_ID,'UGK-ERA-2','1'*64,'2'*64,'3'*64,'4'*64,('5'*64,))
    if rr.ordinary_amendment_eligible or surface_from_record(rr)['record_type']!='REFOUNDING_RECORD': f.append('RefoundingRecord typing failure')
    # Current amendment verb remains closed: activation introduces recognition machinery but is itself ordinary/intra-era.
    bad=AmendmentRecord.create('a','b',[],[],'00','test',amendment_kind='refounding',timestamp='2026-01-01T00:00:00Z')
    ok,_=is_admissible(bad,{'law_hash':'a','legend_hash':'l','schema_hash':'s'},{'law_hash':'b','legend_hash':'l','schema_hash':'s'},'00')
    if ok: f.append('amendment_kind widened to refounding')
    return (not f, f'LEG-S-05 ordinary amendment remains intra-era ({CURRENT_ERA_ID}); RefoundingRecord is a separate zero-standing ceremony surface and amendment_kind remains genesis|ordinary' if not f else '; '.join(f))

if __name__=='__main__':
    ok,d=run(); print('legitimacy_era_gate:', 'PASS' if ok else 'FAIL', d)
