#!/usr/bin/env python3
"""POSIX local durable checkpoint sidecar. No production grant or native memory image.
Existing operator-controlled directory, same local filesystem, single writer assumed.
Every read validates external pins and replays through the pinned native process.
"""
import argparse, hashlib, json, os, re, subprocess, sys, tempfile
from pathlib import Path
LIMIT=65536

def need(ok, msg):
    if not ok: raise ValueError(msg)
def canonical(v): return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def sha(b): return hashlib.sha256(b).hexdigest()
def pin(s):
    need(isinstance(s,str) and re.fullmatch(r'[0-9a-f]{64}',s) is not None,'invalid pin');return s
def load_bytes(b):
    need(0<len(b)<=LIMIT,'checkpoint size');v=json.loads(b);need(canonical(v)==b,'noncanonical checkpoint');return v

def native(binary,binary_pin,op,args,q):
    need(sha(binary.read_bytes())==pin(binary_pin),'binary pin mismatch')
    z=subprocess.run([str(binary),op,*args],input=canonical(q),capture_output=True,timeout=90,check=True)
    v=json.loads(z.stdout);need(z.stdout==canonical(v)+b'\n','native output mismatch');return v

def validate(binary,binary_pin,root,b):
    c=load_bytes(b);need(c['checkpoint_root']==pin(root),'checkpoint pin mismatch');need(sha(canonical({k:v for k,v in c.items() if k!='checkpoint_root'}))==root,'checkpoint hash mismatch')
    out=native(binary,binary_pin,'checkpoint-check',[root],{'checkpoint':c,'expected_checkpoint_root':root});need(out['checkpoint_root']==root and out['standing']=='LOCAL_CHECKPOINT_CORRESPONDENCE' and out['authority_effect']=='NONE','native correspondence');return c

def fsync_dir(store):
    fd=os.open(store,os.O_RDONLY|os.O_DIRECTORY)
    try: os.fsync(fd)
    finally: os.close(fd)
def put(store,binary,binary_pin,root,b):
    validate(binary,binary_pin,root,b);dest=store/(root+'.json');fd,tmp=tempfile.mkstemp(prefix='.pending-',dir=store)
    try:
        with os.fdopen(fd,'wb') as f: f.write(b);f.flush();os.fsync(f.fileno())
        try: os.link(tmp,dest) # atomic create, never overwrite committed content
        except FileExistsError: need(dest.read_bytes()==b,'existing content differs')
        fsync_dir(store)
    finally:
        os.unlink(tmp);fsync_dir(store)
    return {'schema':'mosaic.cgre.r5.checkpoint-store.v1','checkpoint_root':root,'file_sha256':sha(b),'standing':'LOCAL_DURABLE_COMMIT','authority_effect':'NONE','current_use':'NOT_ESTABLISHED'}
def get(store,binary,binary_pin,root):
    p=store/(pin(root)+'.json');need(p.is_file() and not p.is_symlink(),'checkpoint absent');need(p.stat().st_size<=LIMIT,'checkpoint size');return validate(binary,binary_pin,root,p.read_bytes())
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('operation',choices=['put','get','resume']);p.add_argument('--store',type=Path,required=True);p.add_argument('--binary',type=Path,required=True);p.add_argument('--binary-sha256',required=True);p.add_argument('--checkpoint-root',required=True);p.add_argument('--resume-request-root');a=p.parse_args();need(os.name=='posix','POSIX only');store=a.store.resolve();need(store.is_dir(),'existing store required');binary=a.binary.resolve();root=pin(a.checkpoint_root)
    if a.operation=='put': out=put(store,binary,a.binary_sha256,root,sys.stdin.buffer.read(LIMIT+1))
    else:
        c=get(store,binary,a.binary_sha256,root)
        if a.operation=='get':out=c
        else:
            raw=sys.stdin.buffer.read(8*1024*1024+1);need(len(raw)<=8*1024*1024,'resume input size');q=json.loads(raw);need(canonical(q)==raw and q['checkpoint']==c,'resume checkpoint mismatch');rp=pin(a.resume_request_root);need(sha(raw)==rp,'resume request pin');out=native(binary,a.binary_sha256,'checkpoint-resume',[root,rp],q)
    print(canonical(out).decode('ascii'))
if __name__=='__main__': main()
