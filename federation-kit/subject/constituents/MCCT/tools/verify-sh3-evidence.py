#!/usr/bin/env python3
"""Passive verifier: recompute source/seed/proof/corpus identities; never execute archived ELF."""
import argparse,json,sys
from pathlib import Path
sys.dont_write_bytecode=True;sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from mcct_common import read,sha,digest,need
from mcct.model import root
from mosaic_mcct.selfhost.native import build
from mosaic_mcct.selfhost.campaign import verify_elf
from mosaic_mcct.selfhost2.trace import reference_trace,decode_trace
from mosaic_mcct.selfhost3.api import VARIANTS
from mosaic_mcct.selfhost3.fixtures import sources,cases,invalid_sources
from mosaic_mcct.selfhost3.diverse import emit
from mosaic_mcct.selfhost3.proof import query,immediate_query
from mcct_e.proof import Z3
p=argparse.ArgumentParser();p.add_argument('evidence',type=Path);p.add_argument('--z3',type=Path);a=p.parse_args();d=a.evidence;s=read(d/'summary.json');boots=read(d/'bootstrap.json');m=read(d/'modules.json');rows=read(d/'observations.json');pr=read(d/'proofs.json');rf=read(d/'refusals.json');mig=read(d/'migration.json');g=read(d/'governance.json')
for k,r in [('modules_root',m),('observations_root',rows),('proof_inventory_root',pr),('refusals_root',rf),('migration_root',mig)]:need(s[k]==root(r),'ROOT_'+k)
fixed={}
need(len(boots)==len(VARIANTS),'VARIANT_COUNT')
for r,(n,src) in zip(boots,VARIANTS.items()):
    q=d/'bootstrap'/n;raw=src.read_bytes();need(r['variant']==n and r['source_sha256']==digest(raw) and r['source_bytes']==len(raw) and (q/'compiler.hlir').read_bytes()==raw,'SOURCE');b=build(raw);need((q/'python-seed.elf').read_bytes()==b['elf'] and r['python_seed_sha256']==digest(b['elf']),'SEED');t=reference_trace(raw);need((q/'reference.typed.bin').read_bytes()==t and r['typed_sha256']==digest(t) and r['typed_nodes']==len(decode_trace(t)),'TRACE');v=(q/'stage2.elf').read_bytes();verify_elf(v,v[4096:]);need(v==(q/'stage3.elf').read_bytes()==(q/'stage4.elf').read_bytes() and sha(q/'stage2.elf')==r['fixed_sha256'] and len(v)==r['fixed_bytes'] and v[4096:]==(q/'entry.text.bin').read_bytes(),'GENERATION');fixed[n]=v
    for z in r['diverse_seeds']:
        c=q/(z['tool']+'-seed.c');need(c.read_bytes()==emit(raw) and sha(q/(z['tool']+'-seed.elf'))==z['seed_sha256'] and z['output_sha256']==digest(v) and z['typed_sha256']==digest(t),'DIVERSE')
need(s['fixed_points']==[{k:v for k,v in x.items() if k!='diverse_seeds'} for x in boots],'BOOT_SUMMARY');cross=read(d/'cross-bootstrap.json');need(len(cross)==2,'CROSS_COUNT')
for r in cross:need(sha(d/'bootstrap'/r['producer']/('cross-'+r['subject']+'.elf'))==r['intermediate_sha256'] and digest(fixed[r['subject']])==r['converged_sha256'],'CROSS')
ps=[(f'prefix-{i}',query(i)) for i in range(1,49)]+[('immediate-u32',immediate_query())];need(len(pr)==len(ps)==s['proofs_unsat'],'PROOF_COUNT');sol=Z3(a.z3) if a.z3 else None
for r,(n,q) in zip(pr,ps):
    need(r['name']==n and r['status']=='unsat' and r['query_sha256']==digest(q.encode()) and (d/'proofs'/(n+'.smt2')).read_text()==q,'PROOF')
    if sol:need(sol.run(q).strip()=='unsat','SOLVER_REPLAY')
