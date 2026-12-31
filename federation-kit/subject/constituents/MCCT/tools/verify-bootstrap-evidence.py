#!/usr/bin/env python3
"""Passive receipt/artifact check. Does not execute any supplied native ELF."""
import sys,struct,json
from pathlib import Path
sys.dont_write_bytecode=True;sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from mcct_common import ROOT,read,need,sha,digest
from mosaic_mcct.bootstrap.encoder import SOURCE,TARGET,stage0,reference,pack,records_for
from mosaic_mcct.bootstrap.application import build_encoder_app,build_chain_app
from mosaic_mcct.bootstrap.campaign import encoder_cases
from mosaic_mcct.bootstrap import chain
from mosaic_mcct.hlir2.native.lower import compile_hlir2
from mosaic_mcct.hlir2.native.machine import SENTINEL
from mosaic_mcct.hlir2.model import evaluate
from mcct_c.elf import inspect
from mcct_c.observe import parse_symbols
out=Path(sys.argv[1]);s=read(out/'summary.json');need(s['standing']=='INFORMATION_ONLY' and s['authority_effect']=='NONE' and s['obligations_discharged']==0,'STANDING')
e=out/'encoder';c=out/'chain';p,rec=stage0();ss=read(e/'self-encoding.json');need(read(e/'stage0-records.json')==rec and (e/'stage0.records.bin').read_bytes()==pack(rec),'SEED_RECORDS');need((e/'stage0.o').read_bytes()==p['object'],'SEED_OBJECT');need(all((e/n).read_bytes()==p['code'] for n in ['stage0.text.bin','stage1-emitted.text.bin','stage2-modeled.text.bin']),'SELF_BYTES');need(ss['native_observation']['stdout_sha256']==digest(p['code']) and ss['stage0_sha256']==ss['stage1_sha256']==ss['stage2_sha256']==s['encoder']['self_region_sha256'],'SELF_RECEIPT')
for d,b in ((e,build_encoder_app()),(c,build_chain_app())):
    need((d/'compiler.elf').read_bytes()==b['elf'] and (d/'compiler.text.bin').read_bytes()==b['code'] and read(d/'receipt.json')==b['receipt'],'NATIVE_REGEN')
good,bad=encoder_cases();need(read(e/'valid-records.json')==good and read(e/'invalid-records.json')==bad,'ENCODER_CORPUS');exp=b''.join(struct.pack('<I',reference(r)) for r in good);need((e/'valid-words.bin').read_bytes()==exp,'ENCODER_WORDS');rows=read(e/'model-observations.json');need(len(rows)==len(good)+len(bad),'ENCODER_OBS_COUNT')
for r,o in zip(good+bad,rows):
    x=reference(r);need((o['status_code']==0 and o['words']==[x]) if x is not None else (o['status_code']!=0 and o['words']==[SENTINEL] and o['output_writes']==0),'ENCODER_OBS')
# Cross-check the actual externally assembled corpus's independently parsed region.
rg=inspect(e/'record-witness.o',{'mcct_record_corpus':{'size_bytes':len(exp),'value_hex':'0','section_index':2}})['regions']['mcct_record_corpus'];need((e/'record-witness.o').read_bytes()[rg['file_offset']:rg['file_offset']+rg['size_bytes']]==exp,'EXTERNAL_ENCODER_WORDS')
obs=read(e/'native-observations.json');need(len(obs)==1+len(bad)+4 and obs[0]['stdout_sha256']==digest(exp) and all(o['exit']==4 and o['output_bytes']==0 for o in obs[1:1+len(bad)]),'ENCODER_NATIVE_OBS');need([o['exit'] for o in obs[-4:]]==[0,5,0,2] and obs[-3]['output_bytes']==obs[-1]['output_bytes']==0,'STREAM_BOUNDARIES')
for r in s['encoder']['regenerated_modules']:
    n=r['module'];src=ROOT/'fixtures/hlir2'/f'{n}.hlir';src=ROOT/'fixtures/hlir3/ascii_upper.hlir' if n=='ascii_upper' else chain.CHAIN_SOURCE if n=='chain_compiler' else src;q=compile_hlir2(src.read_bytes(),TARGET);d=out/'regenerated';rs=records_for(q['receipt']['instruction_plan']);need(read(d/(n+'.records.json'))==rs and (d/(n+'.text.bin')).read_bytes()==(d/(n+'.native.text.bin')).read_bytes()==q['code'],'REGENERATED_BYTES');need(r['sha256']==r['native_observation']['stdout_sha256']==digest(q['code']),'REGENERATED_PIN')
