#!/usr/bin/env python3
import argparse,hashlib,json,subprocess,sys,tempfile,zipfile
from pathlib import Path
from lineage_input import frozen_reference
ROOT=Path(__file__).resolve().parents[1]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 p=argparse.ArgumentParser();p.add_argument('--binary',type=Path,required=True);p.add_argument('--checker',type=Path,required=True);p.add_argument('--search-evidence',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();assert not a.out.resolve().is_relative_to(ROOT)
 with tempfile.TemporaryDirectory() as t:
  ref=frozen_reference();assert sha(ref)=='c828669858a6b3b3e08f1ba9e14de877558d9b5df089b6c57ea424798190e1de';zipfile.ZipFile(ref).extractall(t);r=Path(t)/'mosaic-cgre';subprocess.run([sys.executable,'-B',str(r/'VERIFY.py')],check=True,capture_output=True);sys.path[:0]=[str(r/'src'),str(r/'tests')];from mosaic_cgre import model;from test_runtime import pins;from verify_occurrence import verify
  ev=json.loads(a.search_evidence.read_bytes());assert ev['binary_sha256']==sha(a.binary);rows=[]
  for x in ev['bindings']:
   v=pins(x['request'],x['occurrence']);p0=[v[k] for k in ('expected_root','expected_request_root','expected_head','expected_occurrence_root')];result=verify(v,a.binary,sha(a.binary),a.checker,sha(a.checker),p0);rows.append({'case':x['case'],'verification':result})
  a.out.write_text(json.dumps({'schema':'mosaic.cgre.r5.composite-court.v1','cases':rows,'count':len(rows),'authority_effect':'NONE'},indent=2,sort_keys=True)+'\n');print('composite checks:',len(rows))
if __name__=='__main__':main()
