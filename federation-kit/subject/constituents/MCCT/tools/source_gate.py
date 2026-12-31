#!/usr/bin/env python3
import argparse,sys,json
from pathlib import Path
sys.dont_write_bytecode=True;sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from mcct_c.source import plan,verify_release
p=argparse.ArgumentParser();s=p.add_subparsers(dest='op',required=True);a=s.add_parser('plan');a.add_argument('--lane',required=True);a.add_argument('--workspace',required=True,type=Path);a.add_argument('--jobs',type=int,default=2);a=s.add_parser('verify');a.add_argument('--archive',type=Path,required=True);a.add_argument('--signature',type=Path,required=True);a.add_argument('--keyring',type=Path,required=True);a.add_argument('--keyring-sha256',required=True);a.add_argument('--signer',required=True);a=p.parse_args();r=plan(a.lane,a.workspace,a.jobs) if a.op=='plan' else verify_release(a.archive,a.signature,a.keyring,a.keyring_sha256,a.signer);print(json.dumps(r,sort_keys=True,indent=2))
