#!/usr/bin/env python3
from __future__ import annotations
import hashlib, json, re, subprocess, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]

def fail(msg): print('FAIL',msg); return False

def main():
    ok=True
    release=(ROOT/'RELEASE.txt').read_text()
    if 'release: r173' not in release and 'r173' not in release:
        ok=fail('RELEASE.txt no longer identifies r173') and ok
    m=re.search(r'^invariants_pin:\s*(\S+)',release,re.M)
    actual=hashlib.sha256((ROOT/'ugk/invariants.py').read_bytes()).hexdigest()
    if not m or m.group(1)!=actual: ok=fail('invariants pin drift') and ok
    sync=subprocess.run([sys.executable,str(ROOT/'tools/adversarial/release_sync_gate.py'),'--root',str(ROOT)],capture_output=True,text=True)
    if sync.returncode!=0: ok=fail('release sync gate failed: '+sync.stdout[-1000:]) and ok
    court=json.load(open(ROOT/'construction/adversarial_grade/T2/evidence/TURN2-EXECUTION-ENVIRONMENT-COURT.json'))
    if not court.get('pass') or court.get('claim')!='NOT_ESTABLISHED': ok=fail('Turn2 court verdict invalid') and ok
    if court.get('adjudication',{}).get('disposition')!='NOT_ESTABLISHED': ok=fail('adjudicator overclaimed') and ok
    reg=json.load(open(ROOT/'construction/adversarial_grade/T2/PROTECTED-SURFACE-REGISTRY.json'))
    if not reg.get('release_enforced') or reg.get('claim_disposition')!='NOT_ESTABLISHED': ok=fail('registry posture invalid') and ok
    if len(reg.get('bindings',[]))!=16: ok=fail('registry does not bind 16 C0 obligations') and ok
    t1=json.load(open(ROOT/'construction/adversarial_grade/T2/evidence/TURN1-FOUNDATIONAL-REGRESSION.json'))
    if not t1.get('pass'): ok=fail('Turn1 foundational regression failed') and ok
    vr=(ROOT/'construction/adversarial_grade/T2/evidence/UGK-TURN2-VERIFY-RELEASE.log').read_text(errors='replace')
    if '121/121 passed' not in vr or '=== verify_release PASS ===' not in vr: ok=fail('canonical release verification evidence incomplete') and ok
    cert=(ROOT/'tools/release/certify_release.py').read_text()
    for marker in ('"adversarial_sync"','aggregate = "FAIL" if adv_sync_verdict == "FAIL" else g6_verdict'):
        if marker not in cert: ok=fail('release-cert sync integration marker missing: '+marker) and ok
    bad=[]
    for p in ROOT.rglob('*'):
        rel=p.relative_to(ROOT).as_posix()
        if '__pycache__' in p.parts or p.suffix in ('.pyc','.pyo') or rel=='genesis' or rel.startswith('genesis/'):
            bad.append(rel)
    if bad: ok=fail('hygiene residue: '+','.join(bad[:20])) and ok
    print(json.dumps({'pass':ok,'claim':'NOT_ESTABLISHED','registry_commitment':reg.get('registry_commitment'),'subject_realization_commitment':court.get('subject_realization_commitment')},indent=2,sort_keys=True))
    return 0 if ok else 1
if __name__=='__main__': raise SystemExit(main())
