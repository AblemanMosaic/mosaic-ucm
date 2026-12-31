from __future__ import annotations
import hashlib,json,pathlib,sys,copy
ROOT=pathlib.Path(__file__).resolve().parents[3]; sys.path.insert(0,str(ROOT))
SRC=ROOT/'construction/adversarial_grade/T7/PROTECTED-SURFACE-REGISTRY.json'
OUT=ROOT/'construction/adversarial_grade/T8/PROTECTED-SURFACE-REGISTRY.json'; OUT.parent.mkdir(parents=True,exist_ok=True)
def sha(rel): return hashlib.sha256((ROOT/rel).read_bytes()).hexdigest()
d=json.loads(SRC.read_text()); d.pop('registry_commitment',None)
d['schema']='ugk.adversarial-grade.protected-surface-registry.v7'
d['baseline_turn']='T8'
d['baseline_release']='UNRELEASED-TURN4-CONSTITUTIONAL-SUCCESSOR-CANDIDATE'
d['authorization_ref']='construction/goorrt_joint_admission/T4/TURN4-SYNC-COURT.json + amendment_ledger record 29 (reference dev-fixture Governor lineage)'
d['claim_disposition']='REFERENCE_CONSTITUTIONAL_SUCCESSOR_SYNC_ESTABLISHED_PENDING_FINAL_RELEASE_IDENTITY_AND_EXACT_BYTE_RECURRENCE'
d['release_enforced']=True
add={
 'AG-EXEC-01':['ugk/kernel.py','ugk/ops.py','ugk/joint_admission/seal.py','ugk/joint_admission/runtime.py','ugk/joint_admission/ops.py'],
 'AG-EXEC-02':['ugk/joint_admission/adjudicator.py','ugk/joint_admission/epistemic.py','ugk/joint_admission/authority.py','ugk/joint_admission/composition.py'],
 'AG-AUTH-01':['ugk/joint_admission/authority.py','ugk/joint_admission/bridge.py','ugk/joint_admission/verification.py'],
 'AG-AUTH-02':['ugk/joint_admission/authority.py','ugk/joint_admission/epistemic.py','ugk/joint_admission/court_bindings.py'],
 'AG-EFFECT-01':['ugk/joint_admission/composition.py','ugk/joint_admission/runtime.py','ugk/joint_admission/types.py'],
 'AG-SYNC-01':['ugk/invariants.py','ugk/amendment_ledger.json','ugk/adr.py','ugk/codex/sci_typing.json','INVARIANT_TAXONOMY.json','INVARIANT_TAXONOMY.md','construction/goorrt_joint_admission/T3/INPUTS/TURN1-LAW/REALIZATION_OBLIGATIONS.json','construction/goorrt_joint_admission/T4/TURN4-PROTECTED-SURFACE-REGISTRY.json','construction/goorrt_joint_admission/T4/TURN4-SYNC-COURT.json','construction/goorrt_joint_admission/T4/COURT-IMPLEMENTATION-REGISTRY.json','tools/adversarial/joint_admission_sync.py'],
 'AG-SYNC-02':['ugk/conformance/joint_admission_constitution_gate.py','ugk/conformance/projection_soundness_gate.py','ugk/conformance/calibration_audit_gate.py','ugk/conformance/model_check_reachability_gate.py','construction/goorrt_joint_admission/T4/EXECUTION-REACHABILITY-INVENTORY.json','construction/goorrt_joint_admission/T4/MODEL-CHECK-REPORT.json','construction/goorrt_joint_admission/T4/PROJECTION-REFERENCE-REPORT.json','construction/goorrt_joint_admission/T4/CALIBRATION-REFERENCE-REPORT.json'],
 'AG-VERIFY-01':['tools/adversarial/joint_admission_sync.py','construction/goorrt_joint_admission/T4/REFUSAL-CONSISTENCY-REPORT.json','construction/goorrt_joint_admission/T4/TURN4-ATTACK-COURT.json','construction/goorrt_joint_admission/T4/TURN3-DEFECT-SUPERSESSION-DISPOSITION.json'],
 'AG-EVID-01':['construction/goorrt_joint_admission/T4/INPUTS/TURN2/IMPLEMENTATION-SOURCE-REGISTRY.json','construction/goorrt_joint_admission/T4/INPUTS/TURN2/TURN2-REALIZATION-MAP.json','construction/goorrt_joint_admission/T4/INPUTS/TURN2/TURN2-SEMANTIC-COURT.json','construction/goorrt_joint_admission/T4/INPUTS/TURN2/COURT-IMPLEMENTATION-REGISTRY.json'],
 'AG-EVID-02':['construction/goorrt_joint_admission/T4/TURN3-DEFECT-SUPERSESSION-DISPOSITION.json'],
}
# Update old surfaces to current candidate bytes if still present, then add Turn4 surfaces to existing C0 bindings.
for b in d['bindings']:
    iid=b['invariant_id']; cur=list(b.get('surfaces',[]))
    for rel in add.get(iid,[]):
        if rel not in cur: cur.append(rel)
    b['surfaces']=sorted(cur)
    if iid in add:
        b['assessment']=b.get('assessment','')+' Turn8 additionally release-enforces the bounded GSOL/GOORRT joint-admission successor surfaces without globalizing the claim to unmarked legacy operations.'
# release sync gate + verifier must be protected by multiple sync/verify bindings.
for b in d['bindings']:
    if b['invariant_id'] in {'AG-SYNC-01','AG-SYNC-02','AG-VERIFY-01'}:
        for rel in ['tools/adversarial/release_sync_gate.py','tools/adversarial/model_realization_sync.py','tools/adversarial/joint_admission_sync.py']:
            if rel not in b['surfaces']: b['surfaces'].append(rel)
        b['surfaces']=sorted(b['surfaces'])
reverse={}
for b in d['bindings']:
    for rel in b.get('surfaces',[]): reverse.setdefault(rel,set()).add(b['invariant_id'])
missing=[rel for rel in reverse if not (ROOT/rel).is_file()]
if missing: raise SystemExit('missing surfaces: '+repr(missing))
d['protected_surface_sha256']={rel:sha(rel) for rel in sorted(reverse)}
raw=json.dumps(d,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode(); d['registry_commitment']=hashlib.sha256(raw).hexdigest()
OUT.write_text(json.dumps(d,indent=2,sort_keys=True)+'\n')
print(json.dumps({'path':str(OUT),'schema':d['schema'],'bindings':len(d['bindings']),'protected_surfaces':len(d['protected_surface_sha256']),'registry_commitment':d['registry_commitment']},indent=2))
