"""Exact predecessor-bound native construction and integrated fixture replay."""
import copy,json,platform,shutil,subprocess,sys,zipfile,random
from pathlib import Path
from mcct_common import ROOT,read,dump,digest,sha,need,env,file_identity
from mcct.model import root
from ..substrate1.sources import bind_sources,inventory
from ..substrate1.api import source as source1
from ..substrate2.api import source as source2,NAMES
from ..selfhost3.api import seed
from ..selfhost2.trace import reference_trace
from ..selfhost2.campaign import putexe,disassemble
from ..selfhost.campaign import native_run,verify_elf
from .pipeline import COMPONENTS,STANDING,chain_reference
PARENT='MCCT-0.10.0a1-EVIDENCE-AND-HISTORY.zip'
PARENT_PREFIX='MCCT-0.10.0a1-EVIDENCE-HISTORY/ss2/clean-out/'

def parent_contract(path):
    pin=next(x for x in read(ROOT/'spec/history-lock.json') if x['file']==PARENT);need(Path(path).stat().st_size==pin['bytes'] and sha(path)==pin['sha256'],'SS3_PARENT_PIN')
    with zipfile.ZipFile(path) as z:return json.loads(z.read(PARENT_PREFIX+'governance.json'))

def source(n):
    need(n in COMPONENTS,'SS3_COMPONENT')
    if n=='receipt_fold':return (ROOT/'fixtures/substrate3/receipt_fold.hlir').read_bytes()
    return source2(n) if n in NAMES else source1(n)

def chain_cases():
    rng=random.Random(110031)
    for n in (0,1,2,3,7,17,64,128):yield 'count_'+str(n),rng.randbytes(n*32),True
    yield 'repeated',bytes(32)*4,True
    yield 'partial_record',b'\0'*31,False
    yield 'over_capacity',b'\0'*(129*32),False

def compile_contracts(components,parent):
    from ucm.amcas import make_contract,compile_contract
    from ucm.realization import project_to_ucl_tessera,validate_contract
    p=read(ROOT/'contracts/amcas-contract.json');ir0=compile_contract(p);need(ir0==read(ROOT/'contracts/amcas-compiled-ir.json'),'SS3_PARENT_AMCAS');need(compile_contract(parent['amcas_contract'])==parent['amcas_ir'],'SS3_SS2_AMCAS')
    sub=root(components);c=copy.deepcopy(parent['rsc_contract']);c.pop('root',None);c['contract_id']='MCCT.SUBSTRATE.COMPOSITION';c['contract_version']='0.11.0a1';c['subject']['subject_id']='MCCT.SUBSTRATE.COMPOSITION';c['subject']['source_roots']=['sha256:'+sub];c=validate_contract(c)
    statements=[('SEMANTIC','Build exact native predecessor components through the unchanged compact fixed point.'),('SEMANTIC','Use pinned UCM source validation, canonical source root, projection and expected result as separate commitments.'),('SEMANTIC','Use typed CGRE instruction graph, execute the original occurrence runtime, and reconstruct only a closed ordered program.'),('SEMANTIC','Retain original result or refusal and compare the actual candidate result before selection.'),('SEMANTIC','Preserve baseline success as an eligibility requirement; do not convert a refused baseline into a successful selected candidate.'),('SEMANTIC','Evaluate actual byte or step costs through native RSC and compare the original selector.'),('EVIDENCE','Bind Tessera projection, native hard membership and continuity masks without a general preservation claim.'),('EVIDENCE','Bind every invocation to exact component, input/output bytes, phase, case, denominator and order.'),('EVIDENCE','Native evidence fold must correspond to its independent SHA-256 reference; do not call its digest a UGK receipt or a signature.'),('EFFECT','Use the actual UGK public fixture checkpoints and record the admission before callback, not a live grant.'),('EFFECT','Publish only immutable fixture output after the independent publication gate; no ambient real IO or activation.'),('EVIDENCE','Keep nondeterministic UGK occurrence roots separate from deterministic replay roots.'),('EVIDENCE','Verify UGK linkage and bodies using the pinned donor verifier.'),('EVIDENCE','Retain original reference implementations, predecessor bytes, explicit holds and rollback path.'),('EFFECT','Hold MCIR/CEIR admission, production UGK mediation, external CCP approval, licensing and MosaiCOS active replacement.')]
    req=[{'id':f'SS3_{i:03d}','kind':k,'statement':v,'subject_root':sub,'verifier':'MCCT_SS3_PROPOSED','evidence_required':True,'applicability':'REQUIRED'} for i,(k,v) in enumerate(statements,1)];f=copy.deepcopy(p)
    for k in ('schema','contract_root','authority_ceiling'):f.pop(k)
    f.update(integration_id='MCCT.SUBSTRATE.COMPOSITION',application={'id':'MCCT.SUBSTRATE.COMPOSITION','name':'MCCT integrated substrate candidate','version':'0.11.0a1'},subject={'source_root':sub,'manifest_root':root(components),'path_policy':'PORTABLE_POSIX_RELATIVE_V1'},cm1={'requirements':req,'membership_policy':'ALL_APPLICABLE_REQUIREMENTS_PASS'},cm2={'preferences':[],'selection_policy':'CM1_THEN_CM2_LEXICOGRAPHIC'},acceptance=[{'id':r['id']+'_EVIDENCE','obligation':'CM1:'+r['id'],'evidence_schema':'mosaic.mcct.substrate3.summary.v1','required':True} for r in req],realization_contract=c)
    ac=make_contract(**f);ir=compile_contract(ac);return {'parent_amcas_ir_root':ir0['ir_root'],'ss2_amcas_ir_root':parent['amcas_ir']['ir_root'],'amcas_contract':ac,'amcas_ir':ir,'requirement_count':len(req),'rsc_contract':c,'tessera_projection':project_to_ucl_tessera(c),'obligations_discharged':0,**STANDING}

