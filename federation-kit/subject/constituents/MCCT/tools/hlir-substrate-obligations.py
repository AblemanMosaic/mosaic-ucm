#!/usr/bin/env python3
"""Turn 6 R003 agent-facing native constraint/obligation receiver."""
import argparse,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from mcct_substrate6r3 import model as m,campaign as c
from mcct_general3 import direct

def main():
 p=argparse.ArgumentParser();s=p.add_subparsers(dest='op',required=True);s.add_parser('discover')
 for op in ('build','pack','reference'):
  q=s.add_parser(op);q.add_argument('--lane',choices=tuple(m.MAGIC),required=True)
  if op=='reference':q.add_argument('--wire',type=Path,required=True)
  else:q.add_argument('--out',type=Path,required=True)
  if op=='pack':
   q.add_argument('--contract',type=Path,required=True);q.add_argument('--before',type=Path);q.add_argument('--after',type=Path);q.add_argument('--supplementary',type=Path,required=True)
 for op in ('qualify','verify'):
  q=s.add_parser(op);q.add_argument('--out' if op=='qualify' else '--evidence',type=Path,required=True);q.add_argument('--supplementary',type=Path,required=True)
  if op=='qualify':q.add_argument('--authorize-fixture-execution',action='store_true')
 a=p.parse_args()
 if a.op=='discover':v=json.loads((m.ROOT/'spec/maturity6r3-abi.json').read_bytes())
 elif a.op=='build':v={'status':'EMITTED_ONLY','artifact':c.blob(direct.write(m.make(a.lane)[0],c.prev.external(a.out)).read_bytes()),**c.BOUND}
 elif a.op=='reference':v=m.reference(a.lane,a.wire.read_bytes())
 elif a.op=='pack':
  # Preserve exact input identity and reject duplicate JSON keys in the adapter.
  def read(path):
   def pairs(items):
    result={}
    for key,value in items:m.need(key not in result,'DUPLICATE_JSON_KEY');result[key]=value
    return result
   return json.loads(path.read_bytes(),object_pairs_hook=pairs)
  req={'lane':a.lane,'contract':read(a.contract)}
  if a.lane=='constraint':m.need(a.before is not None and a.after is not None,'CONFIGURATIONS_REQUIRED');req.update(before=read(a.before),after=read(a.after))
  r=c.donor(a.supplementary,req);packet=r['records'];b=bytes.fromhex(packet.pop('wire_hex'))
  with c.prev.external(a.out).open('xb') as f:f.write(b)
  v={'status':'VALIDATED_TYPED_PROJECTION','wire':c.blob(b),'contract_input':c.blob(a.contract.read_bytes()),'donor_pin':r['archive_sha256'],**packet,**c.BOUND}
 elif a.op=='qualify':v=c.qualify(a.out,a.supplementary,a.authorize_fixture_execution)
 else:v=c.verify(a.evidence,a.supplementary)
 print(json.dumps(v,sort_keys=True,indent=2))
if __name__=='__main__':
 try:main()
 except (ValueError,OSError,TypeError,KeyError) as e:print('REFUSED:',str(e),file=sys.stderr);raise SystemExit(2)
