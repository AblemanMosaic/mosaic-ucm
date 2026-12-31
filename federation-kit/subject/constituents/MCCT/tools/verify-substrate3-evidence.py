#!/usr/bin/env python3
import sys,argparse,json
from pathlib import Path
sys.dont_write_bytecode=True;sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from mosaic_mcct.substrate3.passive import verify_evidence
p=argparse.ArgumentParser();p.add_argument('evidence',type=Path)
for n in ('private','parent-history','work'):p.add_argument('--'+n,type=Path,required=True)
a=p.parse_args();print(json.dumps(verify_evidence(a.evidence,a.private,a.parent_history,a.work),sort_keys=True,indent=2))
