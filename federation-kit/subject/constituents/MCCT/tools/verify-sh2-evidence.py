#!/usr/bin/env python3
"""Passive replay of identities and semantic expectations; no archived ELF execution."""
import sys,argparse
from pathlib import Path
sys.dont_write_bytecode=True;sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from mcct_common import ROOT,read,sha,digest,need
from mosaic_mcct.selfhost.native import build
from mosaic_mcct.selfhost.model import parse
from mosaic_mcct.selfhost.campaign import verify_elf
from mosaic_mcct.selfhost2.fixtures import COMPILER,sources,cases,invalid_sources
from mosaic_mcct.selfhost2.trace import reference_trace,decode_trace
import json
p=argparse.ArgumentParser();p.add_argument('evidence',type=Path);a=p.parse_args();d=a.evidence;s=read(d/'summary.json');b=d/'bootstrap';meta=read(b/'bootstrap.json');raw=COMPILER.read_bytes();seed=build(raw)
need(raw==(b/'compiler.hlir').read_bytes() and seed['elf']==(b/'stage1.elf').read_bytes(),'SH2_SEED');need(meta==s['bootstrap'] and meta['source_sha256']==digest(raw),'BOOTSTRAP_SOURCE');t=reference_trace(raw);need(t==(b/'reference.typed.bin').read_bytes(),'BOOT_TRACE');gens=[]
for i in range(1,5):
    q=b/f'stage{i}.elf';v=q.read_bytes();verify_elf(v,v[4096:]);need(meta['stages'][i-1]['sha256']==sha(q) and meta['stages'][i-1]['bytes']==len(v),'GEN_BINDING');need((b/f'stage{i}.typed.bin').read_bytes()==t,'GEN_TRACE');gens.append(v)
need(gens[0]!=gens[1] and gens[1]==gens[2]==gens[3],'GEN_FIXED_POINT');rows=read(d/'modules.json');need(sha(d/'modules.json')==s['module_inventory_sha256'],'MODULE_SUMMARY');ss=list(sources());need(len(rows)==len(ss)==s['modules'],'MODULE_COUNT')
for (n,r,grp),m in zip(ss,rows):
    q=d/'modules'/n;need(m['name']==n and m['group']==grp and (q/'source.hlir').read_bytes()==r and m['source_sha256']==digest(r),'MODULE_SOURCE');p0=parse(r);need(m['ir_root']==p0['ir_root'],'MODULE_IR');rr=build(r);need(rr['elf']==(q/'python-reference.elf').read_bytes() and m['reference_elf_sha256']==digest(rr['elf']),'MODULE_REFERENCE');v=(q/'native.elf').read_bytes();verify_elf(v,v[4096:]);need(v==(q/'native-next.elf').read_bytes() and v[4096:]==(q/'entry.text.bin').read_bytes() and digest(v)==m['native_elf_sha256'] and len(v)==m['native_bytes'],'MODULE_NATIVE');tt=reference_trace(r);need(tt==(q/'reference.typed.bin').read_bytes()==(q/'native.typed.bin').read_bytes() and m['typed_sha256']==digest(tt) and m['typed_nodes']==len(decode_trace(tt)),'MODULE_TRACE')
obs=read(d/'observations.json');need(sha(d/'observations.json')==s['observations_sha256'],'OBS_SUMMARY');cs=list(cases());need(len(obs)==len(cs)==s['module_execution_cases'],'CASE_COUNT')
for (n,c,a0,st,v),o in zip(cs,obs):
    need((o['module'],o['case'],o['input_sha256'],o['input_bytes'],o['status'],o['expected_sha256'])==(n,c,digest(a0),len(a0),st,digest(v)),'CASE_ID');need(bytes.fromhex(o['input_hex'])==a0 and bytes.fromhex(o['expected_hex'])==v,'CASE_BYTES');need(o['observations']==[{'status':st,'output_sha256':digest(v),'output_hex':v.hex()}]*3,'CASE_OUTCOMES')
rs=read(d/'refusals.json');need(sha(d/'refusals.json')==s['refusals_sha256'],'REFUSAL_SUMMARY');ins=invalid_sources();need(len(rs)==len(ins)==s['source_refusal_controls'],'REFUSAL_COUNT')
for (n,r),row in zip(ins,rs):need((d/'refusals'/f'{n}.hlir').read_bytes()==r and row=={'case':n,'source_sha256':digest(r),'statuses':[10,10],'published_bytes':[0,0]},'REFUSAL_RECORD')
mc=read(d/'mcrm.json');need(len(mc)==s['mcrm_matches'] and all(x['comparison']['verdict']['mcrm']=='behavior_match' for x in mc),'MCRM_RECORDS');g=read(d/'governance.json');need(g['requirement_count']==s['requirements'] and len(g['amcas_ir']['obligations'])==s['obligations'] and g['amcas_ir']['ir_root']==s['amcas_ir_root'] and g['obligations_discharged']==0,'AMCAS_RECORD')
print(json.dumps({'status':'PASS','generations':4,'exact_native_fixed_point':True,'typed_projections':len(rows)+1,'module_artifacts':len(rows)*3,'cases':len(cs),'recorded_execution_observations':len(cs)*3,'source_refusals':len(rs),'archived_native_execution':False,'standing':'INFORMATION_ONLY','authority_effect':'NONE'},sort_keys=True,indent=2))
