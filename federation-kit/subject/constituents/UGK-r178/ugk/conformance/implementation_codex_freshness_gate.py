"""PED-S-02 Implementation Codex exact-frame/concept-coverage gate. GATE_GROUP = "structural"""
from __future__ import annotations
from pathlib import Path
from ugk.conformance import NOT_ESTABLISHED
from ugk.implementation_codex import codex_path, load_entries

def _root(): return Path(__file__).resolve().parents[2]

def _ref_ok(root, ref, inv, adr):
    if ref.startswith('invariant:'): return ref.split(':',1)[1] in inv
    if ref.startswith('adr:'): return ref.split(':',1)[1] in adr
    if ref.startswith(('file:','doc:')): return (root/ref.split(':',1)[1]).exists()
    if ref.startswith('release:'): return True
    return False

def run():
    root=_root(); path=codex_path(root)
    if not path.exists(): return NOT_ESTABLISHED,'IMPLEMENTATION_CODEX.md absent'
    from ugk.self_description import CONCEPTS,current_frame
    from ugk.invariants import INVARIANT_REGISTRY
    from ugk.adr import ADR_REGISTRY
    frame=current_frame()['frame_id']; fails=[]; projection_absent=not (root/'ugk/projections').exists()
    try: entries=load_entries(root)
    except Exception as e: return False,f'Implementation Codex parse failed: {e}'
    expected={c.concept_id for c in CONCEPTS}
    modeled={cid:e for cid,e in entries.items() if e.get('modeled_current_concept')}
    if set(modeled)!=expected:
        fails.append(f'modeled concept coverage mismatch missing={sorted(expected-set(modeled))} extra={sorted(set(modeled)-expected)}')
    common=('concept_id','concept_name','status','role_in_substrate','what_it_is_not','instantiates','source_refs','implementation_surfaces','related','agent_operational_rule','common_failure_mode','freshness_owner','claim_ceiling')
    for cid,e in modeled.items():
        for k in common:
            if k not in e: fails.append(f'{cid}: missing {k}')
        if e.get('last_verified_frame')!=frame: fails.append(f'{cid}: stale frame')
        if not e.get('source_refs'): fails.append(f'{cid}: no source refs')
        for r in e.get('source_refs',[]):
            if projection_absent and r.startswith(('file:','doc:')) and r.split(':',1)[1].startswith('ugk/projections'):
                continue
            if not _ref_ok(root,r,set(INVARIANT_REGISTRY),set(ADR_REGISTRY)): fails.append(f'{cid}: unresolved {r}')
        for sp in e.get('implementation_surfaces',[]):
            if projection_absent and sp.startswith('ugk/projections'):
                continue
            if not (root/sp).exists(): fails.append(f'{cid}: missing surface {sp}')
    if fails: return False,'; '.join(fails[:10])+(f'; +{len(fails)-10} more' if len(fails)>10 else '')
    if projection_absent: return NOT_ESTABLISHED,'IMPLEMENTATION_CODEX exact-frame projection-source verification unavailable: removable ugk/projections intentionally absent'
    return True,f'IMPLEMENTATION_CODEX exact-frame fresh: {len(modeled)} modeled current concepts; {len(entries)-len(modeled)} supplemental legacy entries'
if __name__=='__main__':
    s,d=run(); print(('PASS' if s is True else 'N/EST' if s==NOT_ESTABLISHED else 'FAIL'),d); raise SystemExit(0 if s is not False else 1)
