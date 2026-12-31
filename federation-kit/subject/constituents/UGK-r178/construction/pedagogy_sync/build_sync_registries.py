#!/usr/bin/env python3
from __future__ import annotations
import hashlib,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path: sys.path.insert(0,str(ROOT))
def sha(rel): return hashlib.sha256((ROOT/rel).read_bytes()).hexdigest()
def canon(v): return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()
def dcommit(domain,v): return hashlib.sha256(domain.encode()+b'\0'+canon(v)).hexdigest()
# T11 carries C0/adversarial protection forward without rewriting T10 history.
t10=json.load(open(ROOT/'construction/adversarial_grade/T10/PROTECTED-SURFACE-REGISTRY.json'))
t11={k:v for k,v in t10.items() if k!='registry_commitment'}
t11['schema']='ugk.adversarial-grade.protected-surface-registry.v10'; t11['baseline_turn']='T11'; t11['baseline_release']='UNASSIGNED'; t11['baseline_version']='0.2.0'
t11['authorization_ref']='construction/pedagogy_sync/AMENDMENT-31-ADMISSION.json'; t11['claim_disposition']='AMENDMENT_31_SELF_DESCRIPTION_SRSA_SYNC_ESTABLISHED_RELEASE_IDENTITY_UNASSIGNED'; t11['release_enforced']=True
new_global=['ugk/invariants.py','ugk/adr.py','ugk/amendment_ledger.json','ugk/core/srsa.py','ugk/self_description.py','ugk/cli.py','ugk/conformance/srsa_vector_gate.py','ugk/conformance/self_description_congruence_gate.py','ugk/conformance/run_gates_batch.py','tools/adversarial/release_sync_gate.py','tools/adversarial/model_realization_sync.py','tools/adversarial/pedagogy_sync.py','construction/pedagogy_sync/AMENDMENT-31-ADMISSION.json','construction/pedagogy_sync/build_sync_registries.py','RELEASE.txt','README.md','SKILL.md','GLOSSARY.json','GLOSSARY.md','IMPLEMENTATION_CODEX.md','INVARIANT_TAXONOMY.json','INVARIANT_TAXONOMY.md','ugk/codex/CODEX.md','ugk/codex/CODEX_HASH.txt','docs/CAPABILITY_REGISTER.md','docs/DOCUMENT_REGISTRY.json','docs/index.md','readme_gen.py','docs_index_gen.py','tools/capability_projection_gen.py']
for b in t11['bindings']:
    if b['invariant_id'] in {'AG-SYNC-01','AG-SYNC-02','AG-VERIFY-01','AG-EVID-01','AG-EVID-02'}:
        b['surfaces']=sorted(set(b.get('surfaces',[]))|set(new_global))
reverse={}
for b in t11['bindings']:
    for rel in b.get('surfaces',[]): reverse.setdefault(rel,set()).add(b['invariant_id'])
