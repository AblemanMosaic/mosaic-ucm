#!/usr/bin/env python3
"""Exact model↔realization correspondence verifier for r178 onboarding hardening."""
from __future__ import annotations
import argparse,hashlib,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];
if str(ROOT) not in sys.path: sys.path.insert(0,str(ROOT))
REG=Path('construction/release_r178/PROTECTED-SURFACE-REGISTRY.json'); MODEL=Path('construction/release_r178/MODEL/COMPILED/MODEL-PACKAGE-INDEX.json'); CEIR=Path('construction/release_r178/MODEL/COMPILED/CEIR-REALIZATION-OBLIGATIONS.json')
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def canon(v): return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()
def verify(root:Path=ROOT):
 f=[]
 try:r=json.loads((root/REG).read_text());m=json.loads((root/MODEL).read_text());c=json.loads((root/CEIR).read_text())
 except Exception as e:return False,['unreadable:'+type(e).__name__],{}
 body={k:v for k,v in r.items() if k!='commitment'}
 if hashlib.sha256(b'UGK.R178.PROTECTED_SURFACE_REGISTRY.v1\0'+canon(body)).hexdigest()!=r.get('commitment'):f.append('registry_commitment_mismatch')
 if r.get('model_package_commitment')!=m.get('commitment'):f.append('model_package_commitment_mismatch')
 if r.get('compiled_obligations_commitment')!=c.get('commitment'):f.append('ceir_commitment_mismatch')
 exp={o['obligation_id'] for o in c.get('correspondence_obligations',[])};act={b['obligation_id'] for b in r.get('bindings',[])}
 if exp!=act:f.append('obligation_set_mismatch')
 for b in r.get('bindings',[]):
  if not b.get('surfaces'):f.append('empty_binding:'+b.get('obligation_id','?'))
  for x in b.get('surfaces',[]):
   p=root/x['path']
   if not p.is_file():f.append('missing:'+x['path'])
   elif sha(p)!=x['sha256']:f.append('hash:'+x['path'])
 # Frame-stationary nonclaims are exact, not prose-only.
 from ugk.self_description import current_frame
 from ugk.storage.store import EXPECTED_SCHEMA_HASH
 from ugk.storage.binding import LEGEND_HASH
 cf=current_frame()
 if cf['law_hash']!='9e3cc389d9ad28c8f17d1ebd305bebb62ea86e5fc067ed44be5482d3d9abeedf':f.append('law_moved')
 if EXPECTED_SCHEMA_HASH!='69ead67c6245d72be122ecc8c5bab3bc40360898ac4174695f14e9dda2ed86bf':f.append('schema_moved')
 if LEGEND_HASH!='d54c8ca2e5a111f513b9da80800679440ac7c2a4ce2fb52cae03f3b8d558d7ba':f.append('legend_moved')
 if cf['amendment_head']!='f2497dabeff53a6decf19a96bf0b7bd7d59f7a9cb278e9b42cb2cfa21dd10939':f.append('amendment_head_moved')
 return not f,f,r
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--root',default=str(ROOT));a=ap.parse_args();ok,f,r=verify(Path(a.root).resolve());print(json.dumps({'pass':ok,'failures':f,'registry_commitment':r.get('commitment'),'model_package_commitment':r.get('model_package_commitment'),'obligation_count':r.get('obligation_count'),'release_enforced':r.get('release_enforced'),'standing_effect':r.get('standing_effect')},indent=2,sort_keys=True));return 0 if ok else 1
if __name__=='__main__':raise SystemExit(main())
