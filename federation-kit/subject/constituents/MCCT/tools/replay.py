#!/usr/bin/env python3
import argparse,sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from mosaic_mcct.campaign import campaign
p=argparse.ArgumentParser();p.add_argument('--private',required=True,type=Path);p.add_argument('--z3',required=True,type=Path);p.add_argument('--work',required=True,type=Path);p.add_argument('--out',required=True,type=Path);a=p.parse_args();campaign(a.private,a.z3,a.work,a.out)
