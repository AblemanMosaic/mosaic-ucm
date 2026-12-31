"""PED-S-02 Glossary exact-frame/concept-coverage gate. GATE_GROUP = "structural"""
from __future__ import annotations
import importlib.util,json
from pathlib import Path
import ugk
from ugk.conformance import NOT_ESTABLISHED

def _root(): return Path(ugk.__file__).resolve().parent.parent

def run():
    root=_root(); gj=root/'GLOSSARY.json'; gg=root/'glossary_gen.py'
    if not gj.exists() or not gg.exists(): return NOT_ESTABLISHED,'GLOSSARY source/generator absent'
    from ugk.self_description import CONCEPTS,current_frame
    from ugk.invariants import INVARIANT_REGISTRY
    from ugk.adr import ADR_REGISTRY
    frame=current_frame(); fails=[]; projection_absent=not (root/'ugk/projections').exists()
    try: doc=json.loads(gj.read_text(encoding='utf-8'))
    except Exception as e: return False,f'GLOSSARY parse failed: {e}'
    if doc.get('verified_against_frame')!=frame: fails.append('top-level exact frame mismatch')
    if 'not law' not in doc.get('note','').lower(): fails.append('glossary must declare not law')
    terms=doc.get('terms',[]); modeled={e.get('concept_id'):e for e in terms if e.get('concept_id')}
    expected={c.concept_id for c in CONCEPTS}
    if set(modeled)!=expected: fails.append(f'current concept coverage mismatch missing={sorted(expected-set(modeled))} extra={sorted(set(modeled)-expected)}')
    for cid,e in modeled.items():
        if e.get('last_verified_frame')!=frame['frame_id']: fails.append(f'{cid}: stale frame')
        if not e.get('authoritative_sources'): fails.append(f'{cid}: no authoritative sources')
        for ref in e.get('authoritative_sources',[]):
            if ref.startswith('invariant:') and ref.split(':',1)[1] not in INVARIANT_REGISTRY: fails.append(f'{cid}: unresolved {ref}')
            elif ref.startswith('adr:') and ref.split(':',1)[1] not in ADR_REGISTRY: fails.append(f'{cid}: unresolved {ref}')
            elif ref.startswith(('file:','doc:')) and not (root/ref.split(':',1)[1]).exists():
                if projection_absent and ref.split(':',1)[1].startswith('ugk/projections'): continue
                fails.append(f'{cid}: missing {ref}')
        for sp in e.get('implementation_surfaces',[]):
            if not (root/sp).exists():
                if projection_absent and sp.startswith('ugk/projections'): continue
                fails.append(f'{cid}: missing surface {sp}')
    spec=importlib.util.spec_from_file_location('glossary_gen',gg); mod=importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    md=root/'GLOSSARY.md'
    if not md.exists() or md.read_text(encoding='utf-8')!=mod.generate(): fails.append('GLOSSARY.md stale vs source')
    if fails: return False,'GLOSSARY freshness FAIL: '+'; '.join(fails[:10])
    if projection_absent: return NOT_ESTABLISHED,'GLOSSARY exact-frame projection-source verification unavailable: removable ugk/projections intentionally absent'
    return True,f'GLOSSARY exact-frame fresh: {len(terms)} terms; all {len(expected)} modeled current concepts covered'
if __name__=='__main__':
    s,d=run(); print('glossary_freshness_gate:',('PASS' if s is True else 'N/EST' if s==NOT_ESTABLISHED else 'FAIL'),d); raise SystemExit(0 if s is not False else 1)
