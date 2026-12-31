#!/usr/bin/env python3
"""Finalize the bounded Turn-3 interpreter recurrence matrix from exact-archive lane receipts."""
from __future__ import annotations
import argparse, json
from pathlib import Path
REQUIRED=(('CPython','3.13'),('CPython','3.12'))

def finalize(paths:list[Path], archive_sha256:str)->dict:
    lanes=[]; failures=[]
    for p in paths:
        try: r=json.loads(p.read_text(encoding='utf-8'))
        except Exception as e: failures.append(f'unreadable:{p.name}:{type(e).__name__}'); continue
        if r.get('schema')!='ugk.adversarial-grade.cross-interpreter-lane.v1' or not r.get('pass'):
            failures.append('invalid_lane:'+p.name); continue
        if r.get('archive_sha256')!=archive_sha256: failures.append('archive_mismatch:'+p.name)
        lanes.append(r)
    found={(r.get('environment',{}).get('implementation'), '.'.join(str(r.get('environment',{}).get('python_version','')).split('.')[:2])):r for r in lanes}
    missing=[f'{impl} {ver}' for impl,ver in REQUIRED if (impl,ver) not in found]
    digests={r.get('probe_digest') for r in lanes}
    recurrence=(not failures and not missing and len(digests)==1)
    return {"schema":"ugk.adversarial-grade.cross-interpreter-matrix.v1","archive_sha256":archive_sha256,
            "required_lanes":[f'{a} {b}' for a,b in REQUIRED],"observed_lanes":sorted(f'{a} {b}' for a,b in found),
            "missing_lanes":missing,"probe_digests":sorted(x for x in digests if x),"failures":failures,
            "established":recurrence,"disposition":"ESTABLISHED" if recurrence else ("REFUSED" if failures or len(digests)>1 else "NOT_ESTABLISHED"),
            "standing_effect":"BOUNDED_CROSS_INTERPRETER_RECURRENCE_ONLY" if recurrence else "NONE"}

def main()->int:
    ap=argparse.ArgumentParser(); ap.add_argument('--archive-sha256',required=True); ap.add_argument('--output',required=True); ap.add_argument('lanes',nargs='+'); a=ap.parse_args()
    out=finalize([Path(x) for x in a.lanes],a.archive_sha256); Path(a.output).write_text(json.dumps(out,indent=2,sort_keys=True)+'\n')
    print(json.dumps(out,sort_keys=True)); return 0 if out['established'] else 3 if out['disposition']=='NOT_ESTABLISHED' else 1
if __name__=='__main__': raise SystemExit(main())