ss=list(sources());need(len(ss)==len(m)==s['modules'],'MODULE_COUNT')
for r,(n,raw,group) in zip(m,ss):
    q=d/'modules'/n;need((r['name'],r['group'],r['source_sha256'])==(n,group,digest(raw)) and (q/'source.hlir').read_bytes()==raw,'MODULE_SOURCE');t=reference_trace(raw);need(t==(q/'typed.bin').read_bytes() and r['typed_sha256']==digest(t) and r['typed_nodes']==len(decode_trace(t)),'MODULE_TYPED');arts=r['artifacts'];bs={}
    for variant in VARIANTS:
        x=(q/(variant+'.elf')).read_bytes();verify_elf(x,x[4096:]);need(arts[variant]=={'elf_sha256':digest(x),'bytes':len(x)},'MODULE_ELF');bs[variant]=x
    need(bs['baseline']==bs['prefix_eager']==bs['prefix_scan'] and len(bs['compact'])<=len(bs['baseline']) and bs['compact'][4096:]==(q/'entry.text.bin').read_bytes(),'MODULE_VARIANTS');need((q/'diverse-reference.c').read_bytes()==emit(raw),'MODULE_C');v=(q/'diverse-reference.elf').read_bytes();need(arts['c_reference']=={'elf_sha256':digest(v),'bytes':len(v)},'MODULE_C_ARTIFACT')
cs=list(cases());need(len(cs)==len(rows)==s['cases'],'CASES')
for r,(n,c,b,st,v) in zip(rows,cs):need((r['module'],r['case'],r['input_hex'],r['input_sha256'],r['expected_status'],r['expected_hex'])==(n,c,b.hex(),digest(b),st,v.hex()) and r['observations']==[{'status':st,'output_hex':v.hex(),'output_sha256':digest(v)}]*3,'CASE')
ins=invalid_sources();need(len(rf)==len(ins)==s['invalid_source_controls'],'REFUSALS')
for r,(n,b) in zip(rf,ins):need(r=={'name':n,'source_hex':b.hex(),'status':[10]*4,'output_bytes':[0]*4},'REFUSAL')
need(s['baseline_aggregate_bytes']==sum(r['artifacts']['baseline']['bytes'] for r in m) and s['compact_aggregate_bytes']==sum(r['artifacts']['compact']['bytes'] for r in m) and s['compact_smaller_modules']==sum(r['artifacts']['compact']['bytes']<r['artifacts']['baseline']['bytes'] for r in m),'SIZE')
need(g['size']['selected_configuration']['CHOICE']==min(boots,key=lambda r:r['fixed_bytes'])['variant'].upper()==s['rsc_size_selection'] and g['obligations_discharged']==0 and len(g['amcas_ir']['obligations'])==s['amcas_obligations'],'GOVERNANCE');mm=read(d/'mcrm.json');need(len(mm)==len(m) and all(r['comparison']['verdict']['mcrm']=='behavior_match' for r in mm),'MCRM')
if (d/'identity-v2.json').is_file():
    from mcct_semantics.evidence import from_directory
    v2=from_directory(d);need(read(d/'identity-v2.json')==v2,'SH3_V2_IDENTITIES');need(g['rsc_contract']['subject']['source_roots']==['sha256:'+v2['subject_root']],'SH3_V2_GOVERNANCE_BINDING')
print(json.dumps({'status':'PASS','compiler_variants':len(boots),'diverse_seed_artifacts':sum(len(r['diverse_seeds']) for r in boots),'module_artifacts':len(m)*5,'outcomes':len(cs)*3,'primitive_queries_replayed':len(pr) if sol else 0,'archived_execution':False,'standing':'INFORMATION_ONLY','authority_effect':'NONE'},sort_keys=True))
