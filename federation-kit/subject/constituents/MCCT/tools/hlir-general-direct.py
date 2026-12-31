#!/usr/bin/env python3
"""Machine-operable direct general HLIR compiler; external output only."""
import argparse,json,sys
from pathlib import Path
sys.dont_write_bytecode=True;ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from mcct_general2.frontend import read_json
from mcct_general3 import direct,campaign

def new(p):
    p=p.resolve()
    if p.exists() or p==ROOT or ROOT in p.parents:raise ValueError('NEW_OUTPUT_OUTSIDE_SOURCE_REQUIRED')
    return p

def main():
    p=argparse.ArgumentParser(description=__doc__);sp=p.add_subparsers(dest='op',required=True);sp.add_parser('discover')
    a=sp.add_parser('build');a.add_argument('--image',type=Path,required=True);a.add_argument('--out',type=Path,required=True)
    a=sp.add_parser('qualify');a.add_argument('--out',type=Path,required=True);a.add_argument('--supplementary',type=Path);a.add_argument('--authorize-fixture-execution',action='store_true',required=True)
    a=sp.add_parser('verify');a.add_argument('--evidence',type=Path,required=True);a.add_argument('--supplementary',type=Path)
    z=p.parse_args()
    try:
        if z.op=='discover':r=read_json(ROOT/'spec/maturity3r3-abi.json')
        elif z.op=='build':q=direct.write(read_json(z.image),new(z.out));r={'artifact':str(q),'executed':False,**direct.BOUND}
        elif z.op=='qualify':r=campaign.calculate(new(z.out),z.supplementary,z.authorize_fixture_execution)
        else:r=campaign.verify(z.evidence,z.supplementary)
        print(json.dumps(r,sort_keys=True,indent=2));return 3 if r.get('status')=='HELD_OR_DISAGREEMENT' else 0
    except (ValueError,OSError,RuntimeError) as e:print(json.dumps({'status':'HELD','reason':str(e),**direct.BOUND}));return 2
if __name__=='__main__':raise SystemExit(main())
