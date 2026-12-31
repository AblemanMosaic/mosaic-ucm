#!/usr/bin/env python3
import argparse,sys,json
from pathlib import Path
sys.dont_write_bytecode=True;sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from mosaic_mcct.selfhost2.campaign import campaign
p=argparse.ArgumentParser();p.add_argument('--private',required=True,type=Path);p.add_argument('--work',required=True,type=Path);p.add_argument('--out',required=True,type=Path);a=p.parse_args();print(json.dumps(campaign(a.private,a.work,a.out),sort_keys=True,indent=2))
