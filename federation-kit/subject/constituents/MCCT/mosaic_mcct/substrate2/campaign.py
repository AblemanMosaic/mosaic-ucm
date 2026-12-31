"""Replay actual generated ELF, not archived executable evidence."""
from pathlib import Path
import sys,platform,subprocess,shutil,zipfile,json,copy
from mcct_common import ROOT,read,dump,sha,digest,need,env,file_identity
from mcct.model import root
from .api import *
from .fixtures import canonical_values,rsc_cases,graph_history,graph_cases
from ..substrate1.sources import bind_sources,inventory
from ..substrate1.api import source as source1,decode_result
from ..substrate1.fixtures import vm_cases
from ..selfhost3.api import seed
from ..selfhost.model import parse
from ..selfhost2.trace import reference_trace
from ..selfhost2.campaign import putexe,disassemble
from ..selfhost.campaign import native_run,verify_elf

def profile_functions():
    from uclsh.canonical import canonical_bytes as sh
    from uclop.canonical import canonical_bytes as op
    from mosaic_cgre.model import canonical as cg
    from streaming_legend.core import canonical as sc
    from ugk.orchestration.canonical import canonical_json as ug
    return {'UCL_SH':sh,'UCL_OP':op,'CGRE':cg,'SEMCRYS_LEGEND':sc,'UGK_ORCHESTRATION':ug}

def expected_rsc(c,xs):
    from ucm.realization import validate_configuration,select_configuration,trace_preservation,project_to_ucl_tessera
    from uclop.canonical import Refusal,root as rr
    configs=[x['configuration'] if 'configuration' in x else x for x in xs];rows=[]
    for x in configs:
        a=validate_configuration(c,x);b=trace_preservation(c,configs[0],x);rows.append({'status':a['status'],'checks':[r['status']=='PASS' for r in a['constraint_checks']],'changed_axes':b['changed_axes'],'frozen_axis_violations':b['frozen_axis_violations'],'preservation':b['status']})
    try:
        s=select_configuration(c,xs);ind=next(i for i,x in enumerate(configs) if x==s['selected_configuration'])
        if c['selection']['default_policy']=='OBJECTIVE_PRIORITY':
            obj=sorted(c['objectives'],key=lambda x:(-x['priority'],x['metric_id']));sc=lambda x:tuple(x['metrics'][v['metric_id']]*(-1 if v['direction']=='MAXIMIZE' else 1) for v in obj);best=min(sc(x) for i,x in enumerate(xs) if rows[i]['status']=='PASS_ADMISSIBLE');inds=[i for i,x in enumerate(xs) if rows[i]['status']=='PASS_ADMISSIBLE' and sc(x)==best];inds.sort(key=lambda i:(rr(configs[i]),rr(xs[i]['metrics'])));ind=inds[c['selection']['seed']%len(inds)] if len(inds)>1 and c['selection']['seed_required_for_non_unique'] else inds[0];need(configs[ind]==s['selected_configuration'],'REFERENCE_RANK')
        disp='PASS_SELECTED'
    except Refusal as e:ind=None;disp=e.code;s={'status':'REFUSED','reason':e.code}
    p=project_to_ucl_tessera(c);ids=[r['obligation_id'] for r in p['ucl_hard_obligations']]
    return {'selected_index':ind,'selection_disposition':disp,'rows':rows,'hard_constraint_indices':[i for i,r in enumerate(c['constraints']) if r['id'] in ids],'authority_effect':'NONE'},s,p

def projected_tessera(c,native):
    from uclop.canonical import root as rr
    body={'schema':'mosaic.ucl-tessera.realization-projection.v0.1','contract_root':c['root'],'ucl_hard_obligations':[{'obligation_id':c['constraints'][i]['id'],'constraint':copy.deepcopy(c['constraints'][i]),'subject_root':rr(c['subject'])} for i in native['hard_constraint_indices']],'tessera_preferences':copy.deepcopy(c.get('objectives',[])),'correspondence':'VERSIONED_PUBLIC_ADAPTER; RETAINED_LANGUAGE_SEMANTICS_UNCHANGED','non_claims':['NOT_A_COMPILATION','NOT_A_PRESERVATION_PROOF','NOT_TARGET_EXECUTION'],'standing':'INFORMATION_ONLY','authority_effect':'NONE','real_a5':False,'g0':'CLOSED'}
    return {**body,'root':rr(body)}

