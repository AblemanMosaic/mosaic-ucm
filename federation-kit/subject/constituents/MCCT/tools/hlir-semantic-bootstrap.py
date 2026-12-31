#!/usr/bin/env python3
"""Native semantic bootstrap candidate: no live effects or authority."""
import argparse,json,sys
from pathlib import Path
sys.dont_write_bytecode=True;ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from mcct_boot4r2 import campaign as c
from mcct_general2.frontend import read_json

def outpath(p):
    p=p.resolve()
    if p.exists() or p==ROOT or ROOT in p.parents:raise ValueError('NEW_OUTPUT_OUTSIDE_SOURCE_REQUIRED')
    return p

def main():
    p=argparse.ArgumentParser(description=__doc__);q=p.add_subparsers(dest='op',required=True);q.add_parser('discover');a=q.add_parser('build');a.add_argument('--out',required=True,type=Path);a=q.add_parser('qualify');a.add_argument('--out',required=True,type=Path);a.add_argument('--authorize-fixture-execution',action='store_true',required=True);a=q.add_parser('verify');a.add_argument('--evidence',required=True,type=Path);a=q.add_parser('receive');a.add_argument('--source',required=True,type=Path);a.add_argument('--tape',required=True,type=Path);a.add_argument('--out',required=True,type=Path);z=p.parse_args()
    try:
        if z.op=='discover':r=read_json(ROOT/'spec/maturity4r2-abi.json')
        elif z.op=='build':r={'artifact':str(c.build(outpath(z.out))),'executed':False,**c.BOUND}
        elif z.op=='qualify':r=c.qualify(outpath(z.out),z.authorize_fixture_execution)
        elif z.op=='receive':
            from mcct_boot4r2.semantic import receive
            raw=z.source.read_bytes();tape=z.tape.read_bytes();obj=receive(raw,tape);d=outpath(z.out);d.mkdir(parents=True);c.save(d/'object.json',obj);r={'object_root':obj['object_root'],'source_sha256':obj['source_sha256'],'native_object_generation':False,**c.BOUND}
        else:r=c.verify(z.evidence.resolve())
        print(json.dumps(r,indent=2,sort_keys=True));return 3 if r.get('status')=='HELD_WITNESS_DISAGREEMENT' else 0
    except (ValueError,OSError,RuntimeError) as e:print(json.dumps({'status':'HELD','reason':str(e),**c.BOUND}));return 2
if __name__=='__main__':raise SystemExit(main())
