#!/usr/bin/env python3
"""Passive verification of artifacts and local execution receipts, not admission."""
import argparse,sys,struct
from pathlib import Path
sys.dont_write_bytecode=True;sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from mcct_common import ROOT,read,digest,sha,need
from mcct.model import root
from mosaic_mcct.hlir2.fixtures import cases,oracle
from mosaic_mcct.hlir2.native.lower import compile_hlir2,PROFILES
from mosaic_mcct.hlir2.native.machine import Machine,flatten,outcome
from mosaic_mcct.hlir2.native.executable import build_fixture,execute_fixture,load_fixture
p=argparse.ArgumentParser();p.add_argument('evidence',type=Path);a=p.parse_args();base=a.evidence;summary=read(base/'summary.json');calls=objects=fixtures=regions=0
for m in summary['modules']:
    n=m['module'];raw=(ROOT/'fixtures/hlir2'/f'{n}.hlir').read_bytes();vs=cases(n);ex=[oracle(n,v) for v in vs];need(read(base/n/'cases.json')==[{'input':v,'expected':e} for v,e in zip(vs,ex)],'CASE_DRIFT')
    for t,r in m['targets'].items():
        f=base/n/t;q=compile_hlir2(raw,t);abi=q['abi'];need(sha(f/'entry.o')==r['object_sha256'] and q['object']==(f/'entry.o').read_bytes(),'OBJECT_DRIFT');need(q['code']==(f/'entry.text.bin').read_bytes() and digest(q['code'])==r['code_sha256'],'CODE_DRIFT');need(read(f/'lowering.json')==q['receipt'] and read(f/'execution-ir.json')==q['execution_ir'] and read(base/n/'abi.json')==abi,'LOWERING_DRIFT');objects+=1
        mac=Machine(q['code'],t,stack_bytes=q['receipt']['stack_bytes']);obs=read(f/'execution.json');need(len(obs)==len(vs) and root(obs)==r['transcript_root'],'TRANSCRIPT_ROOT')
        for i,(v,e,w) in enumerate(zip(vs,ex,obs)):
            r2=mac.run(flatten(abi,v),abi['input_words'],abi['output_words'],seed=i%7);need(r2==w and outcome(abi,w['status_code'],w['words'])==e,'WITNESS_DRIFT');calls+=1
        for fpath in sorted(f.glob('*-executable.json')):
            d=read(fpath);label=fpath.name.split('-')[0];o=build_fixture(raw,t,d['input']);need(o['elf']==(f/(label+'.elf')).read_bytes() and o['receipt']==d['receipt'] and execute_fixture(o)==d['witness'] and d['witness']['outcome']==d['expected'],'EXECUTABLE_DRIFT');fixtures+=1
        w=read(base/('external-'+t)/'witness.json');rg=w['regions']['mcct_'+n];b=(base/('external-'+t)/'kernels.o').read_bytes();need(b[rg['file_offset']:rg['file_offset']+rg['size_bytes']]==q['code'],'EXTERNAL_REGION_DRIFT');regions+=1
        c=read(f/'mcrm.json');need(c['verdict']['mcrm']=='behavior_match' and c['expectation']['expected_stdout']==c['observation']['observed_stdout'],'MCRM_RECORD')
u=read(base/'ugk/summary.json');rr=read(base/'ugk/native-receipts.json');rows=read(base/'ugk/effect-fixtures.json');need(u['receipts']==len(rr) and u['cases']==len(rows) and u['chain_verified'],'UGK_RECORDED_COUNTS');roots={r['h_r']:r for r in rr};ncb=0
for row in rows:
    r=row['result'];need((r['status']=='OK')==(r['output_hex'] is not None),'UGK_FIXTURE_PUBLICATION')
    for d in r['native_decisions']:need(d['decision_receipt'] in roots and roots[d['decision_receipt']]['op']=='gate_admit','UGK_RECEIPT_REF');ncb+=1
need(ncb==u['callback_count'] and read(base/'ugk/unfounded.json')['callback_calls']==0,'UGK_CALLBACK_COUNTS');need(not read(base/'mcir-readiness.json')['native_readiness']['mcir_admission_granted'],'MCIR_NONCLAIM');need(calls==summary['counts']['direct_calls'] and objects==summary['counts']['direct_objects'] and fixtures==summary['counts']['direct_fixture_executables'] and regions==summary['counts']['external_exact_regions'],'COUNTS');print({'status':'PASS','direct_calls_replayed':calls,'objects':objects,'fixture_executables_replayed':fixtures,'external_region_bindings':regions,'ugk_decision_references':ncb,'authority_effect':'NONE'})