# Object/assembler/link correspondence using fresh parsing of stored symbol records.
w=out/'external';ew=read(w/'receipt.json');need(sha(w/'kernels.o')==ew['object_sha256'] and sha(w/'witness.o')==ew['reassembled_object_sha256'] and sha(w/'linked.o')==ew['linked_object_sha256'],'EXTERNAL_OBJECTS')
for n,syfile in [('kernels','kernels-symbols.txt'),('witness','witness-symbols.txt'),('linked','linked-symbols.txt')]:
    symbols,und=parse_symbols((w/syfile).read_text());need(not und and len(symbols)==s['encoder']['external_regions'],'SYMBOLS');file=w/(n+'.o');data=file.read_bytes();regions=inspect(file,symbols)['regions']
    for nm,r in regions.items():
        expected=p['code'] if nm=='mcct_rv64_encoder' else (out/'regenerated'/(nm[5:]+'.text.bin')).read_bytes();need(data[r['file_offset']:r['file_offset']+r['size_bytes']]==expected and not r['section_relocation_tables'],'REGION_CORRESPONDENCE')
cr=list(chain.records());need(read(c/'chain-records.json')==cr and (c/'chain-records.bin').read_bytes()==pack(cr),'CHAIN_RECORDS');ce=(c/'compiled-chains.bin').read_bytes();need(ce==b''.join(chain.expected_code(r) for r in cr) and digest(ce)==s['chain']['compiled_corpus_sha256'],'CHAIN_CORPUS');need(read(c/'native-observation.json')['stdout_sha256']==digest(ce),'NATIVE_CHAIN_PIN');pairs=read(c/'execution-pairs.json');rows=read(c/'execution.json');need(len(rows)==len(cr),'CHAIN_OBS_COUNT')
for i,(r,o) in enumerate(zip(cr,rows)):
    need(o['record']==r and o['region_sha256']==digest(ce[i*28:(i+1)*28]) and o['outcomes']==[chain.semantic(r,x,y) for x,y in pairs],'CHAIN_OUTCOME')
controls=read(c/'controls.json');need([x['exit'] for x in controls]==[4]*6+[0,5,0,2] and all(x['output_bytes']==0 for x in controls if x['exit']),'CHAIN_CONTROL')
for row in s['ucl']:
    n=row['module'];src=SOURCE if n=='rv64_encoder' else chain.CHAIN_SOURCE;adapt=__import__('mosaic_mcct.bootstrap.encoder',fromlist=['values']).values if n=='rv64_encoder' else chain.values;u=read(out/(n+'.ucl-observations.json'));need(len(u)==row['cases'] and all(o['outcome']==evaluate(src.read_bytes(),adapt(o['record'])) for o in u),'UCL_OUTCOMES');need(sha(out/(n+'.compiled.json'))==row['compiled_sha256'],'UCL_PIN')
need(len(read(out/'mcrm.json'))==s['mcrm_matches'] and all(x['verdict']['mcrm']=='behavior_match' for x in read(out/'mcrm.json')),'MCRM')
print(json.dumps({'status':'PASS','encoded_records':len(good)+len(bad),'self_words':len(rec),'chain_programs':len(cr),'chain_execution_records':len(cr)*len(pairs),'external_regions':s['encoder']['external_regions']*3,'summary_sha256':sha(out/'summary.json'),'native_reexecution':'NOT_PERFORMED_BY_PASSIVE_VERIFIER','authority_effect':'NONE'},sort_keys=True))
