#!/usr/bin/env python3
import argparse,sys
from pathlib import Path
sys.dont_write_bytecode=True;sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from mosaic_mcct.bootstrap.campaign import campaign
p=argparse.ArgumentParser()
for x in ('private','parent-history','work','out'):p.add_argument('--'+x,type=Path,required=True)
a=p.parse_args();campaign(a.private,a.parent_history,a.work,a.out)
