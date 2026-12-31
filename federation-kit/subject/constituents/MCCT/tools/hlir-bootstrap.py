#!/usr/bin/env python3
"""Bounded native bootstrap components, research candidate only."""
import argparse,json,sys
from pathlib import Path
sys.dont_write_bytecode=True;ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from mcct_boot4 import campaign as c
from mcct_general2.frontend import read_json

def output(p):
    p=p.resolve()
    if p.exists() or p==ROOT or ROOT in p.parents:raise ValueError('NEW_OUTPUT_OUTSIDE_SOURCE_REQUIRED')
    return p

def main():
    p=argparse.ArgumentParser(description=__doc__);sp=p.add_subparsers(dest='op',required=True);sp.add_parser('discover');a=sp.add_parser('build');a.add_argument('--lane',choices=c.LANES,required=True);a.add_argument('--out',type=Path,required=True);a=sp.add_parser('qualify');a.add_argument('--out',type=Path,required=True);a.add_argument('--authorize-fixture-execution',action='store_true',required=True);a=sp.add_parser('verify');a.add_argument('--evidence',type=Path,required=True);a=sp.add_parser('inventory')
    z=p.parse_args()
    try:
        if z.op=='discover':r=read_json(ROOT/'spec/maturity4r1-abi.json')
        elif z.op=='inventory':r=read_json(ROOT/'spec/maturity4r1-inventory.json')
        elif z.op=='build':r={'artifact':str(c.build(z.lane,output(z.out))), 'executed':False,**c.BOUND}
        elif z.op=='qualify':r=c.qualify(output(z.out),z.authorize_fixture_execution)
        else:r=c.verify(z.evidence.resolve())
        print(json.dumps(r,sort_keys=True,indent=2));return 3 if r.get('status','')=='HELD_WITNESS_DISAGREEMENT' else 0
    except (ValueError,OSError,RuntimeError) as e:print(json.dumps({'status':'HELD','reason':str(e),**c.BOUND}));return 2
if __name__=='__main__':raise SystemExit(main())
