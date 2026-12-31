#!/usr/bin/env python3
from __future__ import annotations
import hashlib,json,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]

def run(cmd):
 p=subprocess.run(cmd,cwd=ROOT,capture_output=True,text=True)
 return p.returncode,p.stdout,p.stderr

def main():
 fails=[]
 rc,out,err=run([sys.executable,'construction/adversarial_grade/C0/verify_c0.py'])
 if rc: fails.append('c0_inherited_selfcheck')
 rc2,out2,err2=run([sys.executable,'tools/adversarial/model_realization_sync.py'])
 if rc2: fails.append('model_realization_sync')
 rc3,out3,err3=run([sys.executable,'tools/adversarial/turn1_foundational_court.py'])
 if rc3: fails.append('turn1_foundational_court')
 release=(ROOT/'RELEASE.txt').read_text()
 if 'release:           r173' not in release: fails.append('base_release_identity_changed_or_minted')
 reg=json.loads((ROOT/'construction/adversarial_grade/T1/PROTECTED-SURFACE-REGISTRY.json').read_text())
 if reg.get('claim_disposition')!='NOT_ESTABLISHED': fails.append('claim_overreach')
 if reg.get('release_enforcement')!='TURN2_PENDING': fails.append('turn2_boundary_lost')
 # Law and legend must remain at the exact r173 pins in the unminted Turn-1 candidate.
 inv=hashlib.sha256((ROOT/'ugk/invariants.py').read_bytes()).hexdigest()
 if inv!='5250283fdb91bf7212df58a0f2ecfac486e5e19775154e424a37875933e57f73': fails.append('law_hash_moved')
 result={'pass':not fails,'failures':fails,'claim':'NOT_ESTABLISHED','next':'Turn 2'}
 print(json.dumps(result,indent=2,sort_keys=True))
 return 0 if not fails else 1
if __name__=='__main__': raise SystemExit(main())
