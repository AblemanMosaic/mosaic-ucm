"""LEG-S-01/02 — ASR + Theta/rank constitutional gate. GATE_GROUP = \"conformance\""""
from __future__ import annotations


def run():
    from ugk.assurance.asr import (
        SupportEvidence, ProtectedTransitionInput, SufficiencyEvaluator,
        evaluate_exact_asr, evaluate_bounded_asr, require_exact, ASRRefusal,
    )
    from ugk.assurance.trust_domains import TrustDomainDeclaration, ThetaModel, require_rank_theta, ThetaRefusal
    from ugk.legitimacy.policy import MIN_QUORUM_RANK_THETA, asr_requirement_for

    f=[]; subject='subject:legitimacy-gate'
    def dom(i, ctrls, edges):
        return TrustDomainDeclaration(i,tuple(ctrls),('CREATE','ALTER','SUPPRESS','SELECT_OUTPUT'),f'custody:{i}',(f'id:{i}',),(f'env:{i}',),tuple(edges),'theta:g1')
    theta=ThetaModel('theta:g1',(
        dom('builder',(subject,),('governor',)),
        dom('governor',('governor:user',),('builder',)),
        dom('sybil-a',(subject,),()),
        dom('sybil-b',(subject,),()),
    ))
    def ev(root, issuer, domain):
        return SupportEvidence(root,issuer,subject,'fixture',domain,'VERIFIED','ESTABLISHED','DECISIVE')
    a=ev('a'*64,subject,'builder'); b=ev('b'*64,subject,'sybil-a'); g=ev('c'*64,'governor:user','governor')

    class Oracle(SufficiencyEvaluator):
        def __init__(self, routes):
            self.routes={frozenset(x) for x in routes}
            # input pins this exact oracle implementation identity.
            self.implementation_root='oracle:legitimacy-asr-gate:v1'
        def __call__(self, subset, inp):
            s={x.evidence_root for x in subset}
            return any(r <= s for r in self.routes)

    def inp(items, oracle, cls='CONSTITUTIONAL_AMENDMENT_ADMISSION'):
        return ProtectedTransitionInput(
            'leg-gate-transition',subject,cls,'ESTABLISHED','epoch:29','court:leg',oracle.implementation_root,
            theta.root,theta.theta_epoch,tuple(items),(), 'PRESUMPTION_OF_REFUSAL','VERIFIED')

    # Crown-jewel: independent decisive route exists, but a subject-controlled sufficient route ALSO exists.
    o=Oracle([{a.evidence_root,g.evidence_root},{a.evidence_root,b.evidence_root}])
    r=evaluate_exact_asr(inp((a,b,g),o),theta,o)
    if not (r.result=='REFUSE' and r.subject_only_sufficient_route_found and r.complete_search):
        f.append('mixed-alternatives existential ASR fixture did not REFUSE')

    # Independent decisive route only -> exact PASS and rank >= constitutional k.
    o2=Oracle([{a.evidence_root,g.evidence_root}]); r2=evaluate_exact_asr(inp((a,g),o2),theta,o2)
    if not (r2.result=='PASS' and r2.complete_search and r2.minimum_rank_theta_over_decisive_sets==MIN_QUORUM_RANK_THETA==2):
        f.append('independent exact ASR / k=2 fixture mismatch')
    try:
        require_rank_theta((a.theta_binding(),g.theta_binding()),theta,MIN_QUORUM_RANK_THETA)
    except ThetaRefusal as e: f.append('rank_theta=2 unexpectedly refused:'+e.code)
    try:
        require_rank_theta((a.theta_binding(),b.theta_binding()),theta,MIN_QUORUM_RANK_THETA)
        f.append('subject-controlled nominal plurality escaped rank collapse')
    except ThetaRefusal as e:
        if e.code!='THETA_SYBIL_RANK_REFUSED': f.append('sybil rank wrong refusal:'+e.code)

    # Exact required but computational ceiling exceeded => NOT_ESTABLISHED, never bounded laundering.
    many=tuple(ev(f'{i:064x}',subject,'builder') for i in range(17)); om=Oracle([])
    rm=evaluate_exact_asr(inp(many,om),theta,om,max_exact_items=16)
    if not (rm.result=='NOT_ESTABLISHED' and not rm.complete_search and rm.refusal_code=='ASR_EXACT_REQUIRED_NOT_ESTABLISHED'):
        f.append('exact-too-large did not remain NOT_ESTABLISHED')
    try:
        require_exact(rm); f.append('NOT_ESTABLISHED exact assessment accepted as exact PASS')
    except ASRRefusal as e:
        if e.code!='ASR_EXACT_REQUIRED_NOT_ESTABLISHED': f.append('require_exact wrong refusal:'+e.code)

    # Proportionality/scope is law, not caller default.
    expected={
        'CONSTITUTIONAL_AMENDMENT_ADMISSION':'EXACT_REQUIRED','RELEASE_MINT_ADMISSION':'EXACT_REQUIRED',
        'VERIFIER_ADMISSION':'EXACT_REQUIRED','ENVIRONMENT_VERIFIER_ADMISSION':'EXACT_REQUIRED',
        'PROMOTION_TO_ESTABLISHED':'EXACT_REQUIRED','ROUTINE_JOINT_ADMISSION':'BOUNDED_PERMITTED',
        'LOW_CEILING_SELF_REPORT':'OUT_OF_ASR_PROTECTED_SCOPE','PURE_OBSERVATION':'OUT_OF_ASR_PROTECTED_SCOPE',
    }
    for k,v in expected.items():
        if asr_requirement_for(k)!=v: f.append(f'scope policy drift:{k}')
    try: asr_requirement_for('UNENUMERATED'); f.append('unknown ASR scope defaulted instead of refusing')
    except ValueError as e:
        if not str(e).startswith('LEGITIMACY_SCOPE_UNENUMERATED_REFUSED'): f.append('scope wrong refusal')

    # Bounded result exists but is not exact proof; runtime does not collapse the two labels.
    rb=evaluate_bounded_asr(inp((a,g),o2,'ROUTINE_JOINT_ADMISSION'),theta,o2,max_subset_size=1)
    if rb.check_level!='ASRCheckedBounded' or rb.complete_search:
        f.append('bounded/exact distinction collapsed')

    return (not f, 'LEG-S-01/02 ASR exact existential route law, k=2 Theta independence, Sybil collapse, scope proportionality, and exact-infeasible NOT_ESTABLISHED are enforced' if not f else '; '.join(f))

if __name__=='__main__':
    ok,d=run(); print('legitimacy_asr_gate:', 'PASS' if ok else 'FAIL', d)
