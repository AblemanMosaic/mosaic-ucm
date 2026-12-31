#!/usr/bin/env python3
"""Recover exact private inputs and replay parents from a checksum-bound delivery.
Only named archive members are read; no historical binary is executed.
"""
import argparse,io,zipfile,sys,re,stat
from pathlib import Path,PurePosixPath
sys.dont_write_bytecode=True;sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from mcct_common import ROOT,need,sha,digest,read,dump
p=argparse.ArgumentParser();p.add_argument('--history',type=Path,required=True);p.add_argument('--sha256',required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();o=a.out.resolve();need(o!=ROOT and ROOT not in o.parents and not o.exists(),'NEW_OUTPUT_OUTSIDE_SOURCE');need(re.fullmatch('[a-f0-9]{64}',a.sha256) and sha(a.history)==a.sha256,'DELIVERY_PIN');pins={v['file']:v for v in read(ROOT/'spec/history-lock.json')};hist=lambda m:f'MCCT-0.{m}.0a1-EVIDENCE-AND-HISTORY.zip';prefix=lambda m:f'MCCT-0.{m}.0a1-EVIDENCE-HISTORY/'
raw=a.history.read_bytes();chain=[];outputs={}
# The outer release has no self-referential archive hash inside the core. Require
# operator-supplied expected hash and the entire declared outer manifest.
with zipfile.ZipFile(io.BytesIO(raw)) as z:
    names=z.namelist();need(len(names)==len(set(names)) and all(n.startswith(prefix(11)) and not PurePosixPath(n).is_absolute() and '..' not in PurePosixPath(n).parts and '\\' not in n and not stat.S_ISLNK(z.getinfo(n).external_attr>>16) and not n.endswith('/') for n in names),'DELIVERY_INVENTORY');manifest={}
    for l in z.read(prefix(11)+'SHA256SUMS').decode().splitlines():
        h,n=l.split('  ',1);need(n not in manifest and re.fullmatch('[a-f0-9]{64}',h),'DELIVERY_MANIFEST');manifest[n]=h
    actual={n[len(prefix(11)):]:digest(z.read(n)) for n in names if n!=prefix(11)+'SHA256SUMS'};need(actual==manifest,'DELIVERY_MANIFEST_MISMATCH');raw=z.read(prefix(11)+'history/'+hist(10))
for m in range(10,0,-1):
    n=hist(m);pin=pins[n];need(len(raw)==pin['bytes'] and digest(raw)==pin['sha256'],'HISTORY_PIN:'+n);chain.append({'file':n,'sha256':pin['sha256']})
    if m==10:outputs[n]=raw
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        if m==1:
            for f in ('MCCT-BATCH-A-R001-PRIVATE-INPUTS.zip','MCCT-BATCH-E-R001-STAGED-REPLAY.zip','MCCT-BATCH-J-R001-CLEAN-REPLAY.zip'):
                b=z.read(prefix(m)+'history/'+f);pin=pins[f];need(len(b)==pin['bytes'] and digest(b)==pin['sha256'],'HISTORICAL_INPUT_PIN:'+f);outputs[f]=b
        else:raw=z.read(prefix(m)+'history/'+hist(m-1))
o.mkdir(parents=True,exist_ok=False)
for n,b in outputs.items():(o/n).write_bytes(b)
dump(o/'recovery.json',{'schema':'mosaic.mcct.ss3.recovery.v1','delivery_sha256':a.sha256,'history_chain':chain,'outputs':{n:digest(b) for n,b in outputs.items()},'private_custody':True,'archive_executions':0,'authority_effect':'NONE'});print('PASS: exact private inputs and pinned predecessor recovered; no execution or authority')
