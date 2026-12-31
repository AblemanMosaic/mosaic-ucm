"""LEG-S-03 — ASRClosure + empirical valid-while support gate. GATE_GROUP = \"conformance\""""
from __future__ import annotations


def run():
    from ugk.assurance.asr_closure import ClosurePremise, evaluate_asr_closure, ASRClosureRefusal
    from ugk.legitimacy.policy import ACTIVATION_EMPIRICAL_DEFEATERS
    ids=('ASR','ANTECEDENCE','NONRETROACTIVITY','GOVERNED_AMENDMENT','CONGRUENCE','PROVENANCE')
    epoch='amendment-head:29'
    p=tuple(ClosurePremise(x,True,f'root:{x}',epoch,f'court:{x}') for x in ids)
    f=[]; r=evaluate_asr_closure(p,epoch_root=epoch)
    if r.result!='PASS' or r.missing_or_unestablished or r.standing_effect!='NONE': f.append('six-conjunct closure did not PASS zero-standing')
    for omitted in ids:
        q=tuple(x for x in p if x.conjunct_id!=omitted); rr=evaluate_asr_closure(q,epoch_root=epoch)
        if rr.result!='REFUSE' or omitted not in rr.missing_or_unestablished: f.append('closure omission not refused:'+omitted)
    drift=p[:-1]+(ClosurePremise('PROVENANCE',True,'root:PROV','other-epoch','court:PROV'),)
    try: evaluate_asr_closure(drift,epoch_root=epoch); f.append('cross-epoch closure admitted')
    except ASRClosureRefusal as e:
        if e.code!='ASR_CONTEXT_NOT_FIXED_REFUSED': f.append('closure epoch wrong refusal:'+e.code)
    if tuple(ACTIVATION_EMPIRICAL_DEFEATERS)!=(
        'COURT_VERSION_CHANGED','THETA_SCHEMA_CHANGED','CORPUS_ROOT_CHANGED','GROUND_TRUTH_REVISED'):
        f.append('activation empirical defeater registry drift')
    return (not f, 'LEG-S-03 six-conjunct ASRClosure is same-epoch, zero-standing, and activation empirical support carries the closed four-defeater valid-while set' if not f else '; '.join(f))

if __name__=='__main__':
    ok,d=run(); print('legitimacy_closure_gate:', 'PASS' if ok else 'FAIL', d)
