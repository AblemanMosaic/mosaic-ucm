#!/usr/bin/env python3
import argparse,sys,json
from pathlib import Path
sys.dont_write_bytecode=True;sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from mosaic_mcct.selfhost.campaign import campaign
p=argparse.ArgumentParser()
for x in ('private','work','out'):p.add_argument('--'+x,type=Path,required=True)
a=p.parse_args();print(json.dumps(campaign(a.private,a.work,a.out),sort_keys=True,indent=2))
