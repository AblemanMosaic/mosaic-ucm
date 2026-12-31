from __future__ import annotations
from dataclasses import asdict
from typing import Iterable
from .canonical import commitment
from .types import AuthorityGrant, AuthorityDefeater, AuthorityPosition, EFFECT_RANK
from .verification import _seal_authority

AUTHORITY_OPS = {"authority_grant_record","authority_defeater_record"}

def _params(receipt):
    p = receipt.parameters or {}
    return p.get("joint_record", p)

def authority_events_from_receipts(receipts) -> tuple[list[AuthorityGrant], list[AuthorityDefeater]]:
    grants=[]; defeaters=[]
    for r in receipts:
        if getattr(r,'failed',False): continue
        p=_params(r)
        if r.op == 'authority_grant_record': grants.append(AuthorityGrant(**p))
        elif r.op == 'authority_defeater_record': defeaters.append(AuthorityDefeater(**p))
    return grants, defeaters

def reconstruct_authority(receipts, *, subject_commitment:str, grantee:str, jurisdiction:str, op:str, current_epoch:int, requested_effect_class:str) -> AuthorityPosition:
    grants, defeaters = authority_events_from_receipts(receipts)
    relevant=[]; active=[]; dark=[]
    for g in grants:
        if g.subject_commitment != subject_commitment or g.grantee != grantee or g.jurisdiction != jurisdiction: continue
        if op not in g.allowed_ops and '*' not in g.allowed_ops: continue
        if g.expires_epoch is not None and current_epoch > g.expires_epoch: continue
        ds=[d for d in defeaters if d.grant_id==g.grant_id and d.predicate_commitment==g.revocation_predicate_commitment]
        if any(d.active for d in ds):
            active.extend(d.root for d in ds if d.active); continue
        if not g.revocation_observable or any(not d.observable for d in ds):
            dark.append(g.root); continue
        if EFFECT_RANK[g.effect_ceiling] < EFFECT_RANK[requested_effect_class]: continue
        relevant.append(g)
    fiber_grants=[g for g in grants if g.subject_commitment==subject_commitment and g.grantee==grantee and g.jurisdiction==jurisdiction and (op in g.allowed_ops or '*' in g.allowed_ops)]
    fiber_grant_ids={g.grant_id for g in fiber_grants}
    fiber_defeaters=[d for d in defeaters if d.grant_id in fiber_grant_ids]
    state_body={
      'subject_commitment':subject_commitment,'grantee':grantee,'jurisdiction':jurisdiction,'op':op,
      'current_epoch':current_epoch,'grant_roots':sorted(g.root for g in fiber_grants),
      'defeater_roots':sorted(d.root for d in fiber_defeaters),
    }
    epoch_root=commitment('UGK.T3.AUTHORITY_EPOCH.v1',state_body)
    authorized=bool(relevant)
    ceiling=min((g.effect_ceiling for g in relevant), key=lambda x:EFFECT_RANK[x], default='PURE')
    refusal=None
    if not authorized:
        if active: refusal='AUTHORITY_STALE_REFUSED'
        elif dark: refusal='AUTHORITY_REVOCATION_DARK_REFUSED'
        else: refusal='AUTHORITY_STALE_REFUSED'
    return _seal_authority(AuthorityPosition(subject_commitment,grantee,jurisdiction,current_epoch,epoch_root,authorized,authorized,ceiling,not bool(dark),tuple(sorted(g.root for g in relevant)),tuple(sorted(active)),tuple(sorted(dark)),refusal,True))
