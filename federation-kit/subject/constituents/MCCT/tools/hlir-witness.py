#!/usr/bin/env python3
"""Reference semantics and standing witness CLI; no default executable invocation."""
import argparse,json,sys
from pathlib import Path
sys.dont_write_bytecode=True;sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from mcct_semantics.reference import PROFILES,parse,run,SourceError,InputError,Held
from mcct_semantics.service import discover,identity,normalize,qualify,verify,load_json
from mcct_semantics.evidence import from_directory,compare
p=argparse.ArgumentParser(description=__doc__);sp=p.add_subparsers(dest='op',required=True);sp.add_parser('discover')
for k in ('parse','evaluate','qualify'):
 s=sp.add_parser(k);s.add_argument('--source',type=Path,required=True);s.add_argument('--profile',choices=PROFILES)
 if k!='parse':s.add_argument('--request',type=Path,required=True)
 if k=='qualify':s.add_argument('--out',type=Path,required=True);s.add_argument('--lane',action='append');s.add_argument('--authorize-fixture-execution',action='store_true',required=True)
for k in ('verify','sh3-identities'):
 s=sp.add_parser(k);s.add_argument('--evidence',type=Path,required=True)
s=sp.add_parser('compare');s.add_argument('--request',type=Path,required=True)
a=p.parse_args()
try:
 if a.op=='discover':r=discover()
 elif a.op=='verify':r=verify(a.evidence)
 elif a.op=='sh3-identities':r=from_directory(a.evidence)
 elif a.op=='compare':r=compare(**load_json(a.request.read_bytes()))
 else:
  raw=a.source.read_bytes();q=parse(raw,a.profile)
  if a.op=='parse':r=identity(q)
  elif a.op=='evaluate':
   from mcct_semantics.service import input_value
   r={'subject':identity(q),'outcome':normalize(q,run(q,input_value(q,load_json(a.request.read_bytes()))))}
  else:r=qualify(raw,load_json(a.request.read_bytes()),a.out,profile=a.profile,lanes=a.lane,authorized=a.authorize_fixture_execution)
 print(json.dumps(r,sort_keys=True,indent=2,allow_nan=False));sys.exit(0 if r.get('status')!='HELD_OR_DISAGREEMENT' else 3)
except (SourceError,InputError,Held,ValueError,OSError) as e:
 print(json.dumps({'status':'HELD' if isinstance(e,Held) else 'SOURCE_REFUSED' if isinstance(e,SourceError) else 'REQUEST_REFUSED','reason':str(e),'authority_effect':'NONE','standing':'INFORMATION_ONLY'},sort_keys=True));sys.exit(2)
