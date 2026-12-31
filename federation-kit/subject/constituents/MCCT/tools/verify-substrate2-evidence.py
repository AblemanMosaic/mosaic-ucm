#!/usr/bin/env python3
"""Passive reference replay. Never executes archived binaries or loads archived libraries."""
import argparse,sys,zipfile,json
from pathlib import Path
sys.dont_write_bytecode=True;sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from mcct_common import ROOT,read,sha,digest,need
from mcct.model import root
from mosaic_mcct.substrate2.api import *
from mosaic_mcct.substrate2.fixtures import canonical_values,rsc_cases,graph_history,graph_cases
from mosaic_mcct.substrate2.campaign import profile_functions,expected_rsc,projected_tessera,upstream_graph_result,compile_contracts,parent_base
from mosaic_mcct.substrate1.sources import bind_sources,inventory
from mosaic_mcct.substrate1.api import source as source1,decode_result
from mosaic_mcct.substrate1.fixtures import vm_cases
from mosaic_mcct.selfhost3.api import seed
from mosaic_mcct.selfhost.model import parse
from mosaic_mcct.selfhost2.trace import reference_trace
from mosaic_mcct.selfhost.campaign import verify_elf
p=argparse.ArgumentParser();p.add_argument('evidence',type=Path)
for k in ('private','parent-history','graph-evidence','work'):p.add_argument('--'+k,required=True,type=Path)
a=p.parse_args();e=a.evidence;s=read(e/'summary.json');need(s['authority_effect']=='NONE' and s['standing']=='INFORMATION_ONLY','BOUNDARY');base=parent_base(a.parent_history)
deps,bindings=bind_sources(a.private,a.work);need(bindings==read(e/'dependencies.json') and inventory(deps)==read(e/'source-inventory.json')==read(ROOT/'spec/substrate1-source-surfaces.json'),'SOURCE_BINDING')
from ucm.native_core import build_native_program,lower_native_program,execute_native_reference
from uclop.canonical import Refusal
from mosaic_cgre.runtime import rewrite,execute
from mosaic_cgre.model import Refusal as GRefusal
from ugk.orchestration.canonical import commitment
boot=read(e/'bootstrap.json');b=seed('compact');need((e/'bootstrap/compiler.hlir').read_bytes()==b['source'] and (e/'bootstrap/seed.elf').read_bytes()==b['elf'],'SEED');need(boot==s['bootstrap'] and sha(e/'bootstrap/stage2.elf')==sha(e/'bootstrap/stage3.elf')==boot['stage2_sha256']==boot['stage3_sha256'],'FIXED_POINT')
with zipfile.ZipFile(a.parent_history) as z:
    for n in ('bootstrap/stage2.elf','sha256/entry.elf','ucl_native_i64/entry.elf'):need(z.read(next(x for x in z.namelist() if x.endswith('/clean-out/'+n)))==(e/n).read_bytes(),'PARENT_PARITY')
comps=read(e/'components.json');need(comps==s['components'] and [r['name'] for r in comps]==['sha256','ucl_native_i64',*NAMES],'COMPONENTS')
for r in comps:
    n=r['name'];d=e/n;raw=source(n) if n in NAMES else source1(n);code=(d/'entry.text.bin').read_bytes();elf=(d/'entry.elf').read_bytes();need((d/'source.hlir').read_bytes()==raw and digest(raw)==r['source_sha256'] and parse(raw)['ir_root']==r['local_ir_root'],'SOURCE');need((d/'typed.bin').read_bytes()==reference_trace(raw) and sha(d/'typed.bin')==r['typed_sha256'],'TYPED');need(digest(code)==r['code_sha256'] and digest(elf)==r['elf_sha256'] and len(elf)==r['bytes'] and verify_elf(elf,code)==read(d/'elf-check.json'),'ELF')
for n,r in read(e/'c-witnesses/builds.json').items():
    need(r['source_sha256']==sha(deps['CGRE_CORE']/'native/src/cgrk_rel.c')==sha(e/'c-witnesses/cgrk_rel.c') and r['header_sha256']==sha(deps['CGRE_CORE']/'native/include/cgrk_rel.h')==sha(e/'c-witnesses/cgrk_rel.h') and r['binary_sha256']==sha(e/'c-witnesses'/f'{n}.so'),'C_WITNESS')
cf=profile_functions();can=read(e/'canonical-cases.json');cfi=[(n,v,k,'mcct.ss2.fixture.v1' if k=='UGK_ORCHESTRATION' else None) for n,v in canonical_values() for k in cf]
rr=read(e/'rsc-cases.json');rf=list(rsc_cases(base));need(len(rr)==len(rf)==s['rsc_cases'],'RSC_DENOMINATOR')
for r,(n,c,xs) in zip(rr,rf):
    act=decode_rsc(bytes.fromhex(r['native_hex']),c,xs);exp,sel,proj=expected_rsc(c,xs);need(r=={'name':n,'contract':c,'candidates':xs,'request_sha256':digest(pack_rsc(c,xs)),'native_hex':r['native_hex'],'native':exp,'reference':exp,'upstream_selection':sel,'tessera_projection':proj} and act==exp and projected_tessera(c,act)==proj,'RSC_ROW:'+n);cfi.append((n+'-projection',proj,'UCL_OP',None))
