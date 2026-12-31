#!/usr/bin/env python3
"""Direct general-region portable Linux image emitter and qualification receiver."""
import argparse,json,sys
from pathlib import Path
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from mcct_portable5 import campaign as c,emit
from mcct_general2 import frontend as f

def new(p):
    p=p.resolve()
    if p.exists() or p==ROOT or ROOT in p.parents:raise ValueError('NEW_OUTPUT_OUTSIDE_SOURCE_REQUIRED')
    return p

def main():
    p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest='op',required=True);s.add_parser('discover')
    b=s.add_parser('build');b.add_argument('--target',choices=c.TARGETS,required=True);b.add_argument('--source',type=Path,action='append',required=True);b.add_argument('--config',type=Path,required=True);b.add_argument('--out',type=Path,required=True)
    b=s.add_parser('build-stage');b.add_argument('--target',choices=c.TARGETS,required=True);b.add_argument('--stage',choices=c.parent.STAGES,required=True);b.add_argument('--out',type=Path,required=True)
    b=s.add_parser('qualify');b.add_argument('--out',type=Path,required=True);b.add_argument('--authorize-fixture-execution',action='store_true',required=True)
    b=s.add_parser('verify');b.add_argument('--evidence',type=Path,required=True)
    b=s.add_parser('target-qualify');b.add_argument('--target',choices=c.TARGETS,required=True);b.add_argument('--runner',choices=['native','qemu'],required=True);b.add_argument('--out',type=Path,required=True);b.add_argument('--authorize-fixture-execution',action='store_true',required=True)
    a=p.parse_args()
    try:
        if a.op=='discover':v=c.load(ROOT/'spec/maturity5r4-abi.json')
        elif a.op in ('build','build-stage'):
            im=c.parent.image(a.stage) if a.op=='build-stage' else f.link([f.compile_module(x.read_bytes()) for x in a.source],c.load(a.config));_,v=c.artifact(new(a.out),im,a.target,False)
        elif a.op=='qualify':v=c.qualify(new(a.out),a.authorize_fixture_execution)
        elif a.op=='verify':v=c.verify(a.evidence.resolve())
        else:v=c.target_qualify(new(a.out),a.target,a.runner,a.authorize_fixture_execution)
        print(json.dumps(v,sort_keys=True,indent=2));return 0
    except (ValueError,OSError,RuntimeError) as e:
        print(json.dumps({'status':'HELD','reason':str(e),**c.BOUND}));return 2
if __name__=='__main__':raise SystemExit(main())