def upstream_graph_result(fn,g,ins,a):
    from mosaic_cgre.model import Refusal
    try:x,f=fn(g,ins,a);return {'status':'APPLIED','graph':x,'fresh':f}
    except Refusal as e:return {'status':'REFUSED','reason':str(e)}

def compile_contracts(components,base):
    from ucm.amcas import make_contract,compile_contract
    from ucm.realization import validate_contract,project_to_ucl_tessera
    parent=read(ROOT/'contracts/amcas-contract.json');pir=compile_contract(parent);need(pir==read(ROOT/'contracts/amcas-compiled-ir.json'),'PARENT_AMCAS_DRIFT');sr=root(components)
    st=[('SEMANTIC','Preserve bounded typed tree JSON values and distinct UTF8/ASCII canonical modes.'),('SEMANTIC','Sort keys by Unicode scalar order and preserve exact escaping.'),('SEMANTIC','Preserve I64 instruction order, argument, register, identifier, step and count constraints.'),('EVIDENCE','Compute code/body commitments natively; bind source expectation separately.'),('SEMANTIC','Preserve six RSC predicates, signed objective rank, hard/advisory distinction and seeded ties.'),('SEMANTIC','Retain changed/frozen axes and hard obligation membership, not a general Tessera proof.'),('SEMANTIC','Preserve matched CGRE removal, dangling check, injectivity, fresh IDs and RHS union.'),('EVIDENCE','Retain upstream CGRE authority/guard/receipt runtime around native callback.'),('EFFECT','No live effect grants or substitution.'),('EVIDENCE','Bind donor and compiler fixed point; MCIR/CEIR admission held.'),('EVIDENCE','Preserve history; no full UCL-SH, release or admission claim.')]
    req=[{'id':f'SS2_{i:03d}','kind':k,'statement':v,'subject_root':sr,'verifier':'MCCT_SS2_PROPOSED','evidence_required':True,'applicability':'REQUIRED'} for i,(k,v) in enumerate(st,1)];f=copy.deepcopy(parent)
    for k in ('schema','contract_root','authority_ceiling'):f.pop(k)
    rs=copy.deepcopy(base);rs.pop('root',None);rs['contract_id']='MCCT.SUBSTRATE.MODELING';rs['contract_version']='0.10.0a1';rs['subject']['subject_id']='MCCT.SUBSTRATE.MODELING';rs['subject']['source_roots']=['sha256:'+sr];rs=validate_contract(rs)
    f.update(integration_id='MCCT.SUBSTRATE.MODELING',application={'id':'MCCT.SUBSTRATE.MODELING','name':'MCCT native modeling candidate','version':'0.10.0a1'},subject={'source_root':sr,'manifest_root':root(components),'path_policy':'PORTABLE_POSIX_RELATIVE_V1'},cm1={'requirements':req,'membership_policy':'ALL_APPLICABLE_REQUIREMENTS_PASS'},cm2={'preferences':[],'selection_policy':'CM1_THEN_CM2_LEXICOGRAPHIC'},acceptance=[{'id':r['id']+'_EVIDENCE','obligation':'CM1:'+r['id'],'evidence_schema':'mosaic.mcct.substrate2.summary.v1','required':True} for r in req],realization_contract=rs)
    ac=make_contract(**f);ir=compile_contract(ac);return {'parent_amcas_ir_root':pir['ir_root'],'amcas_contract':ac,'amcas_ir':ir,'requirement_count':len(req),'rsc_contract':rs,'tessera_projection':project_to_ucl_tessera(rs),'obligations_discharged':0,'authority_effect':'NONE'}

