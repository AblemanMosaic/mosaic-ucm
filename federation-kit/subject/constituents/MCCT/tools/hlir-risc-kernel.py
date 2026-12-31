#!/usr/bin/env python3
"""Direct AArch64/RV64IM kernel objects and fixed-roster qualification."""
import argparse,json,sys
from pathlib import Path
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from mcct_risc5 import campaign as c,emit,inspect,target
from mcct_lift5 import lift

def new(p):
    p=p.resolve()
    if p.exists() or p==ROOT or ROOT in p.parents:raise ValueError('NEW_OUTPUT_OUTSIDE_SOURCE_REQUIRED')
    return p

def main():
    p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest='op',required=True);s.add_parser('discover')
    b=s.add_parser('build');b.add_argument('--target',choices=emit.TARGETS,required=True);b.add_argument('--source',type=Path,required=True);b.add_argument('--out',type=Path,required=True)
    b=s.add_parser('build-hlir');b.add_argument('--target',choices=emit.TARGETS,required=True);b.add_argument('--source',type=Path,action='append',required=True);b.add_argument('--arity',type=int,choices=range(5),required=True);b.add_argument('--out',type=Path,required=True)
    b=s.add_parser('qualify');b.add_argument('--out',type=Path,required=True);b.add_argument('--z3-lib',type=Path,required=True);b.add_argument('--authorize-fixture-execution',action='store_true',required=True)
    b=s.add_parser('verify');b.add_argument('--evidence',type=Path,required=True);b.add_argument('--z3-lib',type=Path,required=True)
    b=s.add_parser('target-qualify');b.add_argument('--target',choices=emit.TARGETS,required=True);b.add_argument('--runner',choices=('native','qemu'),default='native');b.add_argument('--out',type=Path,required=True);b.add_argument('--authorize-fixture-execution',action='store_true',required=True)
    a=p.parse_args()
    try:
        if a.op=='discover':r=c.load(ROOT/'spec/maturity5r3-abi.json')
        elif a.op in ('build','build-hlir'):
            if a.op=='build':
                raw=a.source.read_bytes();art,m=emit.build(raw,a.target);sources=[raw]
            else:
                sources=[p.read_bytes() for p in a.source];art,m=emit.lower(sources,lift.config(a.arity),('lifted','fkernel'),a.arity,a.target)
            d=new(a.out);d.mkdir(parents=True)
            for k,v in art.items():(d/k).write_bytes(v)
            code,meta=inspect.function(art['kernel.o'],emit.TARGETS[a.target][1],1);c.need(code==art['kernel.text'],'OBJECT_CODE');r={'status':'CANDIDATE_ONLY','sources':[c.blob(b) for b in sources],'lowering':m,'structure':meta,'artifacts':{k:c.blob(v) for k,v in art.items()},**c.BOUND};c.save(d/'build.json',r)
        elif a.op=='qualify':r=c.qualify(new(a.out),a.z3_lib,a.authorize_fixture_execution)
        elif a.op=='verify':r=c.verify(a.evidence.resolve(),a.z3_lib)
        else:r=target.qualify(new(a.out),a.target,a.runner,a.authorize_fixture_execution)
        print(json.dumps(r,indent=2,sort_keys=True));return 2 if r.get('status')=='HELD' else 0
    except (ValueError,OSError,RuntimeError,KeyError,IndexError,RecursionError) as e:print(json.dumps({'status':'HELD','reason':str(e),**c.BOUND}));return 2
if __name__=='__main__':raise SystemExit(main())
