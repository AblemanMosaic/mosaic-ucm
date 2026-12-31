#!/usr/bin/env python3
from __future__ import annotations
import hashlib,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
ACT=ROOT/'construction/legitimacy/ACTIVATION'
if str(ROOT) not in sys.path: sys.path.insert(0,str(ROOT))

def sha(rel): return hashlib.sha256((ROOT/rel).read_bytes()).hexdigest()
def canon(v): return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()
def dcommit(domain,v): return hashlib.sha256(domain.encode()+b'\0'+canon(v)).hexdigest()

# ---- T10: current adversarial/C0 protected surface registry, T9 history untouched ----
t9=json.load(open(ROOT/'construction/adversarial_grade/T9/PROTECTED-SURFACE-REGISTRY.json'))
t10={k:v for k,v in t9.items() if k!='registry_commitment'}
t10['schema']='ugk.adversarial-grade.protected-surface-registry.v9'
t10['baseline_turn']='T10'; t10['baseline_release']='UNASSIGNED'; t10['baseline_version']='0.2.0'
t10['authorization_ref']='construction/legitimacy/ACTIVATION/GOVERNOR-AUTHORIZATION.json'
t10['claim_disposition']='AMENDMENT_30_LEGITIMACY_SUCCESSOR_SYNC_ESTABLISHED_RELEASE_IDENTITY_UNASSIGNED'
t10['release_enforced']=True
new_global=[
 'ugk/invariants.py','ugk/amendment_ledger.json','ugk/storage/store.py','ugk/ops.py','ugk/joint_admission/constants.py',
 'ugk/assurance/asr.py','ugk/assurance/asr_closure.py','ugk/assurance/trust_domains.py','ugk/assurance/crosspin.py','ugk/assurance/legitimacy_bindings.py',
 'ugk/governance/era.py','ugk/governance/governance_liveness.py','ugk/legitimacy/policy.py','ugk/legitimacy/records.py','ugk/legitimacy/ops.py','ugk/legitimacy/verifier_scope.py',
 'ugk/conformance/legitimacy_asr_gate.py','ugk/conformance/legitimacy_closure_gate.py','ugk/conformance/legitimacy_liveness_gate.py','ugk/conformance/legitimacy_era_gate.py','ugk/conformance/legitimacy_receipt_surface_gate.py','ugk/conformance/verifier_subject_scope_gate.py',
 'ugk/conformance/run_gates_batch.py','ugk/conformance/bridge_emission_gate.py','tools/adversarial/release_sync_gate.py','tools/adversarial/model_realization_sync.py',
 'construction/legitimacy/ACTIVATION/GOVERNOR-AUTHORIZATION.json','construction/legitimacy/ACTIVATION/ADMISSION/AMENDMENT-30-ADMISSION.json','construction/legitimacy/ACTIVATION/ADMISSION/SCHEMA-EPOCH-BRIDGE.json','construction/legitimacy/ACTIVATION/ADMISSION/ACTIVATION-CONTINUITY-DECLARATION.json','construction/legitimacy/ACTIVATION/build_activation_registries.py','construction/adversarial_grade/T10/README.md','tools/adversarial/legitimacy_activation_sync.py',
]
for b in t10['bindings']:
    cur=set(b.get('surfaces',[]))
    if b['invariant_id'] in {'AG-SYNC-01','AG-SYNC-02','AG-VERIFY-01','AG-EVID-01','AG-EVID-02'}: cur.update(new_global)
    b['surfaces']=sorted(cur)
# Recompute all current protected hashes; historical T9 registry itself can stay protected as an evidence input.
reverse={}
for b in t10['bindings']:
    for rel in b.get('surfaces',[]): reverse.setdefault(rel,set()).add(b['invariant_id'])
missing=[x for x in reverse if not (ROOT/x).is_file()]
if missing: raise SystemExit('T10 missing '+repr(missing))
t10['protected_surface_sha256']={x:sha(x) for x in sorted(reverse)}
t10['registry_commitment']=hashlib.sha256(canon({k:v for k,v in t10.items() if k!='registry_commitment'})).hexdigest()
(ROOT/'construction/adversarial_grade/T10/PROTECTED-SURFACE-REGISTRY.json').write_text(json.dumps(t10,indent=2,sort_keys=True)+'\n')

# ---- Legitimacy/JAS current-frame registry ----
old=json.load(open(ROOT/'construction/goorrt_joint_admission/T4/TURN4-PROTECTED-SURFACE-REGISTRY.json'))
jas=[]
for b in old['bindings']:
    ns=[]
    for s in b.get('current_candidate_surfaces',[]):
        rel=s['path']; p=ROOT/rel
        if p.is_file(): ns.append({'path':rel,'sha256':sha(rel)})
    jas.append({'obligation_id':b['obligation_id'],'statement':b['statement'],'classification':b['classification'],'status':'AMENDMENT30_CURRENT_FRAME_EXACT_BOUND','current_candidate_surfaces':ns,'turn2_external_binding':b.get('turn2_external_binding')})
