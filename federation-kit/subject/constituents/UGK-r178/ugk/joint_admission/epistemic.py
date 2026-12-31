from __future__ import annotations
from .canonical import commitment
from .types import EpistemicPosition
from .verification import _seal_epistemic_chain
from .constants import TURN2_SEMANTIC_COURT_VERSION, TURN2_SEMANTIC_IMPLEMENTATION_ROOT, TURN2_REALIZED_COURT_REGISTRY_COMMITMENT

class EpistemicReconstructionRefusal(Exception):
    def __init__(self, code:str, detail:str=''):
        self.code=code; self.detail=detail
        super().__init__(f'{code}:{detail}')

def _joint_record(receipt):
    p=getattr(receipt,'parameters',None) or {}
    return p.get('joint_record',p)

def reconstruct_epistemic(receipts, *, subject_commitment:str, claim_id:str) -> EpistemicPosition:
    relevant=[]
    for r in receipts:
        if getattr(r,'failed',False) or getattr(r,'op',None)!='semantic_transition_record':
            continue
        rec=_joint_record(r)
        if rec.get('subject_commitment')==subject_commitment and rec.get('claim_id')==claim_id:
            relevant.append((r,rec))
    if not relevant:
        raise EpistemicReconstructionRefusal('COURT_REQUIRED_REFUSED','no-governed-semantic-transition')
    r,rec=relevant[-1]
    required=(
        'admitted_floor','admitted_ceiling','epistemic_state','maximum_claim',
        'source_finding_root','source_standing_projection_root','source_transition_proposal_root',
        'source_semantic_epoch_root','court_version','court_implementation_commitment','court_registry_commitment','custody_rank','defeaters_observable',
        'qualifiers','burden_profile','standing_effect','authority_effect'
    )
    missing=[k for k in required if k not in rec]
    if missing:
        raise EpistemicReconstructionRefusal('GRAMMAR_DRIFT_REFUSED','semantic-transition-missing:'+','.join(missing))
    if rec.get('authority_effect')!='NONE':
        raise EpistemicReconstructionRefusal('UNNAMED_STANDING_TRANSFER_REFUSED','semantic-authority-effect')
    chain_basis=[]
    for rr,rrr in relevant:
        chain_basis.append({
            'receipt_hash':getattr(rr,'h_r',''),
            'source_semantic_epoch_root':rrr.get('source_semantic_epoch_root',''),
            'court_version':rrr.get('court_version',''),
            'court_implementation_commitment':rrr.get('court_implementation_commitment',''),
            'court_registry_commitment':rrr.get('court_registry_commitment',''),
        })
    epoch_root=commitment('UGK.T4.EPISTEMIC_CHAIN_EPOCH.v1',{
        'subject_commitment':subject_commitment,'claim_id':claim_id,'events':chain_basis})
    current_court=(
        rec['court_version']==TURN2_SEMANTIC_COURT_VERSION
        and rec['court_implementation_commitment']==TURN2_SEMANTIC_IMPLEMENTATION_ROOT
        and rec['court_registry_commitment']==TURN2_REALIZED_COURT_REGISTRY_COMMITMENT
    )
    floor=str(rec['admitted_floor']); ceiling=str(rec['admitted_ceiling'])
    state=str(rec['epistemic_state']); maximum_claim=str(rec['maximum_claim'])
    qualifiers=set(rec.get('qualifiers',()))
    if not current_court:
        order=('UNKNOWN','SPECULATIVE','SUPPORTED','ESTABLISHED')
        floor='UNKNOWN'
        ceiling=order[max(0,order.index(ceiling)-1)] if ceiling in order else 'UNKNOWN'
        state='STALE'; qualifiers.add('STALE')
        maximum_claim='STALE_COURT_CANNOT_REFRESH_STANDING'
    return _seal_epistemic_chain(EpistemicPosition(
        subject_commitment=subject_commitment,
        state=state,floor=floor,ceiling=ceiling,
        epoch_root=epoch_root,custody_rank=int(rec['custody_rank']),
        defeaters_observable=bool(rec['defeaters_observable']),projection_root=str(rec['source_standing_projection_root']),
        maximum_claim=maximum_claim,qualifiers=tuple(sorted(qualifiers)),
        semantic_finding_root=str(rec['source_finding_root']),transition_proposal_root=str(rec['source_transition_proposal_root']),
        burden_profile=str(rec['burden_profile']),source_court_version=str(rec['court_version']),source_verified=True))
