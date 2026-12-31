#!/usr/bin/env python3
"""Verify consolidated lowering against exact Batch J artifact bytes without importing its code."""
import argparse,sys,zipfile,json
from pathlib import Path
sys.dont_write_bytecode=True;sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from mcct_common import ROOT,read,sha,digest,need,dump
from mcct_h.lower import lower
from mcct_g.lower import PROFILES
from mcct_g.elf import build
from mcct.model import root
from mcct_d.llvm import emit as llvm
from mcct_f.gimple import emit as gimple
p=argparse.ArgumentParser();p.add_argument('--parent-evidence',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();pin=next(r for r in read(ROOT/'spec/history-lock.json') if r['file']=='MCCT-BATCH-J-R001-CLEAN-REPLAY.zip');need(sha(a.parent_evidence)==pin['sha256'],'PARENT_PIN');prefix='MCCT-BATCH-J-R001-CLEAN-REPLAY/'
with zipfile.ZipFile(a.parent_evidence) as z:
    def readj(n):return json.loads(z.read(prefix+n))
    corpus=readj('corpus.json');lanes=readj('lanes.json');rows=[];count=0
    for p,(x,m,*_) in PROFILES.items():
        lane=next(l for l in lanes if l['lane']==p);raw=z.read(prefix+lane['region_artifact']);regions=lane['regions'];fs=[]
        for r in corpus:
            need(root(r['graph'])==r['graph_root'],'GRAPH_ROOT');c,_,_=lower(r['graph'],p,'COMPACT');rr=regions[r['symbol']];need(c==raw[rr['file_offset']:rr['file_offset']+rr['size_bytes']] and digest(c)==rr['region_sha256'],'REFRACTOR_PARITY');fs.append((r['symbol'],c));count+=1
        obj,_,_=build(fs,x,m);need(obj==raw,'OBJECT_PARITY');rows.append({'profile':p,'functions':len(fs),'object_sha256':digest(obj)})
    ll=llvm([{'computation':r['symbol'][5:],'graph':r['graph']} for r in corpus]);gi=gimple([(r['symbol'],r['graph']) for r in corpus]);need(ll.encode()==z.read(prefix+'input.ll') and gi.encode()==z.read(prefix+'input.gimple.c'),'PROJECTION_PARITY')
    dump(a.out,{'status':'PASS','parent_sha256':pin['sha256'],'exact_riscv_regions':count,'exact_riscv_objects':len(rows),'exact_llvm_and_gimple_projections':2,'rows':rows,'authority_effect':'NONE'})
