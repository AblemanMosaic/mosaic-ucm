#!/usr/bin/env python3
"""Compare inherited structured and bootstrap realization bytes with pinned history."""
import sys,zipfile,tempfile,argparse
from pathlib import Path
sys.dont_write_bytecode=True;sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from mcct_common import ROOT,read,sha,digest,need,dump
from mosaic_mcct.bootstrap.campaign import parent_parity
from mosaic_mcct.bootstrap.application import build_encoder_app,build_chain_app
from mosaic_mcct.bootstrap.encoder import stage0,pack
p=argparse.ArgumentParser();p.add_argument('--parent-history',required=True,type=Path);p.add_argument('--out',required=True,type=Path);a=p.parse_args();pins={r['file']:r['sha256'] for r in read(ROOT/'spec/history-lock.json')};need(sha(a.parent_history)==pins['MCCT-0.5.0a1-EVIDENCE-AND-HISTORY.zip'],'SH_PARENT_PIN');prefix='MCCT-0.5.0a1-EVIDENCE-HISTORY/';h4name='MCCT-0.4.0a1-EVIDENCE-AND-HISTORY.zip'
with zipfile.ZipFile(a.parent_history) as z, tempfile.TemporaryDirectory() as tmp:
    t=Path(tmp);h4=t/h4name;h4.write_bytes(z.read(prefix+'history/'+h4name));need(sha(h4)==pins[h4name],'SH_H4_PIN');p=parent_parity(h4,t)
    rs={}
    for n,f in [('encoder',build_encoder_app),('chain',build_chain_app)]:
        q=f();old=z.read(prefix+'turn4/clean-out/'+n+'/compiler.elf');need(old==q['elf'],'SH_BOOTSTRAP_PARITY');rs[n]=digest(old)
    b,r=stage0();need(b['code']==z.read(prefix+'turn4/clean-out/encoder/stage0.text.bin') and pack(r)==z.read(prefix+'turn4/clean-out/encoder/stage0.records.bin'),'SH_ENCODER_SEED_PARITY')
    dump(a.out,{'status':'PASS','parent_history_sha256':sha(a.parent_history),'structured_and_portable':p,'bootstrap_elf_hashes':rs,'encoder_seed_words':len(r),'authority_effect':'NONE'})
