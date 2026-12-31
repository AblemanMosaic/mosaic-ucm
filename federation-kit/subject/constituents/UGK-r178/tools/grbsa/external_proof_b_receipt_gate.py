#!/usr/bin/env python3
"""HISTORICAL r176->r177 exact-byte Proof-B receipt gate.

Retained for r177 replay/provenance. Current r178 receipt validation is performed by
``tools/grbsa/r178_proof_b_receipt_gate.py``. This tool has no current authority effect.
"""
from __future__ import annotations
import argparse,hashlib,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
R176_SHA='ea9b17a9a35501a306c71e3ee01328ef46781b6f86e740844ae37dd27d2e0737'
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
 ap=argparse.ArgumentParser(); ap.add_argument('--receipt',required=True); ap.add_argument('--candidate',required=True); a=ap.parse_args()
 f=[]
 try:r=json.loads(Path(a.receipt).read_text())
 except Exception as e: print(json.dumps({'pass':False,'failures':['RECEIPT_UNREADABLE:'+type(e).__name__]},indent=2)); return 1
 sys.path.insert(0,str(ROOT/'tools/grbsa'))
 import proof_model_b, derive_successor_surface
 der=derive_successor_surface.derive(ROOT); csha=sha(a.candidate)
 checks={
  'schema':r.get('schema')=='ugk.grbsa.external-proof-b-receipt.v2',
  'amendment_chain_schema':r.get('amendment_chain_schema')=='ugk.grbsa.ordered-amendment-sublinks.v1',
  'amendment_chain_records':r.get('amendment_chain_records')==[30,31],
  'amendment_chain_hashes':r.get('amendment_chain_hashes')==['d2d8fdae24101687e5a30b5e6605fb148726836204ce1752631f152ceced37e6','f2497dabeff53a6decf19a96bf0b7bd7d59f7a9cb278e9b42cb2cfa21dd10939'],
  'amendment_chain_verdict':r.get('amendment_chain_verdict')=='ORDERED_CHAIN_ADMITTED',
  'link':r.get('link')=='r176->r177',
  'baseline':r.get('baseline_sha256')==R176_SHA,
  'candidate':r.get('candidate_sha256')==csha,
  'verdict':r.get('verdict')=='CONTINUITY_HOLDS',
  'returncode':r.get('proof_process_returncode')==0,
  'proof_model_version':r.get('proof_model_version')==proof_model_b.PROOF_MODEL_VERSION,
  'proof_model_sha256':r.get('proof_model_sha256')==sha(ROOT/'tools/grbsa/proof_model_b.py'),
  'surface_root':r.get('surface_derivation_root')==der['surface_root'],
  'surface_counts':r.get('surface_counts')==der['counts'],
  'observed_diff_verdict':r.get('observed_diff_verdict')=='OBSERVED_DIFF_CONFINED',
  'observed_diff_receipt':isinstance(r.get('observed_diff_receipt_commitment'),str) and len(r.get('observed_diff_receipt_commitment'))==64,
  'observed_diff_no_undeclared':all(not v for v in (r.get('observed_diff_undeclared') or {}).values()),
  'authority_none':r.get('authority_effect')=='NONE',
 }
 f=[k for k,v in checks.items() if not v]
 print(json.dumps({'pass':not f,'candidate_sha256':csha,'surface_root':der['surface_root'],'failures':f},indent=2,sort_keys=True))
 return 0 if not f else 1
if __name__=='__main__': raise SystemExit(main())
