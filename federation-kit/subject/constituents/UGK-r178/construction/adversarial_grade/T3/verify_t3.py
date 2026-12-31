#!/usr/bin/env python3
"""Turn-3 construction-lane self-check. Does not mint or grant standing."""
from __future__ import annotations
import json, subprocess, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
if str(ROOT) not in sys.path: sys.path.insert(0,str(ROOT))

def main()->int:
    failures=[]
    from tools.adversarial.semantic_namespace_court import run as nsrun
    ns=nsrun()
    if not ns.get('pass'): failures.append('semantic_namespace_court')
    syncp=subprocess.run([sys.executable,str(ROOT/'tools/adversarial/release_sync_gate.py'),'--root',str(ROOT)],cwd=ROOT,capture_output=True,text=True)
    try: sync=json.loads(syncp.stdout)
    except Exception: sync={"pass":False,"failures":["unparseable_sync_output"]}
    if syncp.returncode!=0 or not sync.get('pass'): failures.append('release_sync')
    attackp=subprocess.run([sys.executable,str(ROOT/'tools/adversarial/turn3_adversarial_court.py')],cwd=ROOT,capture_output=True,text=True)
    try: attack=json.loads(attackp.stdout)
    except Exception: attack={"pass":False,"failures":["unparseable_attack_output"],"stderr":attackp.stderr}
    if attackp.returncode!=0 or not attack.get('pass'): failures.append('turn3_attack_court')
    status=json.loads((ROOT/'construction/adversarial_grade/T3/T3-REALIZATION-STATUS.json').read_text(encoding='utf-8'))
    recurrence=json.loads((ROOT/'construction/adversarial_grade/T3/INTERPRETER-RECURRENCE-STATUS.json').read_text(encoding='utf-8'))
    if status.get('claim_disposition')!='NOT_ESTABLISHED': failures.append('claim_disposition')
    if recurrence.get('claim')!='NOT_ESTABLISHED': failures.append('interpreter_claim_disposition')
    rel=(ROOT/'RELEASE.txt').read_text(encoding='utf-8')
    if 'r173' not in rel or 'v0.1.0' not in rel: failures.append('baseline_release_identity_moved')
    out={"schema":"ugk.adversarial-grade.turn3-self-check.v1","pass":not failures,"failures":failures,
         "namespace":ns,"release_sync":sync,"attack_court_summary":{"pass":attack.get('pass'),"failures":attack.get('failures')},
         "claim":"NOT_ESTABLISHED","standing_effect":"NONE"}
    print(json.dumps(out,indent=2,sort_keys=True)); return 0 if out['pass'] else 1
if __name__=='__main__': raise SystemExit(main())
