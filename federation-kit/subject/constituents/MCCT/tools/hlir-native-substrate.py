#!/usr/bin/env python3
"""Turn 6 R001 native computational substrate receiver."""
import argparse,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from mcct_substrate6 import model as m,campaign as c
from mcct_general3 import direct

def main():
    p=argparse.ArgumentParser();s=p.add_subparsers(dest='op',required=True);s.add_parser('discover');b=s.add_parser('build');b.add_argument('--out',type=Path,required=True)
    for op in ('pack-vm','pack-co'):
        q=s.add_parser(op);q.add_argument('--request',type=Path,required=True);q.add_argument('--out',type=Path,required=True)
    q=s.add_parser('reference');q.add_argument('--wire',type=Path,required=True)
    q=s.add_parser('qualify');q.add_argument('--out',type=Path,required=True);q.add_argument('--supplementary',type=Path,required=True);q.add_argument('--authorize-fixture-execution',action='store_true')
    q=s.add_parser('verify');q.add_argument('--evidence',type=Path,required=True);q.add_argument('--supplementary',type=Path,required=True)
    a=p.parse_args()
    if a.op=='discover':v=json.loads((m.ROOT/'spec/maturity6r1-abi.json').read_bytes())
    elif a.op=='build':
        path=direct.write(m.make()[0],c.external(a.out));v={'status':'EMITTED_ONLY','artifact':c.blob(path.read_bytes()),**m.BOUND}
    elif a.op in ('pack-vm','pack-co'):
        r=json.loads(a.request.read_bytes());b=m.pack_vm(r['registers'],r['instructions'],r['max_steps']) if a.op=='pack-vm' else m.pack_co(r);out=c.external(a.out)
        with out.open('xb') as stream:stream.write(b)
        v={'status':'PACKED','artifact':c.blob(b),**m.BOUND}
    elif a.op=='reference':v=m.reference(a.wire.read_bytes())
    elif a.op=='qualify':v=c.qualify(a.out,a.supplementary,a.authorize_fixture_execution)
    else:v=c.verify(a.evidence,a.supplementary)
    print(json.dumps(v,sort_keys=True,indent=2))
if __name__=='__main__':
    try:main()
    except (ValueError,OSError) as e:print('REFUSED:',str(e),file=sys.stderr);raise SystemExit(2)
