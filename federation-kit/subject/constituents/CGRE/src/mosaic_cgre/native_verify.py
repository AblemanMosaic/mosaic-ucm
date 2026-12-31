#!/usr/bin/env python3
"""Trusted-authoring sidecar: native replay plus independently checked guard receipts.
Requires the frozen reference Python module on PYTHONPATH for source admission only.
Native checker and engine are distinct processes; neither receives release authority.
"""
import argparse,hashlib,json,subprocess,sys
from pathlib import Path
from mosaic_cgre import model,runtime
from .native_runtime import verify_execute

def need(ok,msg):
 if not ok:raise ValueError(msg)
def run(binary,pin,args,v):
 binary=binary.resolve();need(hashlib.sha256(binary.read_bytes()).hexdigest()==pin,'binary identity');z=subprocess.run([str(binary),*args],input=model.canonical(v),check=True,capture_output=True,timeout=90);out=json.loads(z.stdout);need(z.stdout==model.canonical(out)+b'\n','noncanonical native result');return out

def verify(v,binary,binary_pin,checker,checker_pin,pins):
 model.shape('verify-request',v);q=v['request'];verify_execute(q);e,m=runtime.bind(q);o=v['occurrence'];need([v[k] for k in ('expected_root','expected_request_root','expected_head','expected_occurrence_root')]==pins,'external pins');need(set(o['guard_records'])==set(e['guards']),'guard domain');checks=[]
 for label,g in sorted(e['guards'].items()):
  doc=m['expressions'][g['expression']];receipt=o['guard_records'][label];need(receipt['request']==g['request'],'guard request correspondence');r=run(checker,checker_pin,[model.digest(doc),model.digest(g['request']),receipt['receipt']],{'document':doc,'receipt':receipt});need(r['receipt']==receipt['receipt'] and r['authority_effect']=='NONE','checker result identity');need(r['standing'] in ('POSITIVE_CLAIM_CHECKED','HELD_NO_NUMERICAL_CLAIM'),'checker result');checks.append({'rule':label,**r})
 replay=run(binary,binary_pin,['replay',*pins],v);need(replay['standing']=='LOCAL_REPLAY_CORRESPONDENCE' and replay['occurrence_root']==pins[3] and replay['authority_effect']=='NONE','replay correspondence')
 body={'schema':'mosaic.cgre.r5.composite-verification.v1','native_replay':replay,'numeric_checks':checks,'standing':'LOCAL_REPLAY_AND_POSITIVE_NUMERIC_CHECKS','authority_effect':'NONE','current_use':'NOT_ESTABLISHED','engine_sha256':binary_pin,'checker_sha256':checker_pin};return dict(body,verification_root=model.digest(body))
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--binary',type=Path,required=True);p.add_argument('--binary-sha256',required=True);p.add_argument('--checker',type=Path,required=True);p.add_argument('--checker-sha256',required=True);p.add_argument('pins',nargs=4);a=p.parse_args();v=model.strict_json(sys.stdin.read());out=verify(v,a.binary,a.binary_sha256,a.checker,a.checker_sha256,a.pins);sys.stdout.buffer.write(model.canonical(out)+b'\n')
if __name__=='__main__':main()
