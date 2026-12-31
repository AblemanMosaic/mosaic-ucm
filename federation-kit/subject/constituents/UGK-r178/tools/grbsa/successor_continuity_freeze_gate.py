#!/usr/bin/env python3
"""HISTORICAL r176->r177 successor continuity freeze contract.

This gate remains executable for r177 lineage replay. On a current r178+ tree it
returns a typed superseded disposition and routes reviewers to the release-specific
successor continuity gate instead of false-alarming on its intentionally r177-only
link grammar. It has no current authority/standing effect.
"""
from __future__ import annotations
import json,re,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
if str(ROOT/'tools/grbsa') not in sys.path: sys.path.insert(0,str(ROOT/'tools/grbsa'))
import derive_successor_surface, proof_model_b
R176='ea9b17a9a35501a306c71e3ee01328ef46781b6f86e740844ae37dd27d2e0737'
A30='d2d8fdae24101687e5a30b5e6605fb148726836204ce1752631f152ceced37e6'
A31='f2497dabeff53a6decf19a96bf0b7bd7d59f7a9cb278e9b42cb2cfa21dd10939'

def run(root:Path=ROOT):
    failures=[]
    try:
        reg=json.load(open(root/'tools/grbsa/continuity_surfaces.json'))
        release=(root/'RELEASE.txt').read_text()
    except Exception as e:
        return False,{'pass':False,'disposition':'REFUSED','reason':'CONTINUITY_INPUT_UNREADABLE','failures':[type(e).__name__]}
    links=reg.get('links',{})
    r=links.get('r175->r176',{})
    if r.get('candidate_sha256')!=R176: failures.append('R176_FINAL_DIGEST_NOT_PINNED')
    if r.get('candidate')!='ugk-v0.2.0-r176-GSOL-GOORRT-CONSTITUTIONAL-RELEASE.tar.gz': failures.append('R176_FINAL_FILENAME_NOT_PINNED')
    contract=reg.get('successor_freeze_contract',{})
    if contract.get('schema')!='ugk.grbsa.successor-continuity-freeze-contract.v1': failures.append('FREEZE_CONTRACT_MISSING')
    if contract.get('predecessor',{}).get('archive_sha256')!=R176: failures.append('FREEZE_PREDECESSOR_MISMATCH')
    chain=contract.get('constitutional_transition_chain',[])
    if [x.get('record') for x in chain]!=[30,31]: failures.append('CONSTITUTIONAL_TRANSITION_CHAIN_MISMATCH')
    if len(chain)>=2 and (chain[0].get('amendment_hash')!=A30 or chain[1].get('amendment_hash')!=A31): failures.append('CONSTITUTIONAL_TRANSITION_HASH_MISMATCH')
    m=re.search(r'^release:\s+([^\s]+)',release,re.M)
    identity=m.group(1) if m else None
    # r177-only historical gate: once a later release has its own successor gate,
    # report supersession rather than misreading r176-><current> as the required link.
    if identity and re.fullmatch(r'r\d+',identity) and identity != 'r177':
        successor=root/'tools/grbsa'/f'{identity}_successor_continuity_gate.py'
        if successor.is_file():
            return True,{
                'pass':True,'disposition':'HISTORICAL_SUPERSEDED',
                'historical_link':'r176->r177','current_release_identity':identity,
                'superseded_by':str(successor.relative_to(root)),
                'note':'This gate is retained for r177 replay only; use the current release-specific successor gate.',
                'standing_effect':'NONE','authority_effect':'NONE','failures':[]
            }
    post=[(k,v) for k,v in links.items() if k.startswith('r176->')]
    if identity=='UNASSIGNED':
        if contract.get('status')!='PENDING_GOVERNOR_RELEASE_IDENTITY': failures.append('UNASSIGNED_CONTRACT_STATUS_MISMATCH')
        if post: failures.append('PREMATURE_POST_R176_RELEASE_LINK')
        disposition='PENDING_IDENTITY_FREEZE'
    elif identity and re.fullmatch(r'r\d+',identity):
        label=f'r176->{identity}'
        spec=links.get(label)
        if not spec: failures.append('ASSIGNED_IDENTITY_CONTINUITY_LINK_MISSING')
        else:
            if spec.get('baseline_sha256')!=R176: failures.append('ASSIGNED_LINK_BASELINE_MISMATCH')
            if spec.get('candidate_sha256') is not None: failures.append('SELF_REFERENTIAL_TERMINAL_DIGEST_MUST_REMAIN_EXTERNAL')
            if spec.get('constitutional_transition_records')!=[30,31]: failures.append('ASSIGNED_LINK_TRANSITION_RECORDS_MISMATCH')
            chain_spec=spec.get('amendment_chain') or []
            if spec.get('amendment_chain_schema')!='ugk.grbsa.ordered-amendment-sublinks.v1': failures.append('ASSIGNED_LINK_AMENDMENT_CHAIN_SCHEMA_MISSING')
            if [x.get('record') for x in chain_spec] != [30,31]: failures.append('ASSIGNED_LINK_AMENDMENT_CHAIN_RECORDS_MISMATCH')
            if [x.get('amendment_hash') for x in chain_spec] != [A30,A31]: failures.append('ASSIGNED_LINK_AMENDMENT_CHAIN_HASH_MISMATCH')
            if [sorted(x.get('moved_legs') or []) for x in chain_spec] != [['law_hash','schema_hash'],['law_hash']]: failures.append('ASSIGNED_LINK_AMENDMENT_CHAIN_LEGS_MISMATCH')
            # Local B1-amend replay: reconstruct the predecessor frame from record 30's committed prior
            # schema plus the stationary live LEGEND, admit 30 then 31, and require the composed endpoint
            # to equal the actual r177 frame. No r176 archive bytes are needed for this ledger-link check.
            try:
                led=json.load(open(root/'ugk/amendment_ledger.json'))
                r30=led[29]
                ct=proof_model_b._frame_triad(str(root))
                bt={'law_hash':r30['prior_law_hash'],'legend_hash':ct['legend_hash'],'schema_hash':r30['prior_schema_hash']}
                aok,adetail=proof_model_b._amendment_link(str(root),bt,ct,spec)
                if not aok or not adetail.startswith('AMEND_OK ordered-chain '): failures.append('ASSIGNED_LINK_ORDERED_AMENDMENT_CHAIN_NOT_ADMITTED:'+adetail)
            except Exception as e:
                failures.append('ASSIGNED_LINK_ORDERED_AMENDMENT_CHAIN_UNREADABLE:'+type(e).__name__)
            moved=set(spec.get('moved_legs',[]))
            if not {'law_hash','schema_hash'}.issubset(moved): failures.append('ASSIGNED_LINK_MOVED_LEGS_INCOMPLETE')
            if not spec.get('amendment_link'): failures.append('ASSIGNED_LINK_MUST_BE_AMENDMENT_LINK')
            if spec.get('surface_declaration_status')!='REGENERATED_FROM_MODEL_COMPLETE_GOVERNED_A30_A31_UNION_R177_F1_GEN4': failures.append('ASSIGNED_LINK_SURFACE_DECLARATION_NOT_DERIVED')
            if not spec.get('substrate_surface'): failures.append('ASSIGNED_LINK_SUBSTRATE_SURFACE_EMPTY')
            if not spec.get('verification_surface'): failures.append('ASSIGNED_LINK_VERIFICATION_SURFACE_EMPTY')
            if not spec.get('codex_surface'): failures.append('ASSIGNED_LINK_CODEX_SURFACE_EMPTY')
            if spec.get('observed_diff_confinement')!='REQUIRED_EXTERNAL_EXACT_BYTES': failures.append('ASSIGNED_LINK_OBSERVED_DIFF_POLICY_MISSING')
            if spec.get('observed_diff_tool')!='tools/grbsa/observed_successor_diff.py': failures.append('ASSIGNED_LINK_OBSERVED_DIFF_TOOL_MISSING')
            try:
                dok, dfail, derived = derive_successor_surface.compare(root)
                if not dok: failures.extend('ASSIGNED_LINK_'+x for x in dfail)
                if derived.get('counts') != {'substrate':63,'verification':23,'codex':3,'total':89}: failures.append('ASSIGNED_LINK_DERIVED_COUNTS_UNEXPECTED')
            except Exception as e:
                failures.append('ASSIGNED_LINK_SURFACE_DERIVATION_UNREADABLE:'+type(e).__name__)
        if contract.get('status') not in {'IDENTITY_FROZEN_PENDING_MINT','IDENTITY_FROZEN'}: failures.append('ASSIGNED_CONTRACT_STATUS_MISMATCH')
        disposition='IDENTITY_FROZEN_CONTINUITY_DECLARED' if spec else 'REFUSED'
    else:
        failures.append('RELEASE_IDENTITY_UNPARSABLE')
        disposition='REFUSED'
    ok=not failures
    return ok,{'pass':ok,'disposition':disposition if ok else 'REFUSED','release_identity':identity,'r176_sha256':R176,'constitutional_transition_records':[30,31],'terminal_archive_hash_rule':'EXTERNAL_NOT_SELF_EMBEDDED','failures':failures,'standing_effect':'NONE'}

def main():
    ok,r=run(); print(json.dumps(r,indent=2,sort_keys=True)); return 0 if ok else 1
if __name__=='__main__': raise SystemExit(main())
