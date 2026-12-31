#!/usr/bin/env python3
"""R007 source-bound native portable lowering CLI."""
import argparse,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from mcct_portable8 import lower,campaign
from mcct_general3 import direct
from mcct_portable5 import emit
from mcct_general2 import frontend as f
p=argparse.ArgumentParser();s=p.add_subparsers(dest='op',required=True);s.add_parser('discover')
a=s.add_parser('build-lowerer');a.add_argument('--host',choices=('x86_64',*lower.TARGETS),required=True);a.add_argument('--out',type=Path,required=True)
a=s.add_parser('request');a.add_argument('--target',choices=lower.TARGETS,required=True);a.add_argument('--source',type=Path,action='append',required=True);a.add_argument('--config',type=Path,required=True);a.add_argument('--out',type=Path,required=True)
a=s.add_parser('qualify');a.add_argument('--out',type=Path,required=True);a.add_argument('--authorize-fixture-execution',action='store_true')
a=s.add_parser('verify');a.add_argument('--evidence',type=Path,required=True)
args=p.parse_args()
try:
 if args.op=='discover':v=json.loads((lower.ROOT/'spec/maturity5r7-abi.json').read_text())
 elif args.op=='build-lowerer':
  im,_=lower.make()
  if args.host=='x86_64':path=direct.write(im,args.out);v={'path':str(path),'artifact':campaign.blob(path.read_bytes())}
  else:
   arts,meta=emit.build(im,args.host);args.out.mkdir(parents=True,exist_ok=False)
   for n,b in arts.items():(args.out/n).write_bytes(b)
   v=meta
 elif args.op=='request':
  cfg=f.read_json(args.config);ss=[x.read_bytes() for x in args.source];raw=lower.expected_request(ss,cfg,args.target);args.out.mkdir(parents=True,exist_ok=False);(args.out/'request.bin').write_bytes(raw);v=campaign.blob(raw)
 elif args.op=='qualify':v=campaign.qualify(args.out,args.authorize_fixture_execution)
 else:v=campaign.verify(args.evidence)
 print(json.dumps(v,sort_keys=True,indent=2))
except (ValueError,OSError) as e:print('HELD:',e,file=sys.stderr);raise SystemExit(2)
