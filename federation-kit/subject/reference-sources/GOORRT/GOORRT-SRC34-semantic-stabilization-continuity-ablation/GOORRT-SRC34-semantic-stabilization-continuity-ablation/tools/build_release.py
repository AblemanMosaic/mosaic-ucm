#!/usr/bin/env python3
from __future__ import annotations
import hashlib,json,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT.parent/(ROOT.name+'.zip')
files=[]
for p in sorted(ROOT.rglob('*')):
    if p.is_file() and p.name not in {'MANIFEST.json','SHA256SUMS.txt'} and '__pycache__' not in p.parts and '.pytest_cache' not in p.parts and not p.name.endswith('.pyc'):
        b=p.read_bytes(); files.append({'path':p.relative_to(ROOT).as_posix(),'sha256':hashlib.sha256(b).hexdigest(),'size_bytes':len(b)})
manifest={'schema':'goorrt.src34.manifest.v0.1','files':files}
(ROOT/'MANIFEST.json').write_text(json.dumps(manifest,indent=2,sort_keys=True)+'\n',encoding='utf-8')
lines=[f"{x['sha256']}  {x['path']}" for x in files]+[f"{hashlib.sha256((ROOT/'MANIFEST.json').read_bytes()).hexdigest()}  MANIFEST.json"]
(ROOT/'SHA256SUMS.txt').write_text('\n'.join(lines)+'\n',encoding='utf-8')
with zipfile.ZipFile(OUT,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
    for p in sorted(ROOT.rglob('*')):
        if p.is_file() and '__pycache__' not in p.parts and '.pytest_cache' not in p.parts and not p.name.endswith('.pyc'):
            arc=f'{ROOT.name}/{p.relative_to(ROOT).as_posix()}'; info=zipfile.ZipInfo(arc,(1980,1,1,0,0,0)); info.compress_type=zipfile.ZIP_DEFLATED; info.external_attr=0o100644<<16; z.writestr(info,p.read_bytes(),compresslevel=9)
print(json.dumps({'archive':str(OUT),'sha256':hashlib.sha256(OUT.read_bytes()).hexdigest(),'size_bytes':OUT.stat().st_size,'entry_count':len(zipfile.ZipFile(OUT).infolist())},indent=2,sort_keys=True))
