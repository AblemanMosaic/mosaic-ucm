#!/usr/bin/env python3
"""r176 deep-verifier helper: execute the Phase-2 full surface under a proven ugk.projections barrier.

Separate process by design: keeps the barrier experiment independent from the baseline experiment and
prevents historical run_gates_batch lifecycle/re-exec behavior from contaminating the comparison.
No release/runtime authority; construction verification only.
"""
from __future__ import annotations
import json, os, re, shutil, subprocess, sys, tempfile, time
HERE=os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0,HERE)
import execution_jurisdiction as EJ
PY=sys.executable
REPO=os.path.abspath(sys.argv[1])
SENTINEL=os.path.abspath(sys.argv[2])
SURFACE=[
 ('39 vectors','ugk.conformance.m2_vectors_runner'),
 ('A1 conservativity','ugk.conformance.a1_conservativity_gate'),
 ('rho fixtures','ugk.conformance.rho_fixtures'),
 ('scale conformance','ugk.scale.conformance'),
 ('scale AL','ugk.scale.al_conformance'),
]
def summary(out):
    mf=re.search(r'(\d+)\s+failed',out)
    if mf and int(mf.group(1))==0 and re.search(r'ALL PASS|PASS \(\d+ not-established\)',out):
        mp=re.search(r'(\d+)/(\d+)\s+passed',out); return ((mp.group(0) if mp else 'PASS')+' (0 failed; posture-tolerant)'),True
    if 'AL CLEAN' in out:return 'AL CLEAN',True
    if re.search(r'VERDICT:\s*ALL PASS',out) or re.search(r'VERDICT:\s*PASS',out):return 'VERDICT PASS',True
    sm=re.findall(r'(\d+)/(\d+)\s+(?:passed|pass|checks|gates)\b',out)
    if sm:
        a,b=sm[-1];return a+'/'+b,a==b
    if re.search(r'\bALL PASS\b',out):return 'ALL PASS',True
    return 'NO-MATCH',False

genesis=tempfile.mkdtemp(prefix='cgproj-p2-barrier-')
env={**os.environ,'UGK_GENESIS_DIR':genesis,'PYTHONPATH':REPO,'PYTHONUTF8':'1','PYTHONIOENCODING':'utf-8:backslashreplace','PYTHONDONTWRITEBYTECODE':'1'}
try:
    pre=subprocess.run([PY,'-c',"from ugk.conformance._fixture import fixture_pubkey;from ugk.charter import DeploymentManifest,write_charter_artifacts;write_charter_artifacts(DeploymentManifest.create(fixture_pubkey(),'cgproj-phase2-barrier','deep-verification','trace_only'),force=False)"],cwd=REPO,env=env,capture_output=True,text=True,timeout=30)
    if pre.returncode:
        print(json.dumps({'ok':False,'reason':'PREFUND_FAILED','stderr':pre.stderr[-500:]},sort_keys=True));raise SystemExit(1)
    results={}; ok=True
    for label,mod in SURFACE:
        t=time.time(); r=EJ.run_module_under_barrier(PY,mod,('ugk.projections',),SENTINEL,REPO,env=env,cwd=REPO,timeout=60)
        sm,good=summary(r.stdout+r.stderr); results[label]=sm; ok=ok and good
        print('[barrier-helper] %s %s %s %.1fs rc=%s'%(label,sm,'OK' if good else 'NOT-CLEAN',time.time()-t,r.returncode),flush=True)
    print('PHASE2_BARRIER_HELPER_JSON='+json.dumps({'ok':ok,'results':results},sort_keys=True),flush=True)
    raise SystemExit(0 if ok else 1)
finally:
    shutil.rmtree(genesis,ignore_errors=True)
