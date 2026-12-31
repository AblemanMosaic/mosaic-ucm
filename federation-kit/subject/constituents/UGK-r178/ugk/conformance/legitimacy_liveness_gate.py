"""LEG-S-04 — governed liveness / anti-entrenchment gate. GATE_GROUP = \"conformance\""""
from __future__ import annotations


def run():
    from ugk.governance.governance_liveness import GovernanceState, GovernanceEdge, evaluate_governance_liveness
    from ugk.legitimacy.policy import PERMANENT_UNAVAILABILITY_CODES, validate_permanent_unavailability
    f=[]
    states=(GovernanceState('s',eligible=True,evidence_complete=True,amendment_permissible=True),GovernanceState('c'),GovernanceState('d',terminal_decision=True),GovernanceState('a',terminal_decision=True,amendment_decision=True))
    edges=(GovernanceEdge('s','c',True,'COURT'),GovernanceEdge('c','d',True,'DECIDE'),GovernanceEdge('c','a',True,'AMENDMENT_DECIDE'))
    r=evaluate_governance_liveness(states,edges)
    if r.result!='PASS' or r.dead_end_state_ids or r.amendment_unreachable_state_ids: f.append('legal decision/amendment path not live')
    mutant=evaluate_governance_liveness(states,tuple(e for e in edges if e.target!='a'))
    if mutant.result!='REFUSE' or mutant.amendment_unreachable_state_ids!=('s',): f.append('entrenchment mutant not refused')
    if set(PERMANENT_UNAVAILABILITY_CODES)!={'SUBJECT_TERMINATED','JURISDICTION_RETIRED_BY_GOVERNED_ACT'}: f.append('permanent-unavailability registry drift')
    for c in PERMANENT_UNAVAILABILITY_CODES:
        if validate_permanent_unavailability(c)!=c: f.append('registered liveness exemption refused:'+c)
    try: validate_permanent_unavailability('FREE_TEXT_EXCEPTION'); f.append('free-text liveness exemption admitted')
    except ValueError as e:
        if not str(e).startswith('GOVERNANCE_LIVENESS_EXEMPTION_UNREGISTERED_REFUSED'): f.append('liveness exemption wrong refusal')
    return (not f, 'LEG-S-04 decision and amendment adjudication remain reachable; entrenchment mutation refuses; permanent-unavailability escape is closed-registry typed' if not f else '; '.join(f))

if __name__=='__main__':
    ok,d=run(); print('legitimacy_liveness_gate:', 'PASS' if ok else 'FAIL', d)