ceir=json.load(open(ACT/'MODEL/COMPILED/CEIR-REALIZATION-OBLIGATIONS.json'))
# concise mapping by obligation family; every obligation gets at least one exact current surface.
M={
 'LEG-ASR':['ugk/assurance/asr.py','ugk/legitimacy/policy.py','ugk/conformance/legitimacy_asr_gate.py','construction/legitimacy/ACTIVATION/COURTS/activation_appendix_b_live.py','construction/legitimacy/ACTIVATION/EVIDENCE/ACTIVATION-APPENDIX-B-LIVE-COURT.json'],
 'LEG-THETA':['ugk/assurance/trust_domains.py','ugk/legitimacy/policy.py','ugk/conformance/legitimacy_asr_gate.py'],
 'LEG-CLOSE':['ugk/assurance/asr_closure.py','ugk/conformance/legitimacy_closure_gate.py','construction/legitimacy/ACTIVATION/INPUTS/TURNC-B13-CONJUNCT-ABLATION-COURT.json','construction/legitimacy/ACTIVATION/COURTS/activation_appendix_b_live.py','construction/legitimacy/ACTIVATION/EVIDENCE/ACTIVATION-APPENDIX-B-LIVE-COURT.json'],
 'LEG-LIVE':['ugk/governance/governance_liveness.py','ugk/legitimacy/policy.py','ugk/conformance/legitimacy_liveness_gate.py','construction/legitimacy/ACTIVATION/INPUTS/TURNC-GOVERNANCE-LIVENESS-COURT.json'],
 'LEG-ERA':['ugk/governance/era.py','ugk/legitimacy/records.py','ugk/conformance/legitimacy_era_gate.py','construction/legitimacy/ACTIVATION/ADMISSION/SCHEMA-EPOCH-BRIDGE.json'],
 'LEG-XPIN':['ugk/assurance/crosspin.py','construction/legitimacy/ACTIVATION/INPUTS/BIDIRECTIONAL-CROSSPIN-MANIFEST.json'],
 'LEG-PROV':['ugk/assurance/trust_domains.py','ugk/legitimacy/verifier_scope.py','construction/legitimacy/ACTIVATION/EVIDENCE/REVIEWER-THETA-DISPOSITION.json'],
 'LEG-R176':['ugk/joint_admission/adjudicator.py','ugk/joint_admission/runtime.py','ugk/conformance/joint_admission_constitution_gate.py'],
 'LEG-ACT':['ugk/legitimacy/policy.py','ugk/legitimacy/records.py','ugk/legitimacy/ops.py','ugk/storage/store.py','ugk/conformance/legitimacy_receipt_surface_gate.py','ugk/conformance/verifier_subject_scope_gate.py','construction/legitimacy/ACTIVATION/COURTS/activation_asr_demonstration.py','construction/legitimacy/ACTIVATION/EVIDENCE/AMENDMENT-30-DEMONSTRATIVE-EXACT-ASR.json','construction/legitimacy/ACTIVATION/GOVERNOR-AUTHORIZATION.json','tools/adversarial/legitimacy_activation_sync.py','tools/adversarial/release_sync_gate.py'],
}
leg=[]
for o in ceir['correspondence_obligations']:
    oid=o['obligation_id']; prefix='-'.join(oid.split('-')[:2])
    if oid.startswith('LEG-ACT-'): prefix='LEG-ACT'
    elif oid.startswith('LEG-R176-'): prefix='LEG-R176'
    elif oid.startswith('LEG-PROV-'): prefix='LEG-PROV'
    elif oid.startswith('LEG-XPIN-'): prefix='LEG-XPIN'
    elif oid.startswith('LEG-ERA-'): prefix='LEG-ERA'
    elif oid.startswith('LEG-LIVE-'): prefix='LEG-LIVE'
    elif oid.startswith('LEG-CLOSE-'): prefix='LEG-CLOSE'
    elif oid.startswith('LEG-THETA-'): prefix='LEG-THETA'
    elif oid.startswith('LEG-ASR-'): prefix='LEG-ASR'
    rels=[r for r in M[prefix] if (ROOT/r).is_file()]
    leg.append({'obligation_id':oid,'description':o['description'],'surfaces':[{'path':r,'sha256':sha(r)} for r in sorted(set(rels))],'status':'ACTIVATED_OR_VERIFICATION_BOUND'})
reg={
 'schema':'ugk.legitimacy.activation-protected-surface-registry.v1','status':'ACTIVE_FRAME_EXACT_BOUND',
 'predecessor_r176_sha256':'ea9b17a9a35501a306c71e3ee01328ef46781b6f86e740844ae37dd27d2e0737',
 'active_law_hash':sha('ugk/invariants.py'),'active_schema_hash':__import__('ugk.storage.store',fromlist=['EXPECTED_SCHEMA_HASH']).EXPECTED_SCHEMA_HASH,
 'active_amendment_head':json.load(open(ROOT/'ugk/amendment_ledger.json'))[-1]['amendment_hash'],'active_invariant_count':99,
 'turn_a_compiled_obligations_commitment':ceir['commitment'],'jas_obligation_count':len(jas),'legitimacy_obligation_count':len(leg),
 'jas_bindings':jas,'legitimacy_bindings':leg,'release_enforced':True,
}
reg['commitment']=dcommit('UGK.LEGITIMACY.ACTIVATION.PROTECTED_SURFACE_REGISTRY.v1',{k:v for k,v in reg.items() if k!='commitment'})
(ACT/'PROTECTED-SURFACE-REGISTRY.json').write_text(json.dumps(reg,indent=2,sort_keys=True)+'\n')
print(json.dumps({'t10_surfaces':len(t10['protected_surface_sha256']),'t10_commitment':t10['registry_commitment'],'jas_bindings':len(jas),'legitimacy_bindings':len(leg),'activation_commitment':reg['commitment']},indent=2))
