#!/usr/bin/env python3
"""Machine-operable bounded native reusable-workspace journal receiver."""
import argparse,json,sys
from pathlib import Path
sys.dont_write_bytecode=True;ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from mcct_general5 import journal,campaign
from mcct_general3 import direct
from mcct_general2.frontend import read_json

def new(p):
    p=p.resolve()
    if p.exists() or p==ROOT or ROOT in p.parents:raise ValueError('NEW_OUTPUT_OUTSIDE_SOURCE_REQUIRED')
    return p

def main():
    p=argparse.ArgumentParser(description=__doc__);sp=p.add_subparsers(dest='op',required=True);sp.add_parser('discover')
    a=sp.add_parser('build');a.add_argument('--out',type=Path,required=True);a.add_argument('--mode',choices=journal.MODES,default='plain')
    for name,field in [('qualify','out'),('verify','evidence')]:
        a=sp.add_parser(name);a.add_argument('--'+field,type=Path,required=True);a.add_argument('--supplementary',type=Path);a.add_argument('--ultra',type=Path)
        if name=='qualify':a.add_argument('--authorize-fixture-execution',action='store_true',required=True)
    z=p.parse_args()
    try:
        if z.op=='discover':r=read_json(ROOT/'spec/maturity3r5-abi.json')
        elif z.op=='build':
            im,_=journal.make(z.mode);d=new(z.out);d.mkdir();campaign.save(d/'image.json',im);path=direct.write(im,d/'direct');r={'artifact':str(path),'executed':False,**campaign.BOUND}
        elif z.op=='qualify':r=campaign.calculate(new(z.out),z.supplementary,z.ultra,z.authorize_fixture_execution)
        else:r=campaign.verify(z.evidence,z.supplementary,z.ultra)
        print(json.dumps(r,sort_keys=True,indent=2));return 3 if r.get('status')=='HELD_OR_DISAGREEMENT' or r.get('rsc_status')=='HELD_RSC_DISAGREEMENT' or r.get('benchmark_status')=='HELD_BENCHMARK_DISAGREEMENT' else 0
    except (ValueError,OSError,RuntimeError) as e:print(json.dumps({'status':'HELD','reason':str(e),**campaign.BOUND}));return 2
if __name__=='__main__':raise SystemExit(main())
