#!/usr/bin/env python3
"""Recover the exact Batch A private input ZIP from the pinned predecessor history.
Does not execute, import, modify or publish any dependency.
"""
import argparse,sys,zipfile,io
from pathlib import Path
sys.dont_write_bytecode=True;sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from mcct_common import ROOT,read,digest,need,dump
p=argparse.ArgumentParser();p.add_argument('--parent-history',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();out=a.out.resolve();need(ROOT not in out.parents and ROOT!=out,'OUTPUT_OUTSIDE_SOURCE');pins={r['file']:r for r in read(ROOT/'spec/history-lock.json')};name='MCCT-0.8.0a1-EVIDENCE-AND-HISTORY.zip';raw=a.parent_history.read_bytes();chain=[]
for minor in range(8,0,-1):
    pin=pins[name];need(len(raw)==pin['bytes'] and digest(raw)==pin['sha256'],'HISTORY_PIN:'+name);chain.append({'file':name,'sha256':pin['sha256']});nextname=f'MCCT-0.{minor-1}.0a1-EVIDENCE-AND-HISTORY.zip' if minor>1 else 'MCCT-BATCH-A-R001-PRIVATE-INPUTS.zip'
    with zipfile.ZipFile(io.BytesIO(raw)) as z:raw=z.read(f'MCCT-0.{minor}.0a1-EVIDENCE-HISTORY/history/{nextname}')
    name=nextname
pin=pins[name];need(len(raw)==pin['bytes'] and digest(raw)==pin['sha256'],'PRIVATE_INPUT_PIN');out.mkdir(parents=True,exist_ok=False);(out/name).write_bytes(raw);dump(out/'recovery.json',{'schema':'mosaic.mcct.substrate1.private-recovery.v1','history_chain':chain,'private_input':pin,'private_custody':True,'authority_effect':'NONE'});print('PASS: exact private input recovered; no execution or authority')
