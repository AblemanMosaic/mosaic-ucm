from __future__ import annotations
import hashlib, json, pathlib, sys
ROOT=pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT))
T4=ROOT/'construction/goorrt_joint_admission/T4'
EXPECTED={
 'law_hash':'cfda189013a4c339b31006067c43f4a34fc0d9f0528593be1e1410add29d7f20',
 'legend':'d54c8ca2e5a111f513b9da80800679440ac7c2a4ce2fb52cae03f3b8d558d7ba',
 'schema':'82d02279c39d5fa82d6bb18a2a12b0f85cc5210a93502d827a9f89c570327c99',
 'amendment':'476bf5b85b4e5fcf1a0262cd48ff16a1209b8419c8aff58499b7d4e39777ac5a',
 'turn2':'44995e6e682c8c3f22fc70811062c4552f4d10034f2c5e74d72305416b4724a0',
 'turn3':'a5d8ca801b111d7fc85e27ec715ed702d6c95f64c6ce834f597cd4235e491f93',
}
DOMAINS={
 'MODEL-CHECK-REPORT.json':'UGK.T4.MODEL_CHECK_EVIDENCE.v1',
 'CALIBRATION-REFERENCE-REPORT.json':'UGK.T4.CALIBRATION_REFERENCE_EVIDENCE.v1',
 'PROJECTION-REFERENCE-REPORT.json':'UGK.T4.PROJECTION_REFERENCE_EVIDENCE.v1',
 'REFUSAL-CONSISTENCY-REPORT.json':'UGK.T4.REFUSAL_CONSISTENCY_EVIDENCE.v1',
 'TURN3-DEFECT-SUPERSESSION-DISPOSITION.json':'UGK.T4.TURN3_SUPERSESSION.v1',
 'TURN4-PROTECTED-SURFACE-REGISTRY.json':'UGK.T4.PROTECTED_SURFACE_REGISTRY.v1',
 'TURN4-SYNC-COURT.json':'UGK.T4.INTEGRATED_SYNC_COURT.v1',
 'TURN4-ATTACK-COURT.json':'UGK.T4.ATTACK_COURT.v2',
}
def sha(p): return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
def commit(domain, body):
 raw=json.dumps(body,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()
 return hashlib.sha256(domain.encode()+b'\0'+raw).hexdigest()
checks=[]
def ck(name, ok, detail=''):
 checks.append((name,bool(ok),detail))
 if not ok: print('FAIL',name,detail)

# Active constitutional frame.
ck('law_hash',sha(ROOT/'ugk/invariants.py')==EXPECTED['law_hash'],sha(ROOT/'ugk/invariants.py'))
from ugk.invariants import INVARIANT_REGISTRY
ck('invariant_count',len(INVARIANT_REGISTRY)==94,str(len(INVARIANT_REGISTRY)))
ck('jas_invariants',all(f'JAS-S-0{i}' in INVARIANT_REGISTRY for i in range(1,7)))
led=json.loads((ROOT/'ugk/amendment_ledger.json').read_text())
ck('ledger_count',len(led)==29,str(len(led)))
ck('amendment_head',led[-1].get('amendment_hash')==EXPECTED['amendment'],led[-1].get('amendment_hash',''))
ck('amendment_prior_law',led[-1].get('prior_law_hash')=='5250283fdb91bf7212df58a0f2ecfac486e5e19775154e424a37875933e57f73')
ck('amendment_successor_law',led[-1].get('successor_law_hash')==EXPECTED['law_hash'])

# All domain-separated evidence objects must self-commit.
for name,domain in DOMAINS.items():
 d=json.loads((T4/name).read_text()); body={k:v for k,v in d.items() if k!='commitment'}
 ck('commit:'+name,d.get('commitment')==commit(domain,body),d.get('commitment',''))

# Obligation registry: same exact 28 ids as frozen Turn1 law, each once and bound.
reg=json.loads((T4/'TURN4-PROTECTED-SURFACE-REGISTRY.json').read_text())
t1=json.loads((ROOT/'construction/goorrt_joint_admission/T3/INPUTS/TURN1-LAW/REALIZATION_OBLIGATIONS.json').read_text())
ids=[x['obligation_id'] for x in reg['bindings']]; tids=[x['id'] for x in t1['obligations']]
ck('obligation_count',len(ids)==28,str(len(ids)))
ck('obligation_exact_set',sorted(ids)==sorted(tids))
ck('obligation_unique',len(ids)==len(set(ids)))
for b in reg['bindings']:
 oid=b['obligation_id']; local=b.get('current_candidate_surfaces',[]); ext=b.get('turn2_external_binding')
 ck('bound:'+oid,bool(local or ext))
 for s in local: ck('surface:'+s['path'],sha(ROOT/s['path'])==s['sha256'])
 if ext:
  ck('turn2_sha:'+oid,ext.get('candidate_sha256')==EXPECTED['turn2'])
# Frozen Turn2 evidence copies must be internally consistent with exact implementation root.
t2src=json.loads((T4/'INPUTS/TURN2/IMPLEMENTATION-SOURCE-REGISTRY.json').read_text())
ck('turn2_impl_root',t2src.get('implementation_root')=='afd23fb742d2445ad2aba30be54ac3c07252987307507e2d2b1599eca92c9946')
t2map=json.loads((T4/'INPUTS/TURN2/TURN2-REALIZATION-MAP.json').read_text())
ck('turn2_obligation_count',t2map.get('implemented_count')==16 and t2map.get('total_turn2_obligations')==16)

# Court registry exact source bindings; all 7 are realized.
cr=json.loads((T4/'COURT-IMPLEMENTATION-REGISTRY.json').read_text())
ck('court_count',len(cr['courts'])==7,str(len(cr['courts'])))
ck('no_reserved_courts',cr.get('reserved_unrealized_courts')==[])
for c in cr['courts']:
 for p,h in zip(c['source_paths'],c['source_sha256']): ck('court-source:'+c['court_id']+':'+p,sha(ROOT/p)==h)

# Machine model must recompute cleanly now, not only from stored report.
from ugk.joint_admission.model_check import run_model_check
mc=run_model_check()
ck('model_check_3200',mc.total_cases==3200,str(mc.total_cases))
ck('model_check_mismatches',mc.mismatches==0,str(mc.mismatches))
ck('model_check_illegal_external',mc.illegal_external_admits==0,str(mc.illegal_external_admits))
ck('model_check_subject_fiber',mc.subject_fiber_attack_refused)

# Sync court must be exact and closed over the modeled obligations, with bounded claim.
sync=json.loads((T4/'TURN4-SYNC-COURT.json').read_text())
ck('sync_status',sync.get('status')=='PASS_REFERENCE_CONSTITUTIONAL_CANDIDATE')
ck('sync_all_obligations',sync.get('obligations_total')==28 and sync.get('obligations_bound')==28 and sync.get('unbound_obligations')==[])
ck('sync_registry',sync.get('protected_surface_registry_commitment')==reg.get('commitment'))

# Reachability inventory claim remains bounded rather than globalized.
reach=json.loads((T4/'EXECUTION-REACHABILITY-INVENTORY.json').read_text())
body={k:v for k,v in reach.items() if k!='commitment'}
raw=json.dumps(body,sort_keys=True,separators=(',',':')).encode()
rh=hashlib.sha256(b'UGK.T4.EXECUTION_REACHABILITY_INVENTORY.v1\0'+raw).hexdigest()
ck('reachability_commitment',reach.get('commitment')==rh)
ck('legacy_boundary_explicit','outside' in reach.get('legacy_boundary','').lower())

failed=[x for x in checks if not x[1]]
print(json.dumps({'schema':'ugk.turn4.self-verification.v1','pass':not failed,'checks':len(checks),'failed':len(failed),'law_hash':EXPECTED['law_hash'],'obligation_count':len(ids),'court_count':len(cr['courts']),'model_states':mc.total_cases,'legacy_boundary':reach.get('legacy_boundary')},indent=2))
raise SystemExit(1 if failed else 0)