def campaign(private,parent_history,work,out):
    work=Path(work).resolve();out=Path(out).resolve();need(all(p!=ROOT and ROOT not in p.parents for p in (work,out)),'OUTPUT_OUTSIDE_SOURCE');need(sys.platform=='linux' and platform.machine()=='x86_64','NATIVE_HOST');work.mkdir(parents=True,exist_ok=False);out.mkdir(parents=True,exist_ok=False);parent=parent_contract(parent_history)
    deps,bindings=bind_sources(private,work/'deps');need(inventory(deps)==read(ROOT/'spec/substrate1-source-surfaces.json'),'SOURCE_INVENTORY');dump(out/'dependencies.json',bindings)
    tools=shutil.which('objdump');need(tools,'SS3_OBJDUMP');dump(out/'tools.json',{'objdump':file_identity(tools),'python':file_identity(sys.executable),'native_PATH':'/nonexistent'})
    boot=out/'bootstrap';boot.mkdir();s=seed('compact');(boot/'compiler.hlir').write_bytes(s['source']);p=putexe(boot/'seed.elf',s['elf']);q=native_run(p,s['source']);need(q[0]==0,'SS3_SEED');g2=putexe(boot/'stage2.elf',q[1]);q2=native_run(g2,s['source']);need(q==q2,'SS3_FIXED_POINT');g3=putexe(boot/'stage3.elf',q2[1]);comps=[]
    with zipfile.ZipFile(parent_history) as z:
        need(q[1]==z.read(PARENT_PREFIX+'bootstrap/stage2.elf'),'SS3_PARENT_COMPILER');br={'source_sha256':digest(s['source']),'stage2_sha256':sha(g2),'stage3_sha256':sha(g3),'bytes':len(q[1]),'exact_parent':True};dump(out/'bootstrap.json',br)
        for n in COMPONENTS:
            raw=source(n);d=out/n;d.mkdir();(d/'source.hlir').write_bytes(raw);r=native_run(g2,raw);need(r[0]==0 and r==native_run(g3,raw),'SS3_COMPILE:'+n);a=putexe(d/'entry.elf',r[1]);code=r[1][4096:];trace=reference_trace(raw);need(native_run(g2,b'(inspect '+raw+b')')==(0,trace),'SS3_TRACE');(d/'typed.bin').write_bytes(trace);dump(d/'elf-check.json',verify_elf(r[1],code));dec=disassemble(tools,code,d);same=None if n=='receipt_fold' else r[1]==z.read(PARENT_PREFIX+n+'/entry.elf');need(same is not False,'SS3_PARENT_ARTIFACT');comps.append({'name':n,'source_sha256':digest(raw),'typed_sha256':digest(trace),'elf_sha256':sha(a),'bytes':a.stat().st_size,'code_sha256':digest(code),'decoded_instruction_records':dec,'exact_parent':same})
    dump(out/'components.json',comps);print('PASS native fixed point and seven components',flush=True)
    cc=[]
    for n,b,ok in chain_cases():
        st,r=native_run(out/'receipt_fold/entry.elf',b);need((st==0 and r==chain_reference([b[i:i+32] for i in range(0,len(b),32)])) if ok else (st!=0 and not r),'SS3_CHAIN_CASE:'+n);cc.append({'id':n,'request_hex':b.hex(),'output_hex':r.hex(),'exit':st,'valid':ok})
    dump(out/'chain-cases.json',cc)
    dump(work/'base.json',parent['rsc_contract']);dump(work/'deps-paths.json',{k:str(v.resolve()) for k,v in deps.items()});cmd=[sys.executable,'-B',str(ROOT/'tools/substrate3-ugk-worker.py'),'--paths',str(work/'deps-paths.json'),'--base',str(work/'base.json'),'--components',str(out),'--state',str(work/'fixture-state'),'--out',str(out/'fixture')];proc=subprocess.run(cmd,env=env(),capture_output=True,text=True,timeout=180);(out/'fixture-worker.log').write_text(proc.stdout+proc.stderr);need(proc.returncode==0,'SS3_FIXTURE_WORKER:'+proc.stderr[-5000:]);print(proc.stdout,flush=True)
    gov=compile_contracts(comps,parent);dump(out/'governance.json',gov)
    from jnana_mcir_admission_readiness import evaluate
    e={'source_or_executable_realization':True,'compile_receipt':True,'run_receipt':True,'mcrm_behavior_match':True,'bridge_bundle':False,'bounded_goorrt_local_validation':False,'standing_preserving_court_handoff':False,'tier4_tier5_witness_ingested':False,'stage_l_authority_present_and_verified':False,'nonclaim_ledger':True,'refusal_path':True};v=evaluate(e);need(not v['admission_ready'] and not v['mcir_admission_granted'],'SS3_MCIR_HOLD');dump(out/'mcir-hold.json',{'inputs':e,'result':v,**STANDING})
    summary=summarize(out);dump(out/'summary.json',summary);return summary

