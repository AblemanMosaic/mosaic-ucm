#!/usr/bin/env python3
"""Derive the governed r177->r178 UGK continuity intent from the r178 protected registry."""
from __future__ import annotations
import hashlib,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
def canon(v): return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()
def derive(root:Path=ROOT):
    reg=json.loads((root/'construction/release_r178/PROTECTED-SURFACE-REGISTRY.json').read_text())
    paths=sorted(reg.get('continuity_intent_paths',[]))
    sub=sorted(p for p in paths if p.startswith('ugk/') and not p.startswith('ugk/conformance/') and not p.startswith('ugk/codex/'))
    ver=sorted(p for p in paths if p.startswith('ugk/conformance/'))
    cdx=sorted(p for p in paths if p.startswith('ugk/codex/'))
    body={'schema':'ugk.r178.successor-intent-surface.v1','release':'r178','predecessor':'r177','registry_commitment':reg.get('commitment'),'substrate_surface':sub,'verification_surface':ver,'codex_surface':cdx,'counts':{'substrate':len(sub),'verification':len(ver),'codex':len(cdx),'total':len(sub)+len(ver)+len(cdx)},'authority_effect':'NONE','standing_effect':'NONE','claim_boundary':'Governed intent only; exact observed predecessor->candidate byte confinement is a separate court.'}
    body['surface_root']=hashlib.sha256(b'UGK.R178.SUCCESSOR.INTENT.v1\0'+canon(body)).hexdigest(); return body
if __name__=='__main__': print(json.dumps(derive(),indent=2,sort_keys=True))
