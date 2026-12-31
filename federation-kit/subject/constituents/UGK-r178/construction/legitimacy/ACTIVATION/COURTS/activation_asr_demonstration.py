#!/usr/bin/env python3
"""Natural exact-ASR demonstration for Amendment 30.

This assessment is voluntarily satisfied under the head-29 legal frame. It is
DEMONSTRATIVE evidence, never a retroactive legal prerequisite for record 30.
"""
from __future__ import annotations
import hashlib, json, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
if str(ROOT) not in sys.path: sys.path.insert(0,str(ROOT))
from ugk.assurance.asr import SupportEvidence, ProtectedTransitionInput, SufficiencyEvaluator, evaluate_exact_asr
from ugk.assurance.trust_domains import TrustDomainDeclaration, ThetaModel
from ugk.legitimacy.policy import MIN_QUORUM_RANK_THETA, ACTIVATION_EMPIRICAL_DEFEATERS
from ugk.legitimacy.records import ASRAssessmentEvidence, ThetaDeclarationRecord
from dataclasses import asdict

ACT=ROOT/'construction/legitimacy/ACTIVATION'
SUBJECT='mosaic:ugk-legitimacy:amendment-30'
THETA_EPOCH='amendment-head-29-to-30'

def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def d(domain,controllers,edges,channels=('CREATE','ALTER','SUPPRESS','SELECT_OUTPUT')):
    # A controller identifier is atomic. Strings are one controller, never iterables of characters.
    if isinstance(controllers, str): controllers=(controllers,)
    if isinstance(edges, str): edges=(edges,)
    return TrustDomainDeclaration(domain,tuple(controllers),tuple(channels),f'custody:{domain}',(f'identity:{domain}',),(f'environment:{domain}',),tuple(edges),THETA_EPOCH)

# The reviewer is declared/observed but intentionally NOT admitted as independent:
# no symmetric independence edge to either load-bearing domain; rank contribution is 0 to the decisive route.
theta=ThetaModel(THETA_EPOCH,(
    d('builder-domain',(SUBJECT,'builder:session'),('governor-domain',)),
    d('governor-domain',('governor:user'),('builder-domain',)),
    d('reviewer-observation-domain',('reviewer:external-seat'),()),
))

def ev(path,issuer,domain,role):
    digest=sha(path)
    return SupportEvidence(digest,issuer,SUBJECT,'exact-artifact-digest',domain,'VERIFIED','REFERENCE',role,digest=digest)

support=(
    ev(ACT/'INPUTS/TURN-C-LEGITIMACY-EXTERNAL-VERIFICATION-RECEIPT.json','builder:session','builder-domain','TURN_C_EMPIRICAL_CLOSURE'),
    ev(ACT/'INPUTS/R176-CPYTHON-3.13.5-LINUX-RECURRENCE-LANE.json','builder:session','builder-domain','PREDECESSOR_RECURRENCE_313'),
    ev(ACT/'GOVERNOR-AUTHORIZATION.json','governor:user','governor-domain','GOVERNOR_AUTHORIZATION'),
    ev(ACT/'INPUTS/R176-CPYTHON-3.12-RECURRENCE-LANE-CORRECTED.json','governor:user','governor-domain','PREDECESSOR_RECURRENCE_312'),
    ev(ACT/'INPUTS/INDEPENDENT-REPLAY-RECEIPT-turnc.json','reviewer:external-seat','reviewer-observation-domain','EXTERNAL_REPLAY_OBSERVATION'),
)

class ActivationSufficiency(SufficiencyEvaluator):
    # Fixed evaluator semantics: requires a proven implementation/evaluation body, BOTH declared predecessor
    # interpreter lanes, and explicit Governor authorization. External reviewer evidence is useful but OPTIONAL
    # because its Theta independence is deliberately NOT established by this activation.
    implementation_root=''
    required_roles=frozenset({'TURN_C_EMPIRICAL_CLOSURE','PREDECESSOR_RECURRENCE_313','GOVERNOR_AUTHORIZATION','PREDECESSOR_RECURRENCE_312'})
    def __call__(self, subset, inp):
        return self.required_roles <= {e.role_for_transition for e in subset}

