#!/usr/bin/env python3
"""Passive check of artifact hashes, input corpus and recorded outputs; no authority."""
import argparse,sys,json,collections
from pathlib import Path
sys.dont_write_bytecode=True;sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from mcct_common import ROOT,read,sha,need
from mcct.model import root
from mosaic_mcct.hlir2.model import parse,evaluate,composition
from mosaic_mcct.hlir2.fixtures import cases,oracle
from mosaic_mcct.hlir2.llvm import outcome
p=argparse.ArgumentParser();p.add_argument('evidence',type=Path);a=p.parse_args();e=a.evidence;summary=read(e/'summary.json');count=0;checked=0
for row in summary['modules']:
    n=row['module'];d=e/n;raw=(ROOT/'fixtures/hlir2'/f'{n}.hlir').read_bytes();v=cases(n);expected=[oracle(n,x) for x in v];need(root(expected)==row['expected_transcript'] and row['ir_root']==parse(raw)['ir_root'] and row['composition_root']==root(composition(raw)),'MODEL_BINDING');need(row['ucl_artifact_sha256']==sha(d/'ucl-compiled.json') and row['llvm_sha256']==sha(d/'entry.ll'),'IR_BINDING');r=read(d/'cases.json');need(len(r)==len(v)==row['cases'],'CASE_COUNT');abi=read(d/'abi.json')
    for k,x,y in zip(r,v,expected):need(k['input']==x and k['expected']==k['local']==k['ucl']==y and evaluate(raw,x)==y,'OUTCOME_BINDING');count+=1
    for lane in ('O0','O2','wasm'):
        l=row['lanes'][lane];obs=read(d/(lane+'-runtime.json'));need(root(obs)==l['transcript'] and len(obs)==len(expected),'TRANSCRIPT_BINDING')
        for (s,words),y in zip(obs,expected):need(outcome(abi,s,words)==y and (not s or words==[0xdeadbeef]*abi['output_words']),'RECORDED_DIVERGENCE');checked+=1
        if lane=='wasm':need(sha(d/'entry.wasm')==l['object'],'WASM_HASH')
        else:need(sha(d/(lane+'.o'))==l['object'] and sha(d/(lane+'.so'))==l['shared'],'NATIVE_HASH')
    for lane in ('rv32i','rv64im','aarch64'):need(sha(d/(lane+'.o'))==row['lanes'][lane]['object'],'CROSS_OBJECT_HASH')
    gov=read(d/'governance.json');need(gov['amcas_ir']['ir_root']==row['amcas_ir_root'] and gov['obligations_discharged']==0 and gov['omitted_contract_control']['status']=='REFUSED_INADMISSIBLE','GOVERNANCE_BINDING')
need(count==summary['counts']['local_calls']==summary['counts']['ucl_calls'] and checked==summary['counts']['native_calls']+summary['counts']['wasm_calls'],'COUNTS')
print(json.dumps({'status':'PASS','modules':len(summary['modules']),'case_records':count,'native_wasm_records':checked,'authority_effect':'NONE','standing':'INFORMATION_ONLY'},sort_keys=True))
