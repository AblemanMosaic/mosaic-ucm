#!/usr/bin/env python3
"""Exact-byte successor-diff confinement court.

This is intentionally distinct from governed intent derivation.  It requires both
predecessor and candidate archives, computes the observed ugk/* byte diff, derives
the candidate's governed successor-intent surface from the candidate archive, and
refuses if any observed changed path lies outside that surface.

No predecessor bytes => this predicate is NOT_ESTABLISHED, never inferred PASS.
"""
from __future__ import annotations
import argparse, hashlib, importlib.util, json, os, shutil, tempfile
from pathlib import Path

R176_SHA='ea9b17a9a35501a306c71e3ee01328ef46781b6f86e740844ae37dd27d2e0737'
SCHEMA='ugk.grbsa.observed-successor-diff.v1'

def sha(p:Path)->str:
    h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''): h.update(b)
    return h.hexdigest()

def canon(v): return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()

def _load_proof(candidate_root:Path):
    p=candidate_root/'tools/grbsa/proof_model_b.py'
    spec=importlib.util.spec_from_file_location('_ugk_proof_b_observed',p)
    m=importlib.util.module_from_spec(spec); assert spec and spec.loader; spec.loader.exec_module(m)
    return m

def _load_deriver(candidate_root:Path):
    p=candidate_root/'tools/grbsa/derive_successor_surface.py'
    spec=importlib.util.spec_from_file_location('_ugk_surface_deriver_observed',p)
    m=importlib.util.module_from_spec(spec); assert spec and spec.loader; spec.loader.exec_module(m)
    return m

def evaluate(baseline:Path,candidate:Path):
    bsha=sha(baseline); csha=sha(candidate)
    if bsha!=R176_SHA:
        return False,{'schema':SCHEMA,'verdict':'REFUSED','reason':'BASELINE_SHA256_MISMATCH','baseline_sha256':bsha,'expected_baseline_sha256':R176_SHA,'candidate_sha256':csha}
    with tempfile.TemporaryDirectory(prefix='ugk-observed-diff-') as td:
        td=Path(td); bd=td/'baseline'; cd=td/'candidate'; bd.mkdir(); cd.mkdir()
        # Use the candidate's exact Proof-B safe extraction primitive.
        # Load after a first standard-library-only archive extraction is impossible by design;
        # therefore use the running tool's sibling Proof B only to extract candidate, then load
        # candidate's own code for the actual comparison/extraction semantics.
        here=Path(__file__).resolve().parent
        spec=importlib.util.spec_from_file_location('_ugk_proof_b_bootstrap',here/'proof_model_b.py')
        boot=importlib.util.module_from_spec(spec); assert spec and spec.loader; spec.loader.exec_module(boot)
        boot._safe_extract(str(candidate),str(cd))
        proof=_load_proof(cd)
        proof._safe_extract(str(baseline),str(bd))
        bu=proof._ugk_files(str(bd)); cu=proof._ugk_files(str(cd))
        px=lambda f:f.replace(os.sep,'/').replace('\\','/')
        changed=sorted(set([px(f) for f in cu if bu.get(f)!=cu[f]]+[px(f) for f in bu if f not in cu]))
        deriver=_load_deriver(cd); intent=deriver.derive(cd)
        sub=set(intent['substrate_surface']); ver=set(intent['verification_surface']); cdx=set(intent['codex_surface'])
        def cls(f):
            if f.startswith('ugk/conformance/'): return 'verification'
            if f.startswith('ugk/codex/'): return 'codex'
            return 'substrate'
        undeclared={'substrate':[],'verification':[],'codex':[]}
        observed={'substrate':[],'verification':[],'codex':[]}
        for f in changed:
            k=cls(f); observed[k].append(f)
            allowed={'substrate':sub,'verification':ver,'codex':cdx}[k]
            if f not in allowed: undeclared[k].append(f)
        ok=not any(undeclared.values())
        body={
            'schema':SCHEMA,'verdict':'OBSERVED_DIFF_CONFINED' if ok else 'UNBOUND_OBSERVED_SUCCESSOR_DRIFT',
            'baseline_sha256':bsha,'candidate_sha256':csha,
            'surface_derivation_root':intent['surface_root'],'surface_counts':intent['counts'],
            'observed_counts':{k:len(v) for k,v in observed.items()}|{'total':len(changed)},
            'observed_changed_paths':changed,'undeclared':undeclared,
            'claim_boundary':'Observed exact-byte diff is independent evidence from governed intent. This court establishes confinement only; it grants no authority or standing.',
            'authority_effect':'NONE','standing_effect':'MINT_ADMISSIBILITY_EVIDENCE_ONLY'
        }
        body['receipt_commitment']=hashlib.sha256(b'UGK.OBSERVED.SUCCESSOR.DIFF.v1\0'+canon(body)).hexdigest()
        return ok,body

def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--baseline',required=True); ap.add_argument('--candidate',required=True); ap.add_argument('--out')
    a=ap.parse_args(); ok,r=evaluate(Path(a.baseline).resolve(),Path(a.candidate).resolve())
    if a.out: Path(a.out).write_text(json.dumps(r,indent=2,sort_keys=True)+'\n')
    print(json.dumps(r,indent=2,sort_keys=True)); return 0 if ok else 1
if __name__=='__main__': raise SystemExit(main())
