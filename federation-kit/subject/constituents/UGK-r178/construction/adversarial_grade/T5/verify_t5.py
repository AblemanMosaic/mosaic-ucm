#!/usr/bin/env python3
"""Turn-5 bounded realization verifier.

This is construction-lane evidence, not mint authority.  It verifies the C0 model,
Turn-1/2/3 regressions, Turn-5 hardened-signer/verifier-admission court, and the
release-load-bearing protected-surface synchronization boundary.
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
        data=json.loads(proc.stdout)
    except Exception:
        data={'parse_error':True,'stdout':proc.stdout[-4000:],'stderr':proc.stderr[-4000:]}
        semantic_pass = proc.returncode == 0 and 'PASS' in proc.stdout
    else:
        semantic_pass = proc.returncode == 0 and bool(data.get('pass'))
    return {'path':rel,'returncode':proc.returncode,'pass':semantic_pass,'result':data}

def main()->int:
    checks=[
      run_json('construction/adversarial_grade/C0/verify_c0.py'),
      run_json('tools/adversarial/turn1_foundational_court.py'),
      run_json('tools/adversarial/turn2_execution_environment_court.py'),
      run_json('tools/adversarial/turn3_adversarial_court.py'),
      run_json('tools/adversarial/turn5_crypto_verifier_admission_court.py'),
    ]
    sync=subprocess.run([sys.executable,str(ROOT/'tools/adversarial/release_sync_gate.py'),'--root',str(ROOT)],cwd=ROOT,env=ENV,capture_output=True,text=True)
    try: sd=json.loads(sync.stdout)
    except Exception: sd={'pass':False,'stdout':sync.stdout[-4000:],'stderr':sync.stderr[-4000:]}
    checks.append({'path':'tools/adversarial/release_sync_gate.py','returncode':sync.returncode,'pass':sync.returncode==0 and bool(sd.get('pass')),'result':sd})
    out={
      'schema':'ugk.adversarial-grade.turn5-self-check.v1',
      'pass':all(c['pass'] for c in checks),
      'claim':'NOT_ESTABLISHED',
      'checks':checks,
      'frame_posture':{'law_move':False,'schema_move':False,'legend_move':False,'release_minted':False},
      'remaining':['independent exact-archive environment evidence','exact Turn-5 CPython 3.12/3.13 recurrence','final mint authorization'],
    }
    print(json.dumps(out,indent=2,sort_keys=True))
    return 0 if out['pass'] else 1
if __name__=='__main__': raise SystemExit(main())
