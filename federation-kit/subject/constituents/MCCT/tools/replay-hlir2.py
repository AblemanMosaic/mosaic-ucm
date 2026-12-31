#!/usr/bin/env python3
import argparse,sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from mosaic_mcct.hlir2.campaign import campaign
p=argparse.ArgumentParser();p.add_argument('--private',type=Path,required=True);p.add_argument('--work',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--only',nargs='+');a=p.parse_args();campaign(a.private,a.work,a.out,a.only)
