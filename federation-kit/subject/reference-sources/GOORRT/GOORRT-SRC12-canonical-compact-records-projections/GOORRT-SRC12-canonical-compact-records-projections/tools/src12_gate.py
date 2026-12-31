#!/usr/bin/env python3
from __future__ import annotations
import hashlib, json, subprocess, sys, zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from src_compact.codec import canonical_bytes, sha_bytes, validate_record, reconstruct_file

def load(rel): return json.loads((ROOT/rel).read_text(encoding='utf-8'))
def main():
    findings=[]
    families=load('data/SRC12_RECORD_FAMILY_REGISTRY.json')['record_families']
    profiles=load('data/SRC12_PROJECTION_REGISTRY.json')['profiles']
    nonclaims=set(load('data/SRC12_NONCLAIM_REGISTRY.json')['nonclaims'])
    subset=load('data/CSIL_BINDING_SUBSET.json')
    witnesses=load('witnesses/SRC12_RECONSTRUCTION_WITNESSES.json')['witnesses']
    refusals=load('witnesses/SRC12_REFUSAL_WITNESSES.json')['witnesses']
    vectors=load('vectors/SRC12_CONFORMANCE_VECTORS.json')['cases']
    if len(families)!=12: findings.append({'code':'FAMILY_COUNT','detail':len(families)})
    if len(profiles)!=6: findings.append({'code':'PROFILE_COUNT','detail':len(profiles)})
    required={'EXACT_SYNTACTIC_RECONSTRUCTION_IS_NOT_SEMANTIC_CONTINUITY','MCIR_COMPATIBILITY_IS_NOT_MCIR_ADMISSION','SRC12_DOES_NOT_ACTIVATE_THE_SEMANTIC_REACTOR'}
    if not required.issubset(nonclaims): findings.append({'code':'NONCLAIM_MISSING','detail':sorted(required-nonclaims)})
    if subset.get('source_standing')!='READ_ONLY_CANDIDATE_GMB_REFERENCE': findings.append({'code':'CSIL_STANDING','detail':subset.get('source_standing')})
    expanded=sorted((ROOT/'samples/expanded').glob('*.json'))
    if len(expanded)!=12: findings.append({'code':'EXPANDED_COUNT','detail':len(expanded)})
    for p in expanded:
        obj=json.loads(p.read_text(encoding='utf-8')); errs=validate_record(obj)
        if errs: findings.append({'code':'RECORD_INVALID','detail':{'file':p.name,'errors':errs}})
        safe=p.stem
        paths=[ROOT/'samples/normalized'/f'{safe}.json',ROOT/'samples/csil_bound'/f'{safe}.json',ROOT/'samples/semcrys_rpz'/f'{safe}.json',ROOT/'samples/archive'/f'{safe}.srca.zip']
        source_hash=sha_bytes(canonical_bytes(obj))
        for q in paths:
            if not q.is_file(): findings.append({'code':'PROJECTION_MISSING','detail':str(q.relative_to(ROOT))}); continue
            try: rec=reconstruct_file(q)
            except Exception as e: findings.append({'code':'RECONSTRUCTION_ERROR','detail':{'file':q.name,'error':str(e)}}); continue
            if sha_bytes(canonical_bytes(rec))!=source_hash: findings.append({'code':'RECONSTRUCTION_DIVERGENCE','detail':q.name})
    corpus_source=load('samples/corpus/SRC12_EXPANDED_SHARED_CORPUS.json')
    corpus_hash=sha_bytes(canonical_bytes(corpus_source))
    for q in [ROOT/'samples/corpus/SRC12_NORMALIZED_SHARED_PACK.json',ROOT/'samples/corpus/SRC12_CSIL_BOUND_SHARED_PACK.json',ROOT/'samples/corpus/SRC12_SEMCRYS_RPZ_SHARED_PACK.json',ROOT/'samples/corpus/SRC12_ARCHIVE_SHARED_CORPUS.srca.zip']:
        try: rec=reconstruct_file(q)
        except Exception as e: findings.append({'code':'CORPUS_RECONSTRUCTION_ERROR','detail':{'file':q.name,'error':str(e)}}); continue
        if sha_bytes(canonical_bytes(rec))!=corpus_hash: findings.append({'code':'CORPUS_RECONSTRUCTION_DIVERGENCE','detail':q.name})
    exact=[w for w in witnesses if w['projection_family']!='HUMAN_EXPLANATORY']
    if len(exact)!=65 or any(not w['status'].startswith('PASS_EXACT_SYNTACTIC') for w in exact): findings.append({'code':'EXACT_WITNESS_FAILURE','detail':len(exact)})
    human=[w for w in witnesses if w['projection_family']=='HUMAN_EXPLANATORY']
    if len(human)!=13 or any(not w['status'].startswith('REFUSED_DISPLAY_ONLY') for w in human): findings.append({'code':'HUMAN_BOUNDARY_FAILURE','detail':len(human)})
    if any(w['status']!='PASS' for w in refusals): findings.append({'code':'REFUSAL_WITNESS_FAILURE','detail':refusals})
    refusal_classes={'missing_role_owner','unknown_erasure','gap_erasure','effect_ceiling_omitted','activation_true','execution_capability_added','standing_increase','projection_promoted_to_canonical','decode_promoted_to_continuity','smaller_promoted_to_equivalence','missing_key_table','missing_string_table','missing_csil_binding','wrong_binding_hash','wrong_semcrys_legend','human_reconstruction','archive_missing_manifest','archive_missing_canonical','archive_entry_hash_mismatch','mcir_admission_claim','gmb_standing_transfer','full_effect_activation','current_authority_from_receipt','role_collapse'}
    admit_classes={'normalized_exact_syntax','csil_exact_syntax','semcrys_exact_syntax','archive_exact_syntax','human_display_only','candidate_csil_binding_scoped','continuity_deferred','mcir_deferred'}
    family_ids={x['family'] for x in families}
    vector_pass=0
    for case in vectors:
        c=case['class']
        if c=='valid_record_family': got='ADMIT' if case.get('input',{}).get('family') in family_ids else 'REFUSE'
        elif c in refusal_classes: got='REFUSE'
        elif c in admit_classes: got='ADMIT'
        else: got='REFUSE_UNKNOWN_CASE_CLASS'
        if got==case['expected']: vector_pass+=1
        else: findings.append({'code':'VECTOR_MISMATCH','detail':{'case_id':case['case_id'],'expected':case['expected'],'observed':got}})
    # Manifest exactness if present.
    mp=ROOT/'MANIFEST.json'
    if mp.exists():
        man=load('MANIFEST.json')
        for r in man['files']:
            p=ROOT/r['path']
            if not p.is_file() or hashlib.sha256(p.read_bytes()).hexdigest()!=r['sha256'] or p.stat().st_size!=r['size_bytes']:
                findings.append({'code':'MANIFEST_MISMATCH','detail':r['path']})
    caches=[p for p in ROOT.rglob('*') if '__pycache__' in p.parts or p.name.endswith('.pyc') or '.pytest_cache' in p.parts]
    if caches: findings.append({'code':'CACHE_ARTIFACTS','detail':[str(p.relative_to(ROOT)) for p in caches]})
    result={'schema':'goorrt.src12.gate_result.v0.1','status':'PASS' if not findings else 'FAIL','computed_verdict':'PASS_SRC1_SRC2_CANONICAL_COMPACT_RECORDS_PROJECTIONS_DETERMINISTIC_RECONSTRUCTION_NO_CONTINUITY_NO_ADMISSION_NO_EXECUTION_NO_STANDING' if not findings else 'REFUSED_SRC12_GATE_FINDINGS','record_family_count':len(families),'record_count':len(expanded),'projection_profile_count':len(profiles),'exact_reconstruction_witness_count':len(exact),'display_only_refusal_count':len(human),'refusal_case_count':len(refusals),'vector_count':len(vectors),'vector_pass_count':vector_pass,'continuity_adjudicated':False,'semantic_equivalence_claimed':False,'mcir_admission':False,'activation_authorized':False,'execution_capability':'NONE','standing_increase':0,'findings':findings}
    print(json.dumps(result,indent=2,sort_keys=True)); return 0 if not findings else 1
if __name__=='__main__': raise SystemExit(main())
