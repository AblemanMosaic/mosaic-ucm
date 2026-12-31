#!/usr/bin/env python3
"""Exact-byte r177->r178 observed-diff confinement against governed r178 intent."""
from __future__ import annotations
import argparse,hashlib,importlib.util,json,os,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]; R177_SHA='2510f1f750b3a17ca0feb91399e0991d02aba029b11007f834d9c0a9bf11058c'; SCHEMA='ugk.grbsa.r178-observed-diff.v1'
def sha(p:Path): return hashlib.sha256(p.read_bytes()).hexdigest()
def canon(v): return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()
def load(path,name):
    spec=importlib.util.spec_from_file_location(name,path); m=importlib.util.module_from_spec(spec); assert spec and spec.loader; spec.loader.exec_module(m); return m
def evaluate(baseline:Path,candidate:Path):
    bsha=sha(baseline); csha=sha(candidate)
    if bsha!=R177_SHA: return False,{'schema':SCHEMA,'verdict':'REFUSED','reason':'BASELINE_SHA256_MISMATCH','baseline_sha256':bsha,'expected_baseline_sha256':R177_SHA,'candidate_sha256':csha}
    with tempfile.TemporaryDirectory(prefix='ugk-r178-diff-') as td:
        td=Path(td); bd=td/'r177'; cd=td/'r178'; bd.mkdir(); cd.mkdir()
        boot=load(ROOT/'tools/grbsa/proof_model_b.py','_r178_boot'); boot._safe_extract(str(candidate),str(cd))
        proof=load(cd/'tools/grbsa/proof_model_b.py','_r178_proof'); proof._safe_extract(str(baseline),str(bd))
        der=load(cd/'tools/grbsa/r178_successor_surface.py','_r178_surface').derive(cd)
        bu,cu=proof._ugk_files(str(bd)),proof._ugk_files(str(cd)); px=lambda f:f.replace(os.sep,'/').replace('\\','/')
        changed=sorted(set([px(f) for f in cu if bu.get(f)!=cu[f]]+[px(f) for f in bu if f not in cu]))
        decl={'substrate':set(der['substrate_surface']),'verification':set(der['verification_surface']),'codex':set(der['codex_surface'])}; observed={k:[] for k in decl}; undeclared={k:[] for k in decl}
        for f in changed:
            k='verification' if f.startswith('ugk/conformance/') else ('codex' if f.startswith('ugk/codex/') else 'substrate')
            observed[k].append(f)
            if f not in decl[k]: undeclared[k].append(f)
        ok=not any(undeclared.values())
        body={'schema':SCHEMA,'verdict':'OBSERVED_DIFF_CONFINED' if ok else 'UNBOUND_OBSERVED_SUCCESSOR_DRIFT','baseline_sha256':bsha,'candidate_sha256':csha,'surface_derivation_root':der['surface_root'],'surface_counts':der['counts'],'observed_counts':{k:len(v) for k,v in observed.items()}|{'total':len(changed)},'observed_changed_paths':changed,'undeclared':undeclared,'authority_effect':'NONE','standing_effect':'MINT_ADMISSIBILITY_EVIDENCE_ONLY','claim_boundary':'Exact-byte confinement only; does not grant authority or publication standing.'}
        body['receipt_commitment']=hashlib.sha256(b'UGK.R178.OBSERVED.DIFF.v1\0'+canon(body)).hexdigest(); return ok,body
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--baseline',required=True);ap.add_argument('--candidate',required=True);ap.add_argument('--out');a=ap.parse_args();ok,r=evaluate(Path(a.baseline).resolve(),Path(a.candidate).resolve());
    if a.out: Path(a.out).write_text(json.dumps(r,indent=2,sort_keys=True)+'\n')
    print(json.dumps(r,indent=2,sort_keys=True));return 0 if ok else 1
if __name__=='__main__': raise SystemExit(main())