ActivationSufficiency.implementation_root=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
evaluator=ActivationSufficiency()
from ugk.assurance.asr import DefeaterEvidence
inp=ProtectedTransitionInput(
    transition_id='AMENDMENT-30',subject_commitment=SUBJECT,claim_class='CONSTITUTIONAL_AMENDMENT_ADMISSION',requested_standing='ESTABLISHED',
    constitutional_epoch_root='r176-final:'+ 'ea9b17a9a35501a306c71e3ee01328ef46781b6f86e740844ae37dd27d2e0737',
    semantic_court_root='turn-c:'+ 'cffb0a4255075745864659c0539cedbb37dd07067061551fc6d62f27372281d0',
    verifier_implementation_root=evaluator.implementation_root,theta_root=theta.root,theta_epoch=theta.theta_epoch,
    support_evidence=tuple(support),admitted_defeaters=(),burden_profile='PRESUMPTION_OF_REFUSAL',custody_basis='EXACT_DIGESTS',
)
r=evaluate_exact_asr(inp,theta,evaluator,max_exact_items=16)
record=ASRAssessmentEvidence(
    subject_commitment=SUBJECT,transition_class='CONSTITUTIONAL_AMENDMENT_ADMISSION',assessment_root=r.assessment_root,
    fixed_context_root=r.fixed_context_root,theta_root=r.theta_root,check_level=r.check_level,result=r.result,
    minimum_rank_theta=r.minimum_rank_theta_over_decisive_sets or 0,court_version=r.court_version,
    empirical_defeaters=tuple(ACTIVATION_EMPIRICAL_DEFEATERS),demonstrative_not_retroactively_required=True,
)
theta_record=ThetaDeclarationRecord(SUBJECT,theta.root,theta.theta_epoch,MIN_QUORUM_RANK_THETA)
reviewer={'schema':'ugk.legitimacy.reviewer-theta-disposition.v1','review_receipt_sha256':sha(ACT/'INPUTS/INDEPENDENT-REPLAY-RECEIPT-turnc.json'),'observation_admitted':True,'independence_standing':'NOT_ESTABLISHED','rank_theta_contribution':0,'reason':'No independently admitted control-topology record establishes this reviewer seat as independent; neither builder nor reviewer may self-certify that fact.','standing_effect':'NONE'}
out={
 'schema':'ugk.legitimacy.amendment-30-demonstrative-exact-asr.v1',
 'legal_frame':'AMENDMENT_HEAD_29','retroactive_requirement':False,
 'demonstrative_not_retroactively_required':True,
 'subject':SUBJECT,'constitutional_parameter_k':MIN_QUORUM_RANK_THETA,
 'theta_model':{'theta_root':theta.root,'theta_epoch':theta.theta_epoch,'domains':[asdict(x)|{'declaration_root':x.declaration_root} for x in theta.domains]},
 'assessment':asdict(r)|{'assessment_root':r.assessment_root},
 'asr_evidence_record':asdict(record)|{'record_root':record.record_root},
 'theta_declaration_record':asdict(theta_record)|{'record_root':theta_record.record_root},
 'support_evidence':[asdict(x)|{'root':x.root} for x in support],
 'reviewer_theta_disposition':reviewer,
 'pass': r.result=='PASS' and r.complete_search and not r.subject_only_sufficient_route_found and r.minimum_rank_theta_over_decisive_sets is not None and r.minimum_rank_theta_over_decisive_sets>=MIN_QUORUM_RANK_THETA,
 'standing_effect':'NONE','may_activate':False,
}
print(json.dumps(out,indent=2,sort_keys=True))
if not out['pass']: raise SystemExit(1)
