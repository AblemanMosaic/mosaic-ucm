#!/usr/bin/env python3
"""Build portable plans and qualify the native HLIR finalization stage."""
import argparse,json,sys
from pathlib import Path
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from mcct_portable6 import plan,campaign as c
from mcct_general2 import frontend as f
from mcct_general3 import direct
from mcct_portable5 import emit

def fresh(path):
    p=path.resolve()
    if p.exists() or p==ROOT or ROOT in p.parents:raise ValueError('NEW_OUTPUT_OUTSIDE_SOURCE_REQUIRED')
    return p

def main():
    p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest='op',required=True);s.add_parser('discover')
    b=s.add_parser('plan');b.add_argument('--target',choices=c.MODELS,required=True);b.add_argument('--source',type=Path,action='append',required=True);b.add_argument('--config',type=Path,required=True);b.add_argument('--out',type=Path,required=True)
    b=s.add_parser('build-finalizer');b.add_argument('--host',choices=('x86_64',*c.MODELS),required=True);b.add_argument('--out',type=Path,required=True)
    b=s.add_parser('qualify');b.add_argument('--out',type=Path,required=True);b.add_argument('--predecessor',type=Path);b.add_argument('--authorize-fixture-execution',action='store_true',required=True)
    b=s.add_parser('verify');b.add_argument('--evidence',type=Path,required=True);b.add_argument('--predecessor',type=Path)
    a=p.parse_args()
    try:
        if a.op=='discover':v=c.load(ROOT/'spec/maturity5r5-abi.json')
        elif a.op=='plan':
            im=f.link([f.compile_module(x.read_bytes()) for x in a.source],c.load(a.config));r=plan.lower(im,a.target);out=fresh(a.out);out.mkdir();(out/'plan.bin').write_bytes(r);v={'image_root':im['image_root'],'target':a.target,'plan':c.blob(r),**c.BOUND}
        elif a.op=='build-finalizer':
            im,_=plan.make();out=fresh(a.out)
            if a.host=='x86_64':direct.write(im,out)
            else:out.mkdir();art,_=emit.build(im,a.host);[(out/n).write_bytes(b) for n,b in art.items()];(out/'entry.elf').chmod(0o755)
            v={'host':a.host,'image':c.blob((out/'entry.elf').read_bytes()),**c.BOUND}
        elif a.op=='qualify':v=c.qualify(fresh(a.out),a.authorize_fixture_execution,a.predecessor)
        else:v=c.verify(a.evidence.resolve(),a.predecessor)
        print(json.dumps(v,sort_keys=True,indent=2));return 0
    except (ValueError,OSError,RuntimeError) as e:print(json.dumps({'status':'HELD','reason':str(e),**c.BOUND}));return 2
if __name__=='__main__':raise SystemExit(main())
