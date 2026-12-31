#!/usr/bin/env python3
"""r175 prepackage corrective-release self-check. Final mint standing remains external/exact-byte."""
from __future__ import annotations
import json,os,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
ENV=dict(os.environ,PYTHONDONTWRITEBYTECODE='1',PYTHONPATH=str(ROOT)+os.pathsep+os.environ.get('PYTHONPATH',''))
def run_json(rel):
 p=ROOT/rel; pr=subprocess.run([sys.executable,str(p)],cwd=ROOT,env=ENV,capture_output=True,text=True)
 try: d=json.loads(pr.stdout); ok=pr.returncode==0 and bool(d.get('pass'))
 except Exception: d={'stdout':pr.stdout[-4000:],'stderr':pr.stderr[-4000:]}; ok=pr.returncode==0 and 'PASS' in pr.stdout
 return {'path':rel,'returncode':pr.returncode,'pass':ok,'result':d}
def main():
 checks=[run_json('construction/adversarial_grade/C0/verify_c0.py'),run_json('tools/adversarial/turn6_release_profile_court.py'),run_json('tools/adversarial/r175_corrective_release_court.py'),run_json('tools/adversarial/release_sync_gate.py')]
 ok=all(x['pass'] for x in checks)
 out={'schema':'ugk.r175.prepackage-self-check.v1','pass':ok,'release_profile_claim':'ESTABLISHED' if ok else 'NOT_ESTABLISHED','corrective_release_claim':'ESTABLISHED' if ok else 'NOT_ESTABLISHED','deployment_claim':'PER_DEPLOYMENT_EXTERNAL_EVIDENCE_REQUIRED','mint_standing':'PENDING_EXACT_PACKAGED_BYTE_CPYTHON_3.12_AND_3.13_RECURRENCE_AND_DIRECT_R174_R175_PROOF','checks':checks,'frame_posture':{'law_move':False,'schema_move':False,'legend_move':False,'ledger_move':False,'release_target':'r175','version_target':'0.2.1'}}
 print(json.dumps(out,indent=2,sort_keys=True)); return 0 if ok else 1
if __name__=='__main__': raise SystemExit(main())