missing=[r for r in reverse if not (ROOT/r).is_file()]
if missing: raise SystemExit('T11 missing '+repr(missing))
t11['protected_surface_sha256']={r:sha(r) for r in sorted(reverse)}
t11['registry_commitment']=hashlib.sha256(canon({k:v for k,v in t11.items() if k!='registry_commitment'})).hexdigest()
out=ROOT/'construction/adversarial_grade/T11'; out.mkdir(parents=True,exist_ok=True); (out/'README.md').write_text('# T11 — Amendment 31 current-frame protected surfaces\n\nCarries C0/adversarial protected surfaces forward onto the Amendment-31 self-description/SRSA-synchronized frame. T10 remains historical evidence. Release identity remains UNASSIGNED.\n')
# README was created after reverse above; T11 README intentionally not self-hashed.
(out/'PROTECTED-SURFACE-REGISTRY.json').write_text(json.dumps(t11,indent=2,sort_keys=True)+'\n')
# PED realization registry.
ceir=json.load(open(ROOT/'construction/pedagogy_sync/MODEL/COMPILED/CEIR-REALIZATION-OBLIGATIONS.json'))
M={
'PED-31-01':['ugk/invariants.py','ugk/adr.py','ugk/amendment_ledger.json','construction/pedagogy_sync/AMENDMENT-31-ADMISSION.json'],
'PED-31-02':['ugk/self_description.py','ugk/conformance/self_description_congruence_gate.py','tools/capability_projection_gen.py','docs/CAPABILITY_REGISTER.md'],
'PED-31-03':['docs_index_gen.py','docs/DOCUMENT_REGISTRY.json','docs/index.md','docs/provenance/CAPABILITY_REGISTER-v0.1.0.md'],
'PED-31-04':['README.md','SKILL.md','readme_gen.py','docs_index_gen.py','tools/capability_projection_gen.py','ugk/self_description.py'],
'PED-31-05':['ugk/cli.py','ugk/self_description.py','ugk/projections/explain.py','ugk/conformance/self_description_congruence_gate.py'],
'PED-31-06':['ugk/projections/explain.py','ugk/conformance/projection_soundness_gate.py','construction/cgproj/phase2_execution_removability_gate.py','ugk/invariants.py'],
'PED-31-07':['ugk/scale/__init__.py','ugk/self_description.py','ugk/conformance/self_description_congruence_gate.py'],
'PED-31-08':['ugk/self_description.py','ugk/cgp/runner/headless.py','ugk/cgp/ctr/__init__.py','ugk/cgp/esr/registry.py','ugk/core/esa.py','ugk/core/srsa.py','ugk/joint_admission/adjudicator.py','ugk/legitimacy/policy.py','ugk/assurance/asr.py','ugk/integrity','ugk/transport'],
'PED-31-09':['ugk/invariants.py','ugk/core/srsa.py','ugk/conformance/srsa_vector_gate.py'],
'PED-31-10':['ugk/core/srsa.py','ugk/conformance/srsa_vector_gate.py','ugk/invariants.py'],
'PED-31-11':['ugk/self_description.py','ugk/cli.py','ugk/conformance/self_description_congruence_gate.py'],
'PED-31-12':['README.md','readme_gen.py','SKILL.md','docs/CAPABILITY_REGISTER.md'],
}
bind=[]
for o in ceir['correspondence_obligations']:
    rels=[]
    for r in M[o['obligation_id']]:
        p=ROOT/r
        if p.is_dir():
            rels.extend(x.relative_to(ROOT).as_posix() for x in sorted(p.rglob('*.py')) if '__pycache__' not in x.parts)
        elif p.is_file(): rels.append(r)
    rels=sorted(set(rels)); bind.append({'obligation_id':o['obligation_id'],'description':o['description'],'status':'EXACT_BOUND_CURRENT_FRAME','surfaces':[{'path':r,'sha256':sha(r)} for r in rels]})
from ugk.storage.store import EXPECTED_SCHEMA_HASH
from ugk.storage.binding import LEGEND_HASH
reg={'schema':'ugk.pedagogy-sync.protected-surface-registry.v1','status':'ACTIVE_FRAME_EXACT_BOUND','active_law_hash':sha('ugk/invariants.py'),'active_schema_hash':EXPECTED_SCHEMA_HASH,'active_legend_hash':LEGEND_HASH,'active_amendment_head':json.load(open(ROOT/'ugk/amendment_ledger.json'))[-1]['amendment_hash'],'active_invariant_count':__import__('ugk.invariants',fromlist=['INVARIANT_REGISTRY']).INVARIANT_REGISTRY.__len__(),'compiled_obligations_commitment':ceir['commitment'],'obligation_count':len(bind),'bindings':bind,'release_enforced':True,'claim_boundary':'Self-description/capability projections have zero authority effect; discoverable != authorized; dormant/derived statuses are preserved.'}
reg['commitment']=dcommit('UGK.PEDAGOGY_SYNC.PROTECTED_SURFACE_REGISTRY.v1',{k:v for k,v in reg.items() if k!='commitment'})
(ROOT/'construction/pedagogy_sync/PROTECTED-SURFACE-REGISTRY.json').write_text(json.dumps(reg,indent=2,sort_keys=True)+'\n')
print(json.dumps({'t11_surfaces':len(t11['protected_surface_sha256']),'t11_commitment':t11['registry_commitment'],'ped_obligations':len(bind),'ped_commitment':reg['commitment']},indent=2))
