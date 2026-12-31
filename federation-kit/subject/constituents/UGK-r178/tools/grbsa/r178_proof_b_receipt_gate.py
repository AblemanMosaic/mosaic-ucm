#!/usr/bin/env python3
"""Validate exact-byte r178 Proof-B mint evidence against candidate archive."""
from __future__ import annotations
import argparse,hashlib,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]; R177_SHA='2510f1f750b3a17ca0feb91399e0991d02aba029b11007f834d9c0a9bf11058c'
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--receipt',required=True);ap.add_argument('--candidate',required=True);a=ap.parse_args();f=[]
    try:r=json.loads(Path(a.receipt).read_text())
    except Exception as e: print(json.dumps({'pass':False,'failures':['RECEIPT_UNREADABLE:'+type(e).__name__]},indent=2));return 1
    sys.path.insert(0,str(ROOT/'tools/grbsa'));import proof_model_b,r178_successor_surface
    der=r178_successor_surface.derive(ROOT);csha=sha(a.candidate)
    checks={'schema':r.get('schema')=='ugk.grbsa.r178-proof-b-receipt.v1','link':r.get('link')=='r177->r178','baseline':r.get('baseline_sha256')==R177_SHA,'candidate':r.get('candidate_sha256')==csha,'observed':r.get('observed_diff_verdict')=='OBSERVED_DIFF_CONFINED','undeclared':all(not v for v in (r.get('observed_diff_undeclared') or {}).values()),'surface_root':r.get('surface_derivation_root')==der['surface_root'],'surface_counts':r.get('surface_counts')==der['counts'],'version':r.get('proof_model_version')==proof_model_b.PROOF_MODEL_VERSION,'proof_sha':r.get('proof_model_sha256')==sha(ROOT/'tools/grbsa/proof_model_b.py'),'rc':r.get('proof_process_returncode')==0,'path':r.get('frame_path')=='behavioral(B)','verdict':r.get('verdict')=='CONTINUITY_HOLDS','authority_none':r.get('authority_effect')=='NONE'}
    f=[k for k,v in checks.items() if not v];print(json.dumps({'pass':not f,'candidate_sha256':csha,'surface_root':der['surface_root'],'failures':f},indent=2,sort_keys=True));return 0 if not f else 1
if __name__=='__main__': raise SystemExit(main())
