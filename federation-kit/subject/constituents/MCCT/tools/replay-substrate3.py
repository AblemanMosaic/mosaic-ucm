#!/usr/bin/env python3
"""Explicit opt-in replay of freshly generated local fixture executables."""
import argparse,sys,json
from pathlib import Path
sys.dont_write_bytecode=True;sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from mosaic_mcct.substrate3.campaign import campaign
p=argparse.ArgumentParser()
for n in ('private','parent-history','work','out'):p.add_argument('--'+n,required=True,type=Path)
p.add_argument('--authorize-fixture-execution',required=True,action='store_true');a=p.parse_args();print(json.dumps(campaign(a.private,a.parent_history,a.work,a.out),sort_keys=True,indent=2))