need(len(can)==len(cfi)==s['canonical_cases'],'CANONICAL_DENOMINATOR')
for r,(n,v,k,domain) in zip(can,cfi):
    raw=cf[k](v);h=commitment(domain,v) if domain else digest(raw);need(r=={'name':n,'value':v,'profile':k,'domain':domain,'request_sha256':digest(pack_canonical(v,k)),'canonical_hex':raw.hex(),'native_sha256':h,'expected_sha256':h,'native_exit':0},'CANONICAL_ROW:'+n)
vm=read(e/'ucl-cases.json');vf=list(vm_cases());need(len(vm)==len(vf)==s['ucl_programs'],'UCL_DENOMINATOR');holds=[]
for r,f in zip(vm,vf):
    pr=build_native_program(program_id=f['name'],registers=f['registers'],max_steps=f['max_steps'],instructions=f['instructions'],expected_result_i64=f['expected_result_i64']);wire=pack_ucl(pr);proj=lower_native_program(pr);h=digest(proj)
    try:exp=execute_native_reference(pr)
    except Refusal as ex:exp={'status':'REFUSED','reason':ex.code}
    sr=pr['program_root'] if len(pr['instructions'])<=128 and len(pr['registers'])<=128 else None
    if sr is None:holds.append(f['name'])
    else:need(digest(cf['UCL_OP']({k:v for k,v in pr.items() if k!='program_root'}))==sr,'SOURCE_ROOT')
    act=decode_result(bytes.fromhex(r['native_vm_hex']),h,pr['expected_result_i64'] if not f['expected_refusal'] else None);act.pop('authority_effect',None)
    need(act==exp and r=={'case':f['name'],'program':pr,'request_sha256':digest(wire),'projection_hex':proj.hex(),'projection_sha256':h,'native_source_root':sr,'native_vm_hex':r['native_vm_hex'],'expected':exp,'native':act,'lower_exit':0,'vm_exit':0},'UCL_ROW:'+f['name'])
need(holds==read(e/'canonical-source-holds.json') and len(holds)==s['ucl_source_canonical_holds'],'SOURCE_HOLDS')
gr=read(e/'graph-rewrites.json');occ=read(e/'graph-occurrences.json');need(len(gr)==s['graph_rewrites'] and len(occ)==s['graph_occurrences'],'GRAPH_DENOMINATOR')
for r in gr:
    g,i,m=r['graph'],r['instructions'],r['match'];wire,bind=pack_graph(g,i,m);exp=upstream_graph_result(rewrite,g,i,m);act=decode_graph(bytes.fromhex(r['native_hex']),bind);need(bind==r['binding'] and digest(wire)==r['request_sha256'] and exp==act==r['native']==r['reference'] and r['c']=={k:exp for k in ('gcc','clang')},'GRAPH_ROW')
hist=list(graph_history(a.graph_evidence));need(len(hist)==len(occ),'GRAPH_HISTORY');cursor=0
for r,(n,req,old) in zip(occ,hist):
    start=cursor
    def cb(g,i,m):
        global cursor
        row=gr[cursor];cursor+=1;need((g,i,m)==(row['graph'],row['instructions'],row['match']),'GRAPH_OCCURRENCE_INPUT');act=row['native'];need(act['status']=='APPLIED','GRAPH_OCCURRENCE_STATUS');return act['graph'],act['fresh']
    ref=execute(req);act=execute(req,rewriter=cb);need(ref==act==old==r['native_occurrence'] and n==r['name'] and r['native_rewrites']==list(range(start,cursor)) and r['occurrence_root']==ref['occurrence_root'] and r['request_root']==ref['request_root'],'GRAPH_OCCURRENCE')
for n,g,i,m in graph_cases():
    row=gr[cursor];cursor+=1;need((n,g,i,m)==(row['fixture'],row['graph'],row['instructions'],row['match']),'GRAPH_FIXTURE')
need(cursor==len(gr),'GRAPH_COMPLETENESS');ctrl=read(e/'controls.json');need(len(ctrl)==s['controls'] and all(r['status']!=0 and r['output_hex']=='' for r in ctrl),'CONTROLS')
need({k:root(v) for k,v in [('canonical',can),('ucl',vm),('rsc',rr),('graph',gr),('occurrences',occ),('controls',ctrl)]}==s['roots'],'ROOTS');need(compile_contracts(comps,base)==read(e/'governance.json'),'AMCAS');from jnana_mcir_admission_readiness import evaluate
h=read(e/'mcir-hold.json');need(evaluate(h['inputs'])==h['result'] and not h['result']['admission_ready'],'MCIR_HOLD');need(all(r['comparison']['verdict']['mcrm']=='behavior_match' for r in read(e/'mcrm.json')),'MCRM_RECORDED')
print(json.dumps({'status':'PASS','canonical':len(can),'ucl':len(vm),'rsc':len(rr),'graph':len(gr),'occurrences':len(occ),'components':len(comps),'authority_effect':'NONE','standing':'INFORMATION_ONLY','scope':'PASSIVE_REFERENCE_REPLAY_NOT_EXECUTION_OR_ADMISSION'},sort_keys=True))
