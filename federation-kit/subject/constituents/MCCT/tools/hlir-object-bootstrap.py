#!/usr/bin/env python3
"""Native object/link bootstrap CLI. Explicit execution only for fresh fixtures."""
import argparse,sys,json,struct
from pathlib import Path
sys.dont_write_bytecode=True;ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from mcct_boot4r3 import campaign as c,model as m
from mcct_general2.frontend import read_json

def new(p):
 p=p.resolve()
 if p.exists() or p==ROOT or ROOT in p.parents:raise ValueError('NEW_OUTPUT_OUTSIDE_SOURCE_REQUIRED')
 return p

def main():
 p=argparse.ArgumentParser(description=__doc__);q=p.add_subparsers(dest='op',required=True);q.add_parser('discover')
 a=q.add_parser('build');a.add_argument('--lane',choices=m.CONFIGS,required=True);a.add_argument('--out',type=Path,required=True)
 a=q.add_parser('frame');a.add_argument('--entry',nargs=2,required=True);a.add_argument('--object',type=Path,action='append',required=True);a.add_argument('--out',type=Path,required=True)
 a=q.add_parser('receive');a.add_argument('--object',type=Path,required=True)
 a=q.add_parser('qualify');a.add_argument('--out',type=Path,required=True);a.add_argument('--authorize-fixture-execution',action='store_true',required=True)
 a=q.add_parser('verify');a.add_argument('--evidence',type=Path,required=True)
 z=p.parse_args()
 try:
  if z.op=='discover':r=read_json(ROOT/'spec/maturity4r3-abi.json')
  elif z.op=='build':r={'artifact':str(c.build(z.lane,new(z.out))),'executed':False,**m.BOUND}
  elif z.op=='frame':
   # Byte transport only, not a semantic projection. Untrusted objects require receive first.
   b=m.frame([p.read_bytes() for p in z.object],z.entry);o=new(z.out);o.write_bytes(b);r={'bytes':len(b),'sha256':c.sha(b),'semantic_validation':False,**m.BOUND}
  elif z.op=='receive':
   b=z.object.read_bytes();s,_,rows=m.unpack_object(b);r={'status':'PASS_SOURCE_CORRESPONDENCE','object_sha256':c.sha(b),'source_sha256':c.sha(s),'interface_rows':len(rows),'hosted_receiver':True,**m.BOUND}
  elif z.op=='qualify':r=c.qualify(new(z.out),z.authorize_fixture_execution)
  else:r=c.verify(z.evidence.resolve())
  print(json.dumps(r,indent=2,sort_keys=True));return 3 if r.get('status')=='HELD_WITNESS_DISAGREEMENT' else 0
 except (ValueError,OSError,RuntimeError,struct.error) as e:print(json.dumps({'status':'HELD','reason':str(e),**m.BOUND}));return 2
if __name__=='__main__':raise SystemExit(main())