def parent_base(parent_history):
    pins={x['file']:x['sha256'] for x in read(ROOT/'spec/history-lock.json')};need(sha(parent_history)==pins['MCCT-0.9.0a1-EVIDENCE-AND-HISTORY.zip'],'PARENT_HISTORY_PIN')
    with zipfile.ZipFile(parent_history) as z:return json.loads(z.read(next(n for n in z.namelist() if n.endswith('/clean-out/governance.json'))))['rsc_contract']

def campaign(private,parent_history,graph_evidence,work,out):
    work=Path(work).resolve();out=Path(out).resolve();need(all(p!=ROOT and ROOT not in p.parents for p in (work,out)),'OUTPUT_OUTSIDE_SOURCE');need(sys.platform=='linux' and platform.machine()=='x86_64','NATIVE_HOST');work.mkdir(parents=True,exist_ok=False);out.mkdir(parents=True,exist_ok=False);base=parent_base(parent_history)
    deps,bindings=bind_sources(private,work/'deps');inv=inventory(deps);need(inv==read(ROOT/'spec/substrate1-source-surfaces.json'),'SOURCE_INVENTORY');dump(out/'dependencies.json',bindings);dump(out/'source-inventory.json',inv)
    from ucm.native_core import build_native_program,lower_native_program,execute_native_reference
    from uclop.canonical import Refusal
    from mosaic_cgre.runtime import rewrite,execute
    from mosaic_cgre.native_rel import NativeRewriter
    from mosaic_cgre.model import Refusal as GRefusal
    from ugk.orchestration.canonical import commitment
    tools={n:shutil.which(n) for n in ('gcc','clang','objdump')};need(all(tools.values()),'SS2_WITNESS_TOOLS');dump(out/'tools.json',{**{n:file_identity(p) for n,p in tools.items()},'python':file_identity(sys.executable),'native_PATH':'/nonexistent'})
    boot=out/'bootstrap';boot.mkdir();s=seed('compact');(boot/'compiler.hlir').write_bytes(s['source']);p=putexe(boot/'seed.elf',s['elf']);calls=0
    def call(path,b):
        nonlocal calls;calls+=1;return native_run(path,b)
    q=call(p,s['source']);need(q[0]==0,'SS2_BOOTSTRAP_SEED');g2=putexe(boot/'stage2.elf',q[1]);q2=call(g2,s['source']);need(q2==q,'SS2_FIXED_POINT');g3=putexe(boot/'stage3.elf',q2[1])
    with zipfile.ZipFile(parent_history) as z:need(z.read(next(n for n in z.namelist() if n.endswith('/clean-out/bootstrap/stage2.elf')))==q[1],'SS2_PARENT_FIXED_POINT')
    bootrow={'source_sha256':digest(s['source']),'seed_sha256':sha(p),'stage2_sha256':sha(g2),'stage3_sha256':sha(g3),'exact_parent':True,'fixed_bytes':len(q[1])};dump(out/'bootstrap.json',bootrow)
    comps=[];paths={}
    for name in ('sha256','ucl_native_i64',*NAMES):
        raw=source(name) if name in NAMES else source1(name);d=out/name;d.mkdir();(d/'source.hlir').write_bytes(raw);r1=call(g2,raw);r2=call(g3,raw);need(r1[0]==0 and r1==r2,'SS2_EMISSION:'+name);a=putexe(d/'entry.elf',r1[1]);paths[name]=a;code=r1[1][4096:];(d/'entry.text.bin').write_bytes(code);dump(d/'elf-check.json',verify_elf(r1[1],code));trace=reference_trace(raw);need(call(g2,b'(inspect '+raw+b')')==(0,trace),'SS2_TYPED_TRACE:'+name);(d/'typed.bin').write_bytes(trace);dec=disassemble(tools['objdump'],code,d);comps.append({'name':name,'source_sha256':digest(raw),'typed_sha256':digest(trace),'local_ir_root':parse(raw)['ir_root'],'elf_sha256':sha(a),'bytes':a.stat().st_size,'code_sha256':digest(code),'decoded_instruction_records':dec,'native_generations_equal':2})
    with zipfile.ZipFile(parent_history) as z:
        for n in ('sha256','ucl_native_i64'):need(z.read(next(x for x in z.namelist() if x.endswith('/clean-out/'+n+'/entry.elf')))==paths[n].read_bytes(),'SS2_SS1_NATIVE_PARITY')
    dump(out/'components.json',comps)
    cf=profile_functions();can=[]
    def canonical_case(name,value,profile,domain=None):
        wire=pack_canonical(value,profile);st,b=call(paths['canonical'],wire);expected=cf[profile](value);need(st==0 and b==expected,'SS2_CANONICAL:'+name+':'+profile);pre=(domain.encode()+b'\0'+b) if domain else b;h=call(paths['sha256'],pre);want=commitment(domain,value) if domain else digest(expected);need(h==(0,bytes.fromhex(want)),'SS2_CANONICAL_HASH');can.append({'name':name,'value':value,'profile':profile,'domain':domain,'request_sha256':digest(wire),'canonical_hex':b.hex(),'native_sha256':h[1].hex(),'expected_sha256':want,'native_exit':st})
    for n,v in canonical_values():
        for k in cf:canonical_case(n,v,k,'mcct.ss2.fixture.v1' if k=='UGK_ORCHESTRATION' else None)
    print('PASS canonical profiles',len(can),flush=True)
    vm=[];source_roots=0;source_holds=[]
    for f in vm_cases():
        pr=build_native_program(program_id=f['name'],registers=f['registers'],max_steps=f['max_steps'],instructions=f['instructions'],expected_result_i64=f['expected_result_i64']);wire=pack_ucl(pr);st,b=call(paths['ucl_lower'],wire);ref=lower_native_program(pr);need(st==0 and b==ref,'SS2_UCL_LOWER:'+f['name']);h=digest(ref);need(call(paths['sha256'],b)==(0,bytes.fromhex(h)),'SS2_UCL_OUTER_HASH');vst,v=call(paths['ucl_native_i64'],bytes.fromhex(h)+b);need(vst==0,'SS2_UCL_VM_EXIT');act=decode_result(v,h,pr['expected_result_i64'] if not f['expected_refusal'] else None);act.pop('authority_effect',None)
        try:expected=execute_native_reference(pr)
        except Refusal as ex:expected={'status':'REFUSED','reason':ex.code}
        need(act==expected,'SS2_UCL_VM:'+f['name']);body={k:x for k,x in pr.items() if k!='program_root'}
        if len(pr['instructions'])<=128 and len(pr['registers'])<=128:
            cb=call(paths['canonical'],pack_canonical(body,'UCL_OP'));need(cb[0]==0 and cb[1]==cf['UCL_OP'](body),'SS2_UCL_SOURCE_CANONICAL');hh=call(paths['sha256'],cb[1]);need(hh==(0,bytes.fromhex(pr['program_root'])),'SS2_UCL_SOURCE_ROOT');source_roots+=1;sr=hh[1].hex()
        else:source_holds.append(f['name']);sr=None
        vm.append({'case':f['name'],'program':pr,'request_sha256':digest(wire),'projection_hex':b.hex(),'projection_sha256':h,'native_source_root':sr,'native_vm_hex':v.hex(),'expected':expected,'native':act,'lower_exit':st,'vm_exit':vst})
    dump(out/'ucl-cases.json',vm);dump(out/'canonical-source-holds.json',source_holds);print('PASS native lower/VM',len(vm),'source roots',source_roots,flush=True)
    rr=[]
    for name,c,xs in rsc_cases(base):
        data=pack_rsc(c,xs);st,b=call(paths['rsc'],data);need(st==0,'SS2_RSC_EXIT:'+name);act=decode_rsc(b,c,xs);exp,sel,proj=expected_rsc(c,xs);need(act==exp,'SS2_RSC_DIVERGENCE:'+name+':'+str((act,exp))[:500]);np=projected_tessera(c,act);need(np==proj,'SS2_TESSERA_PROJECT:'+name);canonical_case(name+'-projection',np,'UCL_OP');rr.append({'name':name,'contract':c,'candidates':xs,'request_sha256':digest(data),'native_hex':b.hex(),'native':act,'reference':exp,'upstream_selection':sel,'tessera_projection':proj})
    dump(out/'rsc-cases.json',rr);print('PASS RSC selection and traces',len(rr),sum(len(r['candidates']) for r in rr),flush=True)
    cdir=out/'c-witnesses';cdir.mkdir();csrc=deps['CGRE_CORE']/'native/src/cgrk_rel.c';header=deps['CGRE_CORE']/'native/include/cgrk_rel.h';(cdir/csrc.name).write_bytes(csrc.read_bytes());(cdir/header.name).write_bytes(header.read_bytes());cimpl={};builds={}
    for n in ('gcc','clang'):
        lib=cdir/(n+'.so');flags=['-std=c17','-O2','-shared','-fPIC','-DCGRK_BUILD'];cmd=[tools[n],*flags,'-I',str(header.parent),str(csrc),'-o',str(lib)];p=subprocess.run(cmd,capture_output=True,env=env(),timeout=60);need(p.returncode==0,'SS2_CGRE_C_BUILD:'+n+':'+p.stderr.decode());cimpl[n]=NativeRewriter(lib,sha(lib));builds[n]={'compiler':n,'source_sha256':sha(csrc),'header_sha256':sha(header),'binary_sha256':sha(lib),'flags':flags,'returncode':p.returncode}
    dump(cdir/'builds.json',builds);gr=[];occ=[]
    def native_rewrite(g,ins,a):
        wire,bind=pack_graph(g,ins,a);st,b=call(paths['graph'],wire);need(st==0,'SS2_GRAPH_EXIT');act=decode_graph(b,bind);exp=upstream_graph_result(rewrite,g,ins,a);cs={n:upstream_graph_result(f,g,ins,a) for n,f in cimpl.items()};need(act==exp and all(v==exp for v in cs.values()),'SS2_GRAPH_DIVERGENCE:'+str((act,exp,cs))[:600]);gr.append({'graph':g,'instructions':ins,'match':a,'binding':bind,'request_sha256':digest(wire),'native_hex':b.hex(),'native':act,'reference':exp,'c':cs})
        if act['status']=='REFUSED':raise GRefusal(act['reason'])
        return act['graph'],act['fresh']
    for name,req,hist in graph_history(graph_evidence):
        ref=execute(req);need(ref==hist,'SS2_GRAPH_HISTORICAL_DRIFT:'+name);start=len(gr);nr=execute(req,rewriter=native_rewrite);need(nr==ref,'SS2_GRAPH_OCCURRENCE:'+name);occ.append({'name':name,'request_root':ref['request_root'],'occurrence_root':ref['occurrence_root'],'event_count':len(ref['events']),'native_rewrites':list(range(start,len(gr))),'native_occurrence':nr})
    for name,g,i,a in graph_cases():
        start=len(gr);upstream_graph_result(native_rewrite,g,i,a);need(len(gr)==start+1,'SS2_GRAPH_CASE');gr[-1]['fixture']=name
    dump(out/'graph-rewrites.json',gr);dump(out/'graph-occurrences.json',occ);print('PASS CGRE matched rewrites',len(gr),'historical occurrences',len(occ),flush=True);dump(out/'canonical-cases.json',can)
    controls=[]
    def control(n,component,data):
        st,b=call(paths[component],data);need(st!=0 and b==b'','SS2_CONTROL:'+n);controls.append({'name':n,'component':component,'request_hex':data.hex(),'status':st,'output_hex':b.hex()})
    control('canonical-truncated','canonical',b'\0'+words([1])+b'\x04'+words([3])+b'a');control('canonical-duplicate-key','canonical',b'\0'+words([5])+bytes([6])+words([2])+b'\x04'+words([1])+b'a'+b'\x00'+words([0])+b'\x04'+words([1])+b'a'+b'\x00'+words([0]));control('canonical-unsupported-mode','canonical',bytes([2])+words([1])+b'\x00'+words([0]));control('ucl-empty-id','ucl_lower',words([0,0,1,1,0])+bytes([17])+words([0]));control('ucl-terminal-not-halt','ucl_lower',words([1,0,1,1,0])+b'x'+bytes([0])+words([1]));control('ucl-invalid-register','ucl_lower',words([1,0,2,2,0])+b'x'+bytes([1])+words([0])+bytes([17])+words([0]));c=next(rsc_cases(base))[1];control('rsc-step-domain','rsc',pack_rsc(c,[{'MODE':'BASE','FLAG':False,'COUNT':1}]));dump(out/'controls.json',controls)
    from mcct_i.mcrm_bridge import actual_stdout,text
    lanes=[]
    for n,e,a in [('canonical',[r['expected_sha256'] for r in can],[r['native_sha256'] for r in can]),('ucl',[r['expected'] for r in vm],[r['native'] for r in vm]),('rsc',[r['reference'] for r in rr],[r['native'] for r in rr]),('graph',[r['reference'] for r in gr],[r['native'] for r in gr])]:
        p=actual_stdout(e,text(a),0,'SS2_NATIVE_SERIALIZED_OUTCOME_ADAPTER');need(p['verdict']['mcrm']=='behavior_match','SS2_MCRM');lanes.append({'component':n,'comparison':p})
    dump(out/'mcrm.json',lanes);gov=compile_contracts(comps,base);dump(out/'governance.json',gov)
    from jnana_mcir_admission_readiness import evaluate as ready
    ev={'source_or_executable_realization':True,'compile_receipt':True,'run_receipt':False,'mcrm_behavior_match':True,'bridge_bundle':False,'bounded_goorrt_local_validation':False,'standing_preserving_court_handoff':False,'tier4_tier5_witness_ingested':False,'stage_l_authority_present_and_verified':False,'nonclaim_ledger':True,'refusal_path':True};rv=ready(ev);need(not rv['admission_ready'] and not rv['mcir_admission_granted'],'SS2_MCIR_HOLD');dump(out/'mcir-hold.json',{'inputs':ev,'result':rv,'authority_effect':'NONE'})
    summary={'schema':'mosaic.mcct.substrate2.summary.v1','standing':'INFORMATION_ONLY','authority_effect':'NONE','bootstrap':bootrow,'components':comps,'canonical_cases':len(can),'canonical_profiles':list(cf),'ucl_programs':len(vm),'ucl_successes':sum(r['expected']['status']=='PASS' for r in vm),'ucl_refusals':sum(r['expected']['status']=='REFUSED' for r in vm),'ucl_source_roots':source_roots,'ucl_source_canonical_holds':len(source_holds),'rsc_cases':len(rr),'rsc_rows':sum(len(r['candidates']) for r in rr),'rsc_predicate_checks':sum(len(r['contract']['constraints'])*len(r['candidates']) for r in rr),'rsc_selected':sum(r['native']['selection_disposition']=='PASS_SELECTED' for r in rr),'tessera_projections':len(rr),'graph_rewrites':len(gr),'graph_applied':sum(r['native']['status']=='APPLIED' for r in gr),'graph_refused':sum(r['native']['status']=='REFUSED' for r in gr),'graph_occurrences':len(occ),'cg_c_calls':{k:v.calls for k,v in cimpl.items()},'controls':len(controls),'mcrm_matches':len(lanes),'native_process_calls':calls,'amcas_requirements':gov['requirement_count'],'amcas_obligations':len(gov['amcas_ir']['obligations']),'parent_amcas_root':gov['parent_amcas_ir_root'],'roots':{k:root(v) for k,v in [('canonical',can),('ucl',vm),('rsc',rr),('graph',gr),('occurrences',occ),('controls',controls)]},'mcir_ceir':'HELD','nonclaims':['NOT_FULL_UCL_SH_COMPILER','NOT_FULL_CGRE_RUNTIME','NOT_GENERAL_TESSERA_PROOF','NOT_NATIVE_RSC_SCHEMA_AUTHORITY','NOT_NATIVE_RAW_JSON_PARSER','NO_MCIR_CEIR_ADMISSION','NO_LIVE_UGK','NO_RELEASE_AUTHORITY']};dump(out/'summary.json',summary);return summary
