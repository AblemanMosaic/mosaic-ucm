#!/usr/bin/env python3
"""Fixture-only UGK integration; never points at a pre-existing deployment."""
import argparse,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from mcct_substrate6r4 import model as m,campaign as c

def main():
    p=argparse.ArgumentParser();s=p.add_subparsers(dest='op',required=True);s.add_parser('discover')
    for op in ('qualify','verify'):
        q=s.add_parser(op);q.add_argument('--out' if op=='qualify' else '--evidence',type=Path,required=True);q.add_argument('--supplementary',type=Path,required=True);q.add_argument('--private',type=Path,required=True)
        if op=='qualify':q.add_argument('--authorize-fixture-execution',action='store_true')
    a=p.parse_args()
    if a.op=='discover':v=json.loads((m.ROOT/'spec/maturity6r4-abi.json').read_bytes())
    elif a.op=='qualify':v=c.qualify(a.out,a.supplementary,a.private,a.authorize_fixture_execution)
    else:v=c.verify(a.evidence,a.supplementary,a.private)
    print(json.dumps(v,sort_keys=True,indent=2))
if __name__=='__main__':
    try:main()
    except (ValueError,OSError,TypeError,KeyError) as exc:print('REFUSED:',str(exc),file=sys.stderr);raise SystemExit(2)
