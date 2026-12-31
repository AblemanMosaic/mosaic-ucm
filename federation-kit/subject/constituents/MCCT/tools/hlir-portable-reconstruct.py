#!/usr/bin/env python3
"""R008 portable compiler reconstruction and separate target receiver."""
import argparse,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from mcct_portable9 import rebuild as r
p=argparse.ArgumentParser();s=p.add_subparsers(dest='op',required=True);s.add_parser('discover')
a=s.add_parser('qualify');a.add_argument('--out',type=Path,required=True);a.add_argument('--authorize-fixture-execution',action='store_true')
a=s.add_parser('verify');a.add_argument('--evidence',type=Path,required=True)
a=s.add_parser('target-qualify');a.add_argument('--target',choices=r.TARGETS,required=True);a.add_argument('--runner',choices=('native','qemu'),required=True);a.add_argument('--out',type=Path,required=True);a.add_argument('--authorize-fixture-execution',action='store_true')
a=s.add_parser('prepare-host-seed');a.add_argument('--out',type=Path,required=True);a.add_argument('--authorize-fixture-execution',action='store_true')
args=p.parse_args();out=getattr(args,'out',None);fresh=out is not None and not out.exists() and not out.is_symlink()
try:
 if args.op=='discover':v=json.loads((r.ROOT/'spec/maturity5r8-abi.json').read_text())
 elif args.op=='qualify':v=r.qualify(out,args.authorize_fixture_execution)
 elif args.op=='verify':v=r.verify(args.evidence)
 elif args.op=='target-qualify':v=r.target_qualify(out,args.target,args.runner,args.authorize_fixture_execution)
 else:
  r.need(args.authorize_fixture_execution,'EXPLICIT_FIXTURE_AUTHORIZATION_REQUIRED');out=r.require_external(out);r.need(sys.platform=='linux' and r.platform.machine()=='x86_64','BUILDER_HOST');v={'seed':str(r.fresh_host(out)),**r.BOUND}
 print(json.dumps(v,indent=2,sort_keys=True))
 if v.get('status','').startswith('HELD'):raise SystemExit(2)
except (ValueError,OSError,RuntimeError) as e:
 if fresh and out.is_dir() and r.ROOT not in out.resolve().parents and out.resolve()!=r.ROOT:
  r.save(out/'held.json',{'status':'HELD','reason':str(e),**r.BOUND});r.base.seal(out)
 print('HELD:',e,file=sys.stderr);raise SystemExit(2)
