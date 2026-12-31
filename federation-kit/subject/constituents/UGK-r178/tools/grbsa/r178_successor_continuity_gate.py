#!/usr/bin/env python3
"""Static/freeze-time r178 continuity declaration gate (no archive self-hash claim)."""
from __future__ import annotations
import json,re,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];
if str(ROOT) not in sys.path: sys.path.insert(0,str(ROOT))
R177_SHA='2510f1f750b3a17ca0feb91399e0991d02aba029b11007f834d9c0a9bf11058c'; LINK='r177->r178'
EXPECTED={'law_hash':'9e3cc389d9ad28c8f17d1ebd305bebb62ea86e5fc067ed44be5482d3d9abeedf','legend_hash':'d54c8ca2e5a111f513b9da80800679440ac7c2a4ce2fb52cae03f3b8d558d7ba','schema_hash':'69ead67c6245d72be122ecc8c5bab3bc40360898ac4174695f14e9dda2ed86bf','amendment_head':'f2497dabeff53a6decf19a96bf0b7bd7d59f7a9cb278e9b42cb2cfa21dd10939'}
def run(root:Path=ROOT):
    f=[]; txt=(root/'RELEASE.txt').read_text(); m=re.search(r'^release:\s+(r\d+)\b',txt,re.M)
    if not m or m.group(1)!='r178': f.append('RELEASE_IDENTITY_NOT_R178')
    if 'PUBLICATION_STANDING_EXTERNAL' not in txt: f.append('PUBLICATION_STANDING_BOUNDARY_MISSING')
    sys.path.insert(0,str(root/'tools/grbsa')); import r178_successor_surface
    der=r178_successor_surface.derive(root); reg=json.loads((root/'tools/grbsa/continuity_surfaces.json').read_text()); spec=reg.get('links',{}).get(LINK)
    # Historical backfill coherence: once r177 is minted, the prior r176->r177
    # candidate digest must equal this link's exact r177 baseline. This prevents a
    # perpetually-null historical frontier after external mint custody is known.
    prior=reg.get('links',{}).get('r176->r177',{})
    if prior.get('candidate_sha256') != R177_SHA: f.append('R177_HISTORICAL_CANDIDATE_BACKFILL_MISSING')
    if (not spec) or prior.get('candidate_sha256') != spec.get('baseline_sha256'): f.append('SUCCESSOR_HASH_CHAIN_BACKFILL_MISMATCH')
    hist=reg.get('successor_freeze_contract',{})
    if hist.get('superseded_for_current_release_by') != 'tools/grbsa/r178_successor_continuity_gate.py': f.append('R177_HISTORICAL_FREEZE_SUPERSESSION_MARKER_MISSING')
    if hist.get('exact_proof_b_status') != 'ESTABLISHED_EXTERNAL_EXACT_BYTES_CONTINUITY_HOLDS': f.append('R177_HISTORICAL_PROOF_DISCHARGE_MISSING')
    if not spec: f.append('R177_R178_LINK_MISSING'); spec={}
    checks=[('baseline_sha256',spec.get('baseline_sha256')==R177_SHA),('amendment_link',spec.get('amendment_link') is False),('moved_legs',spec.get('moved_legs')==[]),('candidate_sha_self_reference',spec.get('candidate_sha256') is None),('substrate_surface',spec.get('substrate_surface')==der['substrate_surface']),('verification_surface',spec.get('verification_surface')==der['verification_surface']),('codex_surface',spec.get('codex_surface')==der['codex_surface'])]
    for k,ok in checks:
        if not ok:f.append('R178_DECLARATION_MISMATCH:'+k)
    # Current frame is explicitly stationary relative to the minted r177 frame.
    try:
        from ugk.self_description import current_frame
        from ugk.storage.store import EXPECTED_SCHEMA_HASH
        from ugk.storage.binding import LEGEND_HASH
        cf=current_frame()
        if cf.get('law_hash')!=EXPECTED['law_hash']:f.append('LAW_MOVED')
        if EXPECTED_SCHEMA_HASH!=EXPECTED['schema_hash']:f.append('SCHEMA_MOVED')
        if LEGEND_HASH!=EXPECTED['legend_hash']:f.append('LEGEND_MOVED')
        if cf.get('amendment_head')!=EXPECTED['amendment_head']:f.append('AMENDMENT_HEAD_MOVED')
    except Exception as e:f.append('FRAME_UNREADABLE:'+type(e).__name__)
    ok=not f; return ok,{'pass':ok,'disposition':'R178_FRAME_STATIONARY_CONTINUITY_DECLARED' if ok else 'REFUSED','failures':f,'predecessor_sha256':R177_SHA,'surface_root':der['surface_root'],'surface_counts':der['counts'],'claim_boundary':'Declaration/governed intent only. Exact observed-diff confinement and Proof Model B over r177+r178 archives remain mandatory before mint.','authority_effect':'NONE','standing_effect':'NONE'}
def main():
    ok,r=run();print(json.dumps(r,indent=2,sort_keys=True));return 0 if ok else 1
if __name__=='__main__': raise SystemExit(main())
