from __future__ import annotations
import hashlib,json,pathlib
ROOT=pathlib.Path(__file__).resolve().parents[3]
SRC=ROOT/'construction/adversarial_grade/T8/PROTECTED-SURFACE-REGISTRY.json'
OUT=ROOT/'construction/adversarial_grade/T9/PROTECTED-SURFACE-REGISTRY.json'; OUT.parent.mkdir(parents=True,exist_ok=True)
def sha(rel): return hashlib.sha256((ROOT/rel).read_bytes()).hexdigest()
d=json.loads(SRC.read_text()); d.pop('registry_commitment',None)
d['schema']='ugk.adversarial-grade.protected-surface-registry.v8'
d['baseline_turn']='T9'
d['baseline_release']='r176'
d['baseline_version']='0.2.0'
d['authorization_ref']='construction/goorrt_joint_admission/T5/GOVERNOR-AUTHORIZATION.json'
d['claim_disposition']='R176_IDENTITY_AND_CONSTITUTIONAL_SUCCESSOR_SYNC_ESTABLISHED_PENDING_EXACT_BYTE_RECURRENCE_AND_EXTERNAL_MINT'
d['release_enforced']=True
identity=[
 'RELEASE.txt','pyproject.toml','ugk/__init__.py','README.md','SECURITY.md','tools/grbsa/continuity_surfaces.json',
 'construction/goorrt_joint_admission/T5/GOVERNOR-AUTHORIZATION.json',
 'construction/goorrt_joint_admission/T5/IDENTITY-FREEZE.json',
 'construction/goorrt_joint_admission/T5/verify_turn5_identity.py',
]
# Update current verification tools as latest protected verifier surfaces.
verifier=[
 'tools/adversarial/release_sync_gate.py','tools/adversarial/model_realization_sync.py','tools/adversarial/joint_admission_sync.py',
 'verify_deep.sh',
 'construction/cgproj/phase2_execution_removability_gate.py',
 'construction/cgproj/phase2_barrier_surface_helper.py',
 'construction/cgproj/phase4_5_jurisdiction_gate.py',
 'construction/cgproj/phase5b_explain_gate.py',
 'construction/cgproj/phase6_full_validation_gate.py',
 'construction/cgproj/PHASE6_PROVENANCE.md',
 'construction/adversarial_grade/T8/README.md',
 'construction/adversarial_grade/T9/README.md',
 'construction/goorrt_joint_admission/T5/build_t9_release_sync_registry.py',
]
evidence=[
 'construction/goorrt_joint_admission/T5/R176-DEEP-VERIFIER-REVIEW-DISPOSITION.json',
]
for b in d['bindings']:
    iid=b['invariant_id']; cur=list(b.get('surfaces',[]))
    if iid in {'AG-SYNC-01','AG-SYNC-02','AG-VERIFY-01','AG-EVID-01','AG-EVID-02'}:
        for rel in identity:
            if rel not in cur: cur.append(rel)
    if iid in {'AG-SYNC-01','AG-SYNC-02','AG-VERIFY-01'}:
        for rel in verifier:
            if rel not in cur: cur.append(rel)
    if iid in {'AG-SYNC-01','AG-SYNC-02','AG-VERIFY-01','AG-EVID-01','AG-EVID-02'}:
        for rel in evidence:
            if rel not in cur: cur.append(rel)
    b['surfaces']=sorted(cur)
    if iid in {'AG-SYNC-01','AG-SYNC-02','AG-VERIFY-01'}:
        b['assessment']=b.get('assessment','')+' Turn9 exact-binds the Governor-authorized r176/v0.2.0 identity and successor continuity frontier; numeric software-version monotonicity is explicitly not inferred as lineage authority.'
reverse={}
for b in d['bindings']:
    for rel in b.get('surfaces',[]): reverse.setdefault(rel,set()).add(b['invariant_id'])
missing=[rel for rel in reverse if not (ROOT/rel).is_file()]
if missing: raise SystemExit('missing surfaces: '+repr(missing))
d['protected_surface_sha256']={rel:sha(rel) for rel in sorted(reverse)}
raw=json.dumps(d,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode(); d['registry_commitment']=hashlib.sha256(raw).hexdigest()
OUT.write_text(json.dumps(d,indent=2,sort_keys=True)+'\n')
print(json.dumps({'path':str(OUT),'schema':d['schema'],'bindings':len(d['bindings']),'protected_surfaces':len(d['protected_surface_sha256']),'registry_commitment':d['registry_commitment']},indent=2))
