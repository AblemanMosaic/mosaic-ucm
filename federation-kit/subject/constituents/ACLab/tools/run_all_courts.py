#!/usr/bin/env python3
"""Sequential A–E research courts. No implicit acquisition, no live models."""
import argparse, json, subprocess, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--cgre-zip',type=Path,required=True);p.add_argument('--atlas-zip',type=Path,required=True);p.add_argument('--batch-b-evidence',type=Path);p.add_argument('--work',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--cc',choices=['gcc','clang'],default='gcc');a=p.parse_args()
    work,out=a.work.resolve(),a.output.resolve()
    if any(x==ROOT or ROOT in x.parents or x.exists() for x in (work,out)) or work==out or work in out.parents or out in work.parents: p.error('require absent, disjoint work/output paths outside source')
    work.mkdir(parents=True);out.mkdir(parents=True)
    statuses={}
    for stage,script in [('A','run_experiment.py'),('B','run_batch_b.py'),('C','run_batch_c.py'),('D','run_batch_d.py'),('E','run_batch_e.py')]:
        args=[sys.executable,'-B',str(ROOT/'tools'/script),'--cgre-zip',str(a.cgre_zip.resolve()),'--work',str(work/stage),'--output',str(out/stage),'--cc',a.cc]
        if stage in ('A','B'):args+=['--atlas-zip',str(a.atlas_zip.resolve())]
        if stage=='D' and a.batch_b_evidence:args+=['--batch-b-evidence',str(a.batch_b_evidence.resolve())]
        with (out/(stage+'.log')).open('w') as log: status=subprocess.run(args,stdout=log,stderr=subprocess.STDOUT).returncode
        statuses[stage]=status
        (out/'statuses.json').write_text(json.dumps(statuses,indent=2)+'\n')
    return int(any(statuses.values()))
if __name__=='__main__':raise SystemExit(main())
