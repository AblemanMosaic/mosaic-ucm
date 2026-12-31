#!/usr/bin/env python3
"""Produce source-bound symbolic actions, build the HLIR encoder and qualify the pipeline."""
import argparse,json,sys
from pathlib import Path
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from mcct_portable7 import actions as a,campaign as c
from mcct_general2 import frontend as f
from mcct_general3 import direct
from mcct_portable5 import emit

def fresh(path):
    p=path.resolve()
    if p.exists() or p==ROOT or ROOT in p.parents:raise ValueError('NEW_OUTPUT_OUTSIDE_SOURCE_REQUIRED')
    return p

def main():
    p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest='op',required=True);s.add_parser('discover')
    b=s.add_parser('actions');b.add_argument('--target',choices=c.TARGETS,required=True);b.add_argument('--source',type=Path,action='append',required=True);b.add_argument('--config',type=Path,required=True);b.add_argument('--out',type=Path,required=True)
    b=s.add_parser('build-encoder');b.add_argument('--host',choices=('x86_64',*c.TARGETS),required=True);b.add_argument('--out',type=Path,required=True)
    b=s.add_parser('qualify');b.add_argument('--out',type=Path,required=True);b.add_argument('--predecessor',type=Path);b.add_argument('--authorize-fixture-execution',action='store_true',required=True)
    b=s.add_parser('verify');b.add_argument('--evidence',type=Path,required=True);b.add_argument('--predecessor',type=Path)
    args=p.parse_args()
    try:
        if args.op=='discover':v=c.load(ROOT/'spec/maturity5r6-abi.json')
        elif args.op=='actions':
            im=f.link([f.compile_module(x.read_bytes()) for x in args.source],c.load(args.config));r=a.lower(im,args.target);out=fresh(args.out);out.mkdir();(out/'actions.bin').write_bytes(r);v={'image_root':im['image_root'],'target':args.target,'actions':c.blob(r),**c.BOUND}
        elif args.op=='build-encoder':
            im,_=a.make();out=fresh(args.out)
            if args.host=='x86_64':direct.write(im,out)
            else:out.mkdir();art,_=emit.build(im,args.host);[(out/n).write_bytes(b) for n,b in art.items()];(out/'entry.elf').chmod(0o755)
            v={'host':args.host,'image':c.blob((out/'entry.elf').read_bytes()),**c.BOUND}
        elif args.op=='qualify':v=c.qualify(fresh(args.out),args.authorize_fixture_execution,args.predecessor)
        else:v=c.verify(args.evidence.resolve(),args.predecessor)
        print(json.dumps(v,sort_keys=True,indent=2));return 0
    except (ValueError,OSError,RuntimeError) as e:print(json.dumps({'status':'HELD','reason':str(e),**c.BOUND}));return 2
if __name__=='__main__':raise SystemExit(main())
