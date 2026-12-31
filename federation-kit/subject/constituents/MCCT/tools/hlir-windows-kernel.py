#!/usr/bin/env python3
"""Direct Windows PE32+/COFF pure kernel receiver and bounded qualification."""
import argparse,json,sys
from pathlib import Path
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from mcct_win5 import campaign as c,emit,inspect
from mcct_lift5 import lift

def new(p):
    p=p.resolve()
    if p.exists() or p==ROOT or ROOT in p.parents:raise ValueError('NEW_OUTPUT_OUTSIDE_SOURCE_REQUIRED')
    return p

def main():
    p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest='op',required=True);s.add_parser('discover')
    b=s.add_parser('build');b.add_argument('--source',type=Path,required=True);b.add_argument('--out',type=Path,required=True)
    b=s.add_parser('qualify');b.add_argument('--out',type=Path,required=True);b.add_argument('--z3-lib',type=Path,required=True);b.add_argument('--authorize-fixture-execution',action='store_true',required=True)
    b=s.add_parser('verify');b.add_argument('--evidence',type=Path,required=True);b.add_argument('--z3-lib',type=Path,required=True)
    b=s.add_parser('windows-qualify');b.add_argument('--out',type=Path,required=True);b.add_argument('--authorize-fixture-execution',action='store_true',required=True)
    a=p.parse_args()
    try:
        if a.op=='discover':r=c.load(ROOT/'spec/maturity5r2-abi.json')
        elif a.op=='build':
            raw=a.source.read_bytes();d=new(a.out);art,m=c.artifacts(raw,d);r={'status':'CANDIDATE_ONLY','source':c.blob(raw),'artifacts':{k:c.blob(v) for k,v in art.items()},'lowering':m,'pe':inspect.read_pe(art['kernel.dll'])[2],'coff':inspect.read_coff(art['kernel.obj'])[2],**c.BOUND};c.save(d/'build.json',r)
        elif a.op=='qualify':r=c.qualify(new(a.out),a.z3_lib,a.authorize_fixture_execution)
        elif a.op=='verify':r=c.verify(a.evidence.resolve(),a.z3_lib)
        else:
            from mcct_win5.windows import qualify
            r=qualify(new(a.out),a.authorize_fixture_execution)
        print(json.dumps(r,indent=2,sort_keys=True));return 2 if r.get('status')=='HELD' else 0
    except (ValueError,OSError,RuntimeError,KeyError,RecursionError) as e:print(json.dumps({'status':'HELD','reason':str(e),**c.BOUND}));return 2
if __name__=='__main__':raise SystemExit(main())
