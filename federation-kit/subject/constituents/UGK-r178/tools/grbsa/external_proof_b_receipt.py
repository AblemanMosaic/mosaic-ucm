#!/usr/bin/env python3
"""HISTORICAL r176->r177 exact-byte Proof-B receipt producer.

Retained for r177 replay/provenance. Current r178 mint evidence is produced by
``tools/grbsa/r178_proof_b_receipt.py``. This tool has no current authority effect.
"""
from __future__ import annotations
import argparse, hashlib, json, shutil, subprocess, sys, tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
R176_SHA='ea9b17a9a35501a306c71e3ee01328ef46781b6f86e740844ae37dd27d2e0737'
LINK='r176->r177'
RECEIPT_SCHEMA='ugk.grbsa.external-proof-b-receipt.v2'

def sha(p:Path): return hashlib.sha256(p.read_bytes()).hexdigest()
def canon(v): return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()

def main():
 ap=argparse.ArgumentParser()
 ap.add_argument('--baseline',required=True); ap.add_argument('--candidate',required=True); ap.add_argument('--out',required=True)
 a=ap.parse_args(); base=Path(a.baseline).resolve(); cand=Path(a.candidate).resolve(); out=Path(a.out).resolve()
 if sha(base)!=R176_SHA: raise SystemExit('baseline sha256 mismatch: expected '+R176_SHA)
 sys.path.insert(0,str(ROOT/'tools/grbsa'))
 import proof_model_b, derive_successor_surface, observed_successor_diff
 der=derive_successor_surface.derive(ROOT)
 reg=json.loads((ROOT/'tools/grbsa/continuity_surfaces.json').read_text()); link_spec=reg['links'][LINK]; chain=link_spec.get('amendment_chain') or []
 chain_meta={'amendment_chain_schema':link_spec.get('amendment_chain_schema'),'amendment_chain_records':[x.get('record') for x in chain],'amendment_chain_hashes':[x.get('amendment_hash') for x in chain]}
 observed_ok, observed = observed_successor_diff.evaluate(base, cand)
 if not observed_ok:
  rec={'schema':RECEIPT_SCHEMA,**chain_meta,'amendment_chain_verdict':'NOT_RUN_OBSERVED_DIFF_FAILED','link':LINK,'baseline_sha256':sha(base),'candidate_sha256':sha(cand),'proof_model_version':proof_model_b.PROOF_MODEL_VERSION,'proof_model_sha256':sha(ROOT/'tools/grbsa/proof_model_b.py'),'surface_derivation_root':der['surface_root'],'surface_counts':der['counts'],'observed_diff_verdict':observed.get('verdict'),'observed_diff_receipt_commitment':observed.get('receipt_commitment'),'observed_diff_undeclared':observed.get('undeclared'),'verdict':'CONTINUITY_FAILED','proof_process_returncode':None,'proof_output_sha256':None,'standing':'EXTERNAL_EXACT_BYTE_CONTINUITY_EVIDENCE','standing_effect':'MINT_ADMISSIBILITY_EVIDENCE_ONLY','authority_effect':'NONE','independence_rank_effect':'NOT_ESTABLISHED_BY_THIS_RECEIPT'}
  rec['receipt_commitment']=hashlib.sha256(b'UGK.EXTERNAL.PROOF_B.RECEIPT.v1\0'+canon(rec)).hexdigest(); out.write_text(json.dumps(rec,indent=2,sort_keys=True)+'\n'); print(json.dumps(rec,indent=2,sort_keys=True)); return 1
 with tempfile.TemporaryDirectory(prefix='ugk-proof-b-r177-') as td:
  t=Path(td)
  shutil.copy2(base,t/'ugk-v0.2.0-r176-GSOL-GOORRT-CONSTITUTIONAL-RELEASE.tar.gz')
  shutil.copy2(cand,t/'ugk-v0.2.0-r177-CONSTITUTIONAL-RELEASE.tar.gz')
  cp=subprocess.run([sys.executable,str(ROOT/'tools/grbsa/proof_model_b.py'),'--link',LINK,'--archives',str(t)],cwd=ROOT,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,env={**__import__('os').environ,'PYTHONDONTWRITEBYTECODE':'1'})
 log=cp.stdout
 chain_ok=('B1-amend (amendment-link): PASS' in log and 'AMEND_OK ordered-chain ' in log)
 verdict=(cp.returncode==0 and chain_ok and 'LINK VERDICT: CONTINUITY HOLDS' in log and 'FINAL VERDICT: CONTINUITY HOLDS' in log)
 rec={
  'schema':RECEIPT_SCHEMA,**chain_meta,'amendment_chain_verdict':'ORDERED_CHAIN_ADMITTED' if chain_ok else 'ORDERED_CHAIN_NOT_ESTABLISHED','link':LINK,
  'baseline_sha256':sha(base),'candidate_sha256':sha(cand),
  'proof_model_version':proof_model_b.PROOF_MODEL_VERSION,
  'proof_model_sha256':sha(ROOT/'tools/grbsa/proof_model_b.py'),
  'surface_derivation_root':der['surface_root'],'surface_counts':der['counts'],
  'observed_diff_verdict':observed.get('verdict'),'observed_diff_receipt_commitment':observed.get('receipt_commitment'),'observed_diff_undeclared':observed.get('undeclared'),
  'verdict':'CONTINUITY_HOLDS' if verdict else 'CONTINUITY_FAILED',
  'proof_process_returncode':cp.returncode,'proof_output_sha256':hashlib.sha256(log.encode()).hexdigest(),
  'standing':'EXTERNAL_EXACT_BYTE_CONTINUITY_EVIDENCE','standing_effect':'MINT_ADMISSIBILITY_EVIDENCE_ONLY',
  'authority_effect':'NONE','independence_rank_effect':'NOT_ESTABLISHED_BY_THIS_RECEIPT'
 }
 rec['receipt_commitment']=hashlib.sha256(b'UGK.EXTERNAL.PROOF_B.RECEIPT.v1\0'+canon(rec)).hexdigest()
 out.write_text(json.dumps(rec,indent=2,sort_keys=True)+'\n')
 print(log,end=''); print(json.dumps(rec,indent=2,sort_keys=True))
 return 0 if verdict else 1
if __name__=='__main__': raise SystemExit(main())
