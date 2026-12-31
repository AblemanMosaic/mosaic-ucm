#!/usr/bin/env python3
"""Run exact-byte r177->r178 observed-diff + Proof Model B and emit mint evidence."""
from __future__ import annotations
import argparse,hashlib,json,os,shutil,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]; R177_SHA='2510f1f750b3a17ca0feb91399e0991d02aba029b11007f834d9c0a9bf11058c'; LINK='r177->r178'; SCHEMA='ugk.grbsa.r178-proof-b-receipt.v1'
def sha(p:Path): return hashlib.sha256(p.read_bytes()).hexdigest()
def canon(v): return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--baseline',required=True);ap.add_argument('--candidate',required=True);ap.add_argument('--out',required=True);a=ap.parse_args();base=Path(a.baseline).resolve();cand=Path(a.candidate).resolve();out=Path(a.out).resolve()
    if sha(base)!=R177_SHA: raise SystemExit('baseline sha256 mismatch: expected '+R177_SHA)
    sys.path.insert(0,str(ROOT/'tools/grbsa')); import proof_model_b,r178_successor_surface,r178_observed_diff
    der=r178_successor_surface.derive(ROOT); obs_ok,obs=r178_observed_diff.evaluate(base,cand)
    cp=None; log=''
    if obs_ok:
        with tempfile.TemporaryDirectory(prefix='ugk-proof-b-r178-') as td:
            t=Path(td); shutil.copy2(base,t/'ugk-v0.2.0-r177-CONSTITUTIONAL-RELEASE.tar.gz'); shutil.copy2(cand,t/'ugk-v0.2.0-r178-CONSTITUTIONAL-RELEASE.tar.gz')
            cp=subprocess.run([sys.executable,str(ROOT/'tools/grbsa/proof_model_b.py'),'--link',LINK,'--archives',str(t)],cwd=ROOT,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1','TERM':'dumb'})
            log=cp.stdout
    verdict=bool(obs_ok and cp and cp.returncode==0 and 'path=behavioral(B)' in log and 'LINK VERDICT: CONTINUITY HOLDS' in log and 'FINAL VERDICT: CONTINUITY HOLDS' in log)
    rec={'schema':SCHEMA,'link':LINK,'baseline_sha256':sha(base),'candidate_sha256':sha(cand),'observed_diff_verdict':obs.get('verdict'),'observed_diff_receipt_commitment':obs.get('receipt_commitment'),'observed_diff_undeclared':obs.get('undeclared'),'surface_derivation_root':der['surface_root'],'surface_counts':der['counts'],'proof_model_version':proof_model_b.PROOF_MODEL_VERSION,'proof_model_sha256':sha(ROOT/'tools/grbsa/proof_model_b.py'),'proof_process_returncode':cp.returncode if cp else None,'proof_output_sha256':hashlib.sha256(log.encode()).hexdigest() if log else None,'frame_path':'behavioral(B)' if verdict else 'NOT_ESTABLISHED','verdict':'CONTINUITY_HOLDS' if verdict else 'CONTINUITY_FAILED','standing':'EXACT_BYTE_MINT_ADMISSIBILITY_EVIDENCE','standing_effect':'MINT_ADMISSIBILITY_EVIDENCE_ONLY','authority_effect':'NONE'}
    rec['receipt_commitment']=hashlib.sha256(b'UGK.R178.PROOF_B.RECEIPT.v1\0'+canon(rec)).hexdigest();out.write_text(json.dumps(rec,indent=2,sort_keys=True)+'\n')
    if log: print(log,end='')
    print(json.dumps(rec,indent=2,sort_keys=True));return 0 if verdict else 1
if __name__=='__main__': raise SystemExit(main())
