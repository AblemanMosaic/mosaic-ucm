#!/usr/bin/env python3
"""Turn 6 R002 source-bound computational receiver."""
import argparse,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from mcct_substrate6r2 import model as m,campaign as c
from mcct_general3 import direct

def main():
    p=argparse.ArgumentParser();s=p.add_subparsers(dest='op',required=True);s.add_parser('discover')
    b=s.add_parser('build');b.add_argument('--out',type=Path,required=True)
    q=s.add_parser('pack');q.add_argument('--source',type=Path,required=True);q.add_argument('--out',type=Path,required=True);q.add_argument('--start',type=int,default=0);q.add_argument('--count',type=int,default=0);q.add_argument('--policy',choices=['work','size'],default='work')
    q=s.add_parser('reference');q.add_argument('--wire',type=Path,required=True)
    for op in ('qualify','verify'):
        q=s.add_parser(op);q.add_argument('--out' if op=='qualify' else '--evidence',type=Path,required=True);q.add_argument('--supplementary',type=Path,required=True);q.add_argument('--cgre',type=Path,required=True)
        if op=='qualify':q.add_argument('--authorize-fixture-execution',action='store_true')
    a=p.parse_args()
    if a.op=='discover':v=json.loads((m.ROOT/'spec/maturity6r2-abi.json').read_bytes())
    elif a.op=='build':v={'status':'EMITTED_ONLY','artifact':c.blob(direct.write(m.make()[0],c.prev.external(a.out)).read_bytes()),**c.BOUND}
    elif a.op=='pack':
        m.need(0<=a.start<=4096 and 0<=a.count<=4096,'REQUEST_RANGE');raw=m.MAGIC+m.vm.words(a.start,a.count,int(a.policy=='size'))+a.source.read_bytes()
        with c.prev.external(a.out).open('xb') as stream:stream.write(raw)
        v={'status':'PACKED_NOT_VALIDATED','artifact':c.blob(raw),**c.BOUND}
    elif a.op=='reference':v=m.reference(a.wire.read_bytes())
    elif a.op=='qualify':v=c.qualify(a.out,a.supplementary,a.cgre,a.authorize_fixture_execution)
    else:v=c.verify(a.evidence,a.supplementary,a.cgre)
    print(json.dumps(v,sort_keys=True,indent=2))
if __name__=='__main__':
    try:main()
    except (ValueError,OSError) as e:print('REFUSED:',str(e),file=sys.stderr);raise SystemExit(2)
