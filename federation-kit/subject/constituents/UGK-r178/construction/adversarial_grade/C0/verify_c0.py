#!/usr/bin/env python3
import json, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent
load=lambda p: json.loads((ROOT/p).read_text(encoding='utf-8'))
model=load('model/GOVERNED-MODEL-CANDIDATE.json')
verdict=load('model/MODEL-CORRESPONDENCE-VERDICT.json')
goml=load('model/GOML-DOMAIN-MODEL.json')
ceir=load('model/CEIR-REALIZATION-OBLIGATIONS.json')
trace=load('MODEL-REALIZATION-TRACEABILITY.json')
bind=load('C0-SOURCE-BINDINGS.json')
fail=[]
def chk(ok,msg):
    if not ok: fail.append(msg)
chk(model.get('standing')=='PROPOSED_ZERO_STANDING','model standing not zero')
chk(all(v is False for v in model.get('directive',{}).values()),'model directive grants authority/effects')
chk(verdict.get('outcome')=='CGSOS_GOORRT_CORRESPONDENCE_PASS_ZERO_STANDING','correspondence not zero-standing PASS')
chk(verdict.get('standing_effect')=='NONE','correspondence has standing effect')
inv=set(goml.get('invariants',[]))
mapids={'AG_'+x['invariant_id'][3:].replace('-','_') if x['invariant_id'].startswith('AG-') else x['invariant_id'] for x in []}
# Traceability IDs are compact AG-...; bind by the first AG family/code prefix in GOML strings.
expected={
 'AG-CLAIM-01','AG-CRYPTO-01','AG-CRYPTO-02','AG-CANON-01','AG-CANON-02','AG-AUTH-01','AG-AUTH-02','AG-EXEC-01','AG-EXEC-02','AG-EFFECT-01','AG-ENV-01','AG-VERIFY-01','AG-SYNC-01','AG-SYNC-02','AG-EVID-01','AG-EVID-02'}
observed={x.get('invariant_id') for x in trace.get('mappings',[])}
chk(observed==expected,f'traceability invariant set mismatch: {sorted(observed^expected)}')
chk(len(inv)==16,'GOML adversarial invariant count != 16')
for req in ('MODIFY_UGK_LAW','MODIFY_UGK_SCHEMA','MODIFY_UGK_LEGEND','MODIFY_UGK_RUNTIME','MINT_R174','DECLARE_V020_RELEASED','DECLARE_ADVERSARIAL_GRADE','RATIFY_MODEL'):
    chk(req in ceir.get('forbidden_effects',[]),f'CEIR missing forbidden effect {req}')
chk(bind['ugk_baseline']['sha256']=='b424f690220077526ec9ebcf6037bf1b2ba3f64005a3383dc2681ddf4e4aec7d','r173 binding mismatch')
chk(bind['authority_boundary']['r174_mint_authorized'] is False,'r174 mint authority unexpectedly true')
chk(bind['authority_boundary']['v020_ratification_authorized'] is False,'v0.2.0 ratification authority unexpectedly true')
if fail:
    print('C0 SELF-CHECK: FAIL')
    for x in fail: print(' -',x)
    sys.exit(1)
print('C0 SELF-CHECK: PASS')
print('model_commitment:',model['model_commitment'])
print('traceability_mappings:',len(trace['mappings']))
print('claim_disposition: NOT_ESTABLISHED')
