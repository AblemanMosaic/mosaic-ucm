#!/usr/bin/env python3
"""Passive byte and record verifier; does not execute archived binaries."""
import sys,struct,json,re
from pathlib import Path
sys.dont_write_bytecode=True;sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from mcct_common import ROOT,read,sha,digest,need
from mosaic_mcct.selfhost.campaign import NAMES,inputs,expected_tree,expected_symbols,verify_elf
from mosaic_mcct.selfhost.model import parse,evaluate
from mosaic_mcct.selfhost.native import build
p=Path(sys.argv[1]);s=read(p/'summary.json');need(s['standing']=='INFORMATION_ONLY' and s['authority_effect']=='NONE' and s['obligations_discharged']==0,'SH_STANDING')
mods={};decode=0
for n in NAMES:
    raw=(ROOT/'fixtures/selfhost'/f'{n}.hlir').read_bytes();o=build(raw);d=p/n;need((d/'entry.elf').read_bytes()==o['elf'] and (d/'entry.text.bin').read_bytes()==o['code'] and read(d/'receipt.json')==o['receipt'] and read(d/'ir.json')==parse(raw),'SH_PASSIVE_REGEN');need(read(d/'elf-check.json')==verify_elf(o['elf'],o['code']),'SH_ELF_CHECK');dec=[];off=0
    for line in (d/'disassembly.txt').read_text().splitlines():
        m=re.match(r'^\s*([0-9a-f]+):\s+((?:[0-9a-f]{2}\s+)+)(.*)$',line)
        if m:
            b=bytes.fromhex(m[2]);need(int(m[1],16)==off and '(bad)' not in m[3] and '.byte' not in m[3],'SH_EXTERNAL_TEXT');off+=len(b);dec.append(b)
    need(b''.join(dec)==o['code'],'SH_DECODE_BYTES');decode+=len(dec);mods[n]=(raw,o['receipt'],len(dec))
rows=read(p/'observations.json');cases=list(inputs());need(len(rows)==len(cases)==s['cases'] and sha(p/'observations.json')==s['observations_sha256'],'SH_CASE_COUNT');counts={n:{'cases':0,'ok':0,'refused':0,'reference_fuel':0} for n in NAMES}
for row,(n,c,a,st,b) in zip(rows,cases):
    raw,receipt,_=mods[n];q=evaluate(raw,a);need((q['status'],q['output'])==(st,b),'SH_REFERENCE');need(row=={'module':n,'case':c,'input_hex':a.hex(),'input_sha256':digest(a),'status':st,'output_hex':b.hex(),'output_sha256':digest(b),'reference_fuel_used':q['fuel_used'],'native_elf_sha256':receipt['elf_sha256']},'SH_OBSERVATION');x=counts[n];x['cases']+=1;x['ok']+=st==0;x['refused']+=st!=0;x['reference_fuel']+=q['fuel_used']
need(s['modules']==[{**counts[n],'name':n,'code_bytes':mods[n][1]['code_bytes'],'elf_sha256':mods[n][1]['elf_sha256'],'arena_bytes':mods[n][1]['arena_bytes'],'externally_decoded_instructions':mods[n][2]} for n in NAMES],'SH_SUMMARY_MODULES')
need(s['successes']==sum(r['status']==0 for r in rows) and s['refusals']==sum(r['status']!=0 for r in rows),'SH_SUMMARY_COUNTS')
h=[]
for f in sorted((ROOT/'fixtures/selfhost').glob('*.hlir')):
    a=f.read_bytes();t=expected_tree(a);b=expected_symbols(t);h.append({'source':f.name,'source_sha256':digest(a),'tree_sha256':digest(t),'symbols_sha256':digest(b),'nodes':struct.unpack_from('<I',t)[0],'distinct_symbols':struct.unpack_from('<I',b,len(b)-4)[0]})
need(h==read(p/'handoffs.json')==s['handoffs'] and s['native_processes']==len(rows)+2*len(h),'SH_HANDOFF');g=read(p/'governance.json');need(g['requirement_count']==s['requirements'] and len(g['amcas_ir']['obligations'])==s['obligations'] and g['amcas_ir']['ir_root']==s['amcas_ir_root'] and g['parent_amcas_ir_root']==s['parent_amcas_ir_root'] and g['obligations_discharged']==0,'SH_GOVERNANCE');need(all(c['status']=='PASS_ADMISSIBLE' for c in g['configurations']) and all(c['status']=='REFUSED_INADMISSIBLE' for c in g['refusal_controls']),'SH_CONFIGURATIONS')
w=read(p/'mcrm.json');need(len(w)==s['mcrm_matches']==len(NAMES) and all(x['verdict']['mcrm']=='behavior_match' for x in w),'SH_MCRM')
print(json.dumps({'status':'PASS','regenerated_elfs':len(NAMES),'decoded_instruction_records':decode,'observations':len(rows),'handoffs':len(h),'summary_sha256':sha(p/'summary.json'),'native_reexecution':'NOT_PERFORMED_BY_PASSIVE_VERIFIER','authority_effect':'NONE'},sort_keys=True))
