#!/usr/bin/env python3
from __future__ import annotations
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
REFUSAL_CLASSES={
'missing_role_owner','unknown_erasure','gap_erasure','effect_ceiling_omitted','activation_true','execution_capability_added','standing_increase',
'projection_promoted_to_canonical','decode_promoted_to_continuity','smaller_promoted_to_equivalence','missing_key_table','missing_string_table',
'missing_csil_binding','wrong_binding_hash','wrong_semcrys_legend','human_reconstruction','archive_missing_manifest','archive_missing_canonical',
'archive_entry_hash_mismatch','mcir_admission_claim','gmb_standing_transfer','full_effect_activation','current_authority_from_receipt','role_collapse',
}
ADMIT_CLASSES={'normalized_exact_syntax','csil_exact_syntax','semcrys_exact_syntax','archive_exact_syntax','human_display_only','candidate_csil_binding_scoped','continuity_deferred','mcir_deferred'}
def decide(case,families):
    c=case['class']
    if c=='valid_record_family': return 'ADMIT' if case.get('input',{}).get('family') in families else 'REFUSE'
    if c in REFUSAL_CLASSES: return 'REFUSE'
    if c in ADMIT_CLASSES: return 'ADMIT'
    return 'REFUSE_UNKNOWN_CASE_CLASS'
def main():
    vectors=json.loads((ROOT/'vectors/SRC12_CONFORMANCE_VECTORS.json').read_text(encoding='utf-8'))
    families={x['family'] for x in json.loads((ROOT/'data/SRC12_RECORD_FAMILY_REGISTRY.json').read_text(encoding='utf-8'))['record_families']}
    results=[]
    for case in vectors['cases']:
        got=decide(case,families); results.append({'case_id':case['case_id'],'expected':case['expected'],'observed':got,'status':'PASS' if got==case['expected'] else 'FAIL'})
    out={'schema':'goorrt.src12.vector_result.v0.1','status':'PASS' if all(x['status']=='PASS' for x in results) else 'FAIL','case_count':len(results),'pass_count':sum(x['status']=='PASS' for x in results),'results':results}
    print(json.dumps(out,indent=2,sort_keys=True)); return 0 if out['status']=='PASS' else 1
if __name__=='__main__': raise SystemExit(main())
