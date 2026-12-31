#!/usr/bin/env python3
"""Exact predecessor SH1 emission parity, no archived binaries executed."""
import argparse,sys,zipfile
from pathlib import Path
sys.dont_write_bytecode=True;sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from mcct_common import ROOT,read,sha,digest,need,dump
from mosaic_mcct.selfhost.campaign import NAMES
from mosaic_mcct.selfhost.native import build
p=argparse.ArgumentParser();p.add_argument('--parent-history',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();pins={r['file']:r['sha256'] for r in read(ROOT/'spec/history-lock.json')};need(sha(a.parent_history)==pins['MCCT-0.6.0a1-EVIDENCE-AND-HISTORY.zip'],'SH2_PARENT_HISTORY_PIN');prefix='MCCT-0.6.0a1-EVIDENCE-HISTORY/sh1/clean-out/'
rows=[]
with zipfile.ZipFile(a.parent_history) as z:
    for n in NAMES:
        b=build((ROOT/'fixtures/selfhost'/f'{n}.hlir').read_bytes());old=z.read(prefix+n+'/entry.elf');need(b['elf']==old and b['code']==z.read(prefix+n+'/entry.text.bin'),'SH1_PARITY:'+n);rows.append({'name':n,'elf_sha256':digest(old),'code_sha256':digest(b['code'])})
dump(a.out,{'status':'PASS','parent_history_sha256':sha(a.parent_history),'exact_sh1_executables':len(rows),'rows':rows,'authority_effect':'NONE'})