def summarize(out):
    out=Path(out);rows=read(out/'fixture/cases.json');cc=read(out/'chain-cases.json');comps=read(out/'components.json');gov=read(out/'governance.json');d=[r for r in rows if r['pipeline'] is not None];sel=[r['pipeline']['selection']['selected_index'] for r in d]
    return {'schema':'mosaic.mcct.substrate3.summary.v1',**STANDING,'bootstrap':read(out/'bootstrap.json'),'components':comps,'case_count':len(rows),'compute_callbacks':len(d),'publications':sum(r['published'] is not None for r in rows),'compute_refused':sum(r['status']=='REFUSED_COMPUTE_FIXTURE' for r in rows),'publication_refused':sum(r['status']=='REFUSED_PUBLICATION_FIXTURE' for r in rows),'selection_refused':sel.count(None),'selected_candidate':sel.count(1),'selected_baseline':sel.count(0),'actual_cgre_occurrences':len(d),'native_vm_comparisons':2*len(d),'native_rsc_selections':len(d),'tessera_projections':len(d),'mcrm_comparisons':2*len(d),'native_component_invocations':sum(len(r['events']) for r in rows),'native_evidence_folds':len(d),'chain_fixture_cases':len(cc),'chain_fixture_records':sum(len(bytes.fromhex(r['output_hex']))//32 for r in cc),'case_root':root(rows),'chain_fixture_root':root(cc),'ugk_fixture':read(out/'fixture/counts.json'),'new_amcas_requirements':gov['requirement_count'],'new_amcas_obligations':len(gov['amcas_ir']['obligations']),'obligations_discharged':0,'mcir_ceir':'HELD','live_effects':'HELD','nonclaims':['HOST_COORDINATOR_NOT_NATIVE','BOUNDED_CONCRETE_CORRESPONDENCE_NOT_EQUIVALENCE','NO_NATIVE_AUTHORITY_TRANSFER','NO_FULL_UCL_SH','NO_GENERAL_TESSERA_PROOF','NO_LIVE_UGK','NO_ACTIVE_MOSAICOS','NO_PUBLICATION_AUTHORITY']}
