from __future__ import annotations
import hashlib, json, unicodedata
from typing import Mapping, Any
from .constants import GRAMMAR_COMMITMENT, TURN2_SEMANTIC_COURT_VERSION
from .types import EpistemicPosition
from .verification import _seal_epistemic, _seal_frontier

class BridgeRefusal(Exception):
    def __init__(self, code, detail=''): self.code=code; self.detail=detail; super().__init__(f'{code}:{detail}')

def _t2_normalize(value):
    if isinstance(value,str): return unicodedata.normalize('NFC',value)
    if isinstance(value,dict):
        out={}
        for k,v in value.items():
            nk=_t2_normalize(str(k))
            if nk in out: raise BridgeRefusal('GRAMMAR_DRIFT_REFUSED',f'canonical-key-collision:{nk}')
            out[nk]=_t2_normalize(v)
        return out
    if isinstance(value,(list,tuple)): return [_t2_normalize(x) for x in value]
    if value is None or isinstance(value,(bool,int)): return value
    if isinstance(value,float): raise BridgeRefusal('GRAMMAR_DRIFT_REFUSED','canonical-float')
    raise BridgeRefusal('GRAMMAR_DRIFT_REFUSED',f'canonical-type:{type(value).__name__}')

def turn2_commitment(domain:str, value:Any)->str:
    raw=json.dumps(_t2_normalize(value),ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
    return hashlib.sha256(domain.encode()+b'\x00'+raw).hexdigest()

REQUIRED_FINDING=("subject_commitment","grammar_commitment","finding_root","proposal_root","correspondence","standing_floor","standing_ceiling","dependencies","custody_position","defeater_set","court_version","maximum_claim","may_admit","may_activate","authority_effect")
REQUIRED_PROPOSAL=("subject_commitment","grammar_commitment","from_projection_root","sought_transition","preconditions","required_court","burden_profile","maximum_claim","continuation_candidates","expected_prior_receipt_root","standing_effect","authority_effect")

def verify_transition_proposal(proposal:Mapping[str,Any], *, expected_subject:str) -> str:
    if proposal['subject_commitment']!=expected_subject: raise BridgeRefusal('SUBJECT_FIBER_MISMATCH_REFUSED','proposal-subject')
    if proposal['grammar_commitment']!=GRAMMAR_COMMITMENT: raise BridgeRefusal('GRAMMAR_DRIFT_REFUSED','proposal-grammar')
    if proposal.get('standing_effect')!='NONE' or proposal.get('authority_effect')!='NONE': raise BridgeRefusal('UNNAMED_STANDING_TRANSFER_REFUSED','proposal-authority-flags')
    body={k:proposal[k] for k in REQUIRED_PROPOSAL}
    root=turn2_commitment('GOORRT.T2.TRANSITION_PROPOSAL.v1',body)
    if proposal.get('proposal_root')!=root: raise BridgeRefusal('PLAN_HASH_MISMATCH_REFUSED','proposal-root')
    return root

def verify_semantic_inputs(finding:Mapping[str,Any], proposal:Mapping[str,Any], *, expected_subject:str) -> tuple[str,str]:
    for k in REQUIRED_FINDING:
        if k not in finding: raise BridgeRefusal('UNNAMED_STANDING_TRANSFER_REFUSED',f'finding-missing:{k}')
    if finding['subject_commitment']!=expected_subject:
        raise BridgeRefusal('SUBJECT_FIBER_MISMATCH_REFUSED','semantic-subject')
    if finding['grammar_commitment']!=GRAMMAR_COMMITMENT:
        raise BridgeRefusal('GRAMMAR_DRIFT_REFUSED','semantic-grammar')
    if finding['may_admit'] is not False or finding['may_activate'] is not False or finding.get('authority_effect')!='NONE':
        raise BridgeRefusal('UNNAMED_STANDING_TRANSFER_REFUSED','finding-authority-flags')
    if finding['correspondence']!='PASS': raise BridgeRefusal('COURT_REQUIRED_REFUSED','finding-correspondence')
    # Turn4 court-rot closure: the inner finding_root intentionally commits the
    # claim/standing/proposal/snapshot relation, while the SemanticFindingEnvelope
    # commits the transport metadata (court_version, ceilings, custody, flags).
    # Both must verify.  Hash self-consistency alone is not treated as a standing
    # transfer court; the accepted semantic court version is independently pinned.
    envelope_body={k:finding[k] for k in REQUIRED_FINDING}
    eroot=turn2_commitment('GOORRT.T2.SEMANTIC_FINDING_ENVELOPE.v1',envelope_body)
    if finding.get('envelope_root')!=eroot:
        raise BridgeRefusal('GRAMMAR_DRIFT_REFUSED','finding-envelope-root')
    cv=finding.get('court_version')
    if cv not in (TURN2_SEMANTIC_COURT_VERSION,'NONE'):
        raise BridgeRefusal('COURT_VERSION_STALE_REFUSED',f'finding-court:{cv}')
    if cv=='NONE' and finding.get('standing_floor') in {'SUPPORTED','ESTABLISHED'}:
        raise BridgeRefusal('COURT_REQUIRED_REFUSED','standing-award-without-current-court')
    pr=verify_transition_proposal(proposal,expected_subject=expected_subject)
    if finding['proposal_root']!=pr:
        raise BridgeRefusal('PLAN_HASH_MISMATCH_REFUSED','finding-proposal-root')
    return finding['finding_root'], pr

def epistemic_from_turn2(*, finding:Mapping[str,Any], proposal:Mapping[str,Any], standing:Mapping[str,Any], claim_root:str, snapshot_root:str) -> EpistemicPosition:
    froot,proot=verify_semantic_inputs(finding,proposal,expected_subject=finding['subject_commitment'])
    body={k:v for k,v in standing.items() if k!='root'}
    sroot=turn2_commitment('GOORRT.T2.STANDING_PROJECTION.v1',body)
    if standing.get('root')!=sroot: raise BridgeRefusal('GRAMMAR_DRIFT_REFUSED','standing-root')
    expected_finding=turn2_commitment('GOORRT.T2.FINDING.v1',{'claim_root':claim_root,'standing_root':sroot,'proposal_root':proposal['proposal_root'],'snapshot_root':snapshot_root})
    if froot!=expected_finding: raise BridgeRefusal('GRAMMAR_DRIFT_REFUSED','finding-root')
    if finding['standing_floor']!=standing['floor'] or finding['standing_ceiling']!=standing['ceiling']:
        raise BridgeRefusal('PROJECTION_STANDING_INFLATION_REFUSED','finding-standing-mismatch')
    if dict(finding['custody_position'])!=dict(standing['custody']): raise BridgeRefusal('CUSTODY_INSUFFICIENT_REFUSED','finding-custody-mismatch')
    quals=tuple(standing.get('qualifiers',()))
    if standing.get('observability')=='DARK': state='DARK'
    elif 'STALE' in quals or 'DEFEATER_ACTIVE' in quals: state='STALE'
    elif 'CONTESTED' in quals: state='CONTESTED'
    elif 'SUSPENDED' in quals: state='SUSPENDED'
    else: state=standing['floor']
    observable=standing.get('observability')!='DARK' and not bool(standing.get('dark_defeater_roots'))
    return _seal_epistemic(EpistemicPosition(finding['subject_commitment'],state,standing['floor'],standing['ceiling'],snapshot_root,int(standing['custody']['rank']),observable,sroot,standing.get('maximum_claim',''),quals,froot,proot,proposal['burden_profile'],finding['court_version'],True))

REQUIRED_FRONTIER=(
    'subject_commitment','grammar_commitment','current_epoch','receipt_chain_root',
    'active_claim_roots','candidate_claim_roots','branch_roots','obstruction_classes',
    'lawful_next_transition_ids','projection_loss','context_drift','standing_effect','authority_effect'
)

def frontier_from_turn2(frontier:Mapping[str,Any], *, expected_subject:str):
    from .types import VerifiedFrontier
    for k in REQUIRED_FRONTIER:
        if k not in frontier:
            raise BridgeRefusal('UNNAMED_STANDING_TRANSFER_REFUSED',f'frontier-missing:{k}')
    if frontier['subject_commitment'] != expected_subject:
        raise BridgeRefusal('SUBJECT_FIBER_MISMATCH_REFUSED','frontier-subject')
    if frontier['grammar_commitment'] != GRAMMAR_COMMITMENT:
        raise BridgeRefusal('GRAMMAR_DRIFT_REFUSED','frontier-grammar')
    if frontier.get('standing_effect') != 'NONE' or frontier.get('authority_effect') != 'NONE':
        raise BridgeRefusal('UNNAMED_STANDING_TRANSFER_REFUSED','frontier-standing-authority-effect')
    loss=frontier.get('projection_loss')
    if not isinstance(loss,dict) or loss.get('omission_is_declared') is not True:
        raise BridgeRefusal('PROJECTION_LOSS_UNDECLARED_REFUSED','frontier-projection-loss')
    body={k:frontier[k] for k in REQUIRED_FRONTIER}
    root=turn2_commitment('GOORRT.T2.FRONTIER_PROJECTION.v1',body)
    if frontier.get('frontier_root') != root:
        raise BridgeRefusal('GRAMMAR_DRIFT_REFUSED','frontier-root')
    return _seal_frontier(VerifiedFrontier(
        subject_commitment=expected_subject,
        grammar_commitment=GRAMMAR_COMMITMENT,
        current_epoch=int(frontier['current_epoch']),
        receipt_chain_root=str(frontier['receipt_chain_root']),
        active_claim_roots=tuple(frontier['active_claim_roots']),
        candidate_claim_roots=tuple(frontier['candidate_claim_roots']),
        branch_roots=tuple(frontier['branch_roots']),
        obstruction_classes=tuple(frontier['obstruction_classes']),
        lawful_next_transition_ids=tuple(frontier['lawful_next_transition_ids']),
        projection_loss=dict(loss),
        context_drift=bool(frontier['context_drift']),
        source_frontier_root=root,
        source_verified=True,
    ))
