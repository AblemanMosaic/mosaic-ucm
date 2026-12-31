#!/usr/bin/env python3
"""Offline fixture-only adoption receiver. No live deployment discovery or activation."""
import argparse,json,sys
from pathlib import Path
sys.dont_write_bytecode=True;sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from mcct_substrate6r6 import campaign as c,model as m

def main():
    p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest='op',required=True);s.add_parser('discover')
    for op in ('qualify','verify'):
        q=s.add_parser(op);q.add_argument('--out' if op=='qualify' else '--evidence',type=Path,required=True)
        for n in c.ARG_NAMES:q.add_argument('--'+n,type=Path,required=True)
        if op=='qualify':q.add_argument('--authorize-fixture-execution',action='store_true',required=True)
    a=p.parse_args()
    if a.op=='discover':v=json.loads((m.ROOT/'spec/maturity6r6-abi.json').read_bytes())
    else:
        inputs={n:getattr(a,n.replace('-','_')).resolve() for n in c.ARG_NAMES};v=c.qualify(a.out,inputs,a.authorize_fixture_execution) if a.op=='qualify' else c.verify(a.evidence,inputs)
    print(json.dumps(v,sort_keys=True,indent=2))
if __name__=='__main__':
    try:main()
    except (ValueError,OSError,RuntimeError,KeyError,TypeError) as e:print('HELD:',str(e),file=sys.stderr);raise SystemExit(2)
