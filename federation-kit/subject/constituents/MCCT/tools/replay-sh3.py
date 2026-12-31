#!/usr/bin/env python3
import argparse,json,sys
from pathlib import Path
sys.dont_write_bytecode=True;sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from mosaic_mcct.selfhost3.campaign import campaign
p=argparse.ArgumentParser();p.add_argument('--private',required=True,type=Path);p.add_argument('--parent-history',required=True,type=Path);p.add_argument('--work',required=True,type=Path);p.add_argument('--out',required=True,type=Path);p.add_argument('--z3',required=True,type=Path);a=p.parse_args();print(json.dumps(campaign(a.private,a.parent_history,a.work,a.out,a.z3),indent=2,sort_keys=True))
