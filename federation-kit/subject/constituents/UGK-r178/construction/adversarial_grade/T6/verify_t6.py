#!/usr/bin/env python3
"""Turn-6 pre-package release-profile verifier.

This verifier can establish in-tree profile readiness, never final mint standing.  Final
mint custody is external and exact-byte-bound after deterministic packaging/recurrence.
"""
from __future__ import annotations
import json, os, subprocess, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
ENV=dict(os.environ, PYTHONDONTWRITEBYTECODE='1')

def run_json(rel:str):
    p=ROOT/rel
    proc=subprocess.run([sys.executable,str(p)],cwd=ROOT,env=ENV,capture_output=True,text=True)
    try:
        data=json.loads(proc.stdout); ok=proc.returncode==0 and bool(data.get('pass'))
    except Exception:
        data={'stdout':proc.stdout[-4000:],'stderr':proc.stderr[-4000:]}; ok=proc.returncode==0 and 'PASS' in proc.stdout
    return {'path':rel,'returncode':proc.returncode,'pass':ok,'result':data}

def main()->int:
    checks=[
      run_json('construction/adversarial_grade/C0/verify_c0.py'),
      run_json('tools/adversarial/turn6_release_profile_court.py'),
    ]
    sync=run_json('tools/adversarial/release_sync_gate.py')
    checks.append(sync)
    out={
      'schema':'ugk.adversarial-grade.turn6-prepackage-self-check.v1',
      'pass':all(c['pass'] for c in checks),
      'release_profile_claim':'ESTABLISHED' if all(c['pass'] for c in checks) else 'NOT_ESTABLISHED',
      'deployment_claim':'PER_DEPLOYMENT_EXTERNAL_EVIDENCE_REQUIRED',
      'mint_standing':'PENDING_EXACT_PACKAGED_BYTE_RECURRENCE',
      'checks':checks,
      'frame_posture':{'law_move':False,'schema_move':False,'legend_move':False,'release_target':'r174','version_target':'0.2.0'},
    }
    print(json.dumps(out,indent=2,sort_keys=True)); return 0 if out['pass'] else 1
if __name__=='__main__': raise SystemExit(main())
