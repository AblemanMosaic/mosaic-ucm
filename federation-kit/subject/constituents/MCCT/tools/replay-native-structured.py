#!/usr/bin/env python3
import argparse,sys,json
from pathlib import Path
sys.dont_write_bytecode=True;sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from mosaic_mcct.hlir2.native.campaign import campaign
p=argparse.ArgumentParser();p.add_argument('--private',type=Path,required=True);p.add_argument('--parent-history',type=Path,required=True);p.add_argument('--work',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();r=campaign(a.private,a.parent_history,a.work,a.out);print(json.dumps(r['counts'],sort_keys=True))
