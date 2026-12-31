#!/usr/bin/env python3
"""Native general-profile compiler bootstrap and passive evidence receiver."""
import argparse,json,sys
from pathlib import Path
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from mcct_boot4r4 import campaign as c,model as m

def new(p):
    p=p.resolve()
    if p.exists() or p==ROOT or ROOT in p.parents:raise ValueError('NEW_OUTPUT_OUTSIDE_SOURCE_REQUIRED')
    return p

def main():
    p=argparse.ArgumentParser(description=__doc__);q=p.add_subparsers(dest='op',required=True);q.add_parser('discover')
    a=q.add_parser('build');a.add_argument('--out',type=Path,required=True);a.add_argument('--conventional-witnesses',action='store_true')
    a=q.add_parser('request');a.add_argument('--linked',type=Path,required=True);a.add_argument('--config',type=Path,required=True);a.add_argument('--out',type=Path,required=True)
    a=q.add_parser('qualify');a.add_argument('--out',type=Path,required=True);a.add_argument('--supplementary',type=Path);a.add_argument('--authorize-fixture-execution',action='store_true',required=True)
    a=q.add_parser('verify');a.add_argument('--evidence',type=Path,required=True);a.add_argument('--supplementary',type=Path)
    z=p.parse_args()
    try:
        if z.op=='discover':r=c.load(ROOT/'spec/maturity4r4-abi.json')
        elif z.op=='build':r={'seeds':{k:{n:str(v) for n,v in vs.items()} for k,vs in c.build_seed(new(z.out),z.conventional_witnesses).items()},'executed':False,**m.BOUND}
        elif z.op=='request':
            b=m.request(z.linked.read_bytes(),c.load(z.config));new(z.out).write_bytes(b);r={**c.blobid(b),'semantic_validation':False,**m.BOUND}
        elif z.op=='qualify':r=c.qualify(new(z.out),z.supplementary,z.authorize_fixture_execution)
        else:r=c.verify(z.evidence.resolve(),z.supplementary)
        print(json.dumps(r,indent=2,sort_keys=True));return 0
    except (ValueError,OSError,RuntimeError) as e:
        print(json.dumps({'status':'HELD','reason':str(e),**m.BOUND}));return 2
if __name__=='__main__':raise SystemExit(main())
