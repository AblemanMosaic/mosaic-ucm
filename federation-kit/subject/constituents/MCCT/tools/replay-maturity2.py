#!/usr/bin/env python3
"""Replay the pinned, private recorded S4b workload; no live execution or key use."""
import argparse, collections, copy, hashlib, importlib.util, json, os, platform, shutil, struct, subprocess, sys, time, zipfile
from pathlib import Path, PurePosixPath
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from mcct_semantics.receipt_shadow import *
from mcct_semantics.reference import parse,run
from mcct_semantics.evidence import compare,commitment,digest
from mcct_common import dump,sha,env,read
from mosaic_mcct.dependencies import bind,_zip
from mosaic_mcct.selfhost3.api import seed
from mosaic_mcct.selfhost.campaign import native_run,verify_elf
from mosaic_mcct.selfhost2.campaign import disassemble,putexe
from mosaic_mcct.selfhost2.trace import reference_trace
from mosaic_mcct.substrate2.api import pack_rsc,decode_rsc
from mosaic_mcct.substrate2.campaign import expected_rsc,projected_tessera
from mosaic_mcct.substrate3.pipeline import make_rsc
PIN='2381a515e1e8c9e82f2157e2eefece8dd8d7da6b6e1ab664f127642ac4003690'
MANIFEST='96d6a66a7838f09cfd9642809079301d11f39249fca7f6dab574308fc3508e7b'
KIT='c3619cbae31c1379bb58156e384451c1eb7717c45c4533f6766e66bfbf0e6bb9'
FIXED='2d293af420c5c153a46b0c653f9fa7b4addb94e565aa95fa510abdf09072037f'
SURFACES=('uclop/canonical.py','ucm/journal.py','ucm/operation_gateway.py','ucm/constitutional_runtime.py','ucm/realization.py','ucm/amcas.py','uclop/obligations.py')
BOUNDARY={'standing':'INFORMATION_ONLY','authority_effect':'NONE','g0':'CLOSED','live_effect_grants':0}
NATIVE={'canonical':'fixtures/substrate2/canonical.hlir','sha256':'fixtures/substrate1/sha256.hlir','rsc':'fixtures/substrate2/rsc.hlir',**{n:'fixtures/maturity2/'+n+'.hlir' for n in ('receipt_commit','sha_blocks','linkage')}}

def inputs(supp,private,companions,work):
    need(sha(supp)==PIN,'SUPPLEMENTARY_PIN');s=_zip(Path(supp).read_bytes(),work/'supplementary','supplementary-r001')
    need(sha(s/'MANIFEST.sha256')==MANIFEST,'SUPPLEMENTARY_MANIFEST_PIN')
    expected={n:h for h,n in (l.split('  ',1) for l in (s/'MANIFEST.sha256').read_text().splitlines())}
    actual={p.relative_to(s).as_posix():sha(p) for p in s.rglob('*') if p.is_file() and p.name not in ('MANIFEST.sha256','MANIFEST.sha256.sha256')}
    need(expected==actual and len(expected)==1049,'SUPPLEMENTARY_INVENTORY')
    kit=s/'ucm-r049-kit';need(sha(kit/'KIT-MANIFEST.json')==KIT,'KIT_PIN');m=read(kit/'KIT-MANIFEST.json');kexpected={x['path']:(x['sha256'],x['bytes']) for x in m['members']};kactual={p.relative_to(kit).as_posix():(sha(p),p.stat().st_size) for p in kit.rglob('*') if p.is_file() and p.name!='KIT-MANIFEST.json'};need(kexpected==kactual and len(kexpected)==1015,'KIT_INVENTORY')
    src=kit/'src';need((src/'uclop/canonical.py').read_bytes()==(s/'sources/vendor/ucm-r049/kit/src/uclop/canonical.py').read_bytes(),'CANONICAL_SOURCE_COPY')
    deps,pins=bind(private,work/'deps',('UCM','CGRE_CORE'));old=deps['UCM']/'src';source_pairs=[{'path':n,'r036':sha(old/n),'r049':sha(src/n),'byte_identical':(old/n).read_bytes()==(src/n).read_bytes()} for n in SURFACES]
    sp=importlib.util.spec_from_file_location('companions',ROOT/'tools/research-companions.py');cm=importlib.util.module_from_spec(sp);sp.loader.exec_module(cm);lock,verified=cm.load_and_verify(companions);croot=work/'companions';croot.mkdir()
    for p,files,_ in verified:
        for name,raw in files.items():d=croot/p['archive_root']/name;d.parent.mkdir(parents=True,exist_ok=True);d.write_bytes(raw)
    legendinputs=work/'legend-inputs';legendinputs.mkdir();sem=lock['companions'][0]['native_retrieval_dependencies']['SemCrys']
    with zipfile.ZipFile(private) as z:b=z.read('MCCT-A-R001-inputs/'+sem[0]);need(digest(b)==sem[1],'SEMCRYS_PIN');(legendinputs/sem[0]).write_bytes(b)
    return s,src,old,deps,croot,legendinputs,{'supplementary_sha256':PIN,'supplementary_members':len(expected),'r049_manifest_sha256':KIT,'r049_members':len(kexpected),'r036_and_cgre':pins,'source_correspondence':source_pairs,'companion_archives':[{ 'id':p['id'],'sha256':p['sha256'],'members':c} for p,_,c in verified],'semcrys_sha256':sem[1],**BOUNDARY}

def worker(script,args):
    p=subprocess.run([sys.executable,'-B',str(ROOT/'tools'/script),*map(str,args)],capture_output=True,env=env(),timeout=180)
    # Do not emit donor exception strings containing host identifiers into public logs.
    if p.returncode:raise RuntimeError('WORKER_FAILED:'+script+':'+str(p.returncode))
    return p.stdout

def build(out):
    d=out/'native';d.mkdir();s=seed('compact');p=putexe(d/'seed.elf',s['elf']);st,b=native_run(p,s['source']);need(st==0 and digest(b)==FIXED,'FIXED_POINT');g=putexe(d/'stage2.elf',b);st,b2=native_run(g,s['source']);need(st==0 and b2==b,'FIXED_POINT_2');g3=putexe(d/'stage3.elf',b2);paths={};rows=[];tool=shutil.which('objdump');need(tool,'OBJDUMP')
    for n,rel in NATIVE.items():
        raw=(ROOT/rel).read_bytes();q=d/n;q.mkdir();st,b=native_run(g,raw);need(st==0 and (st,b)==native_run(g3,raw),'NATIVE_BUILD:'+n);p=putexe(q/'entry.elf',b);t=reference_trace(raw);need(native_run(g,b'(inspect '+raw+b')')==(0,t),'TYPED_TRACE:'+n);(q/'typed.bin').write_bytes(t);dump(q/'elf.json',verify_elf(b,b[4096:]));dec=disassemble(tool,b[4096:],q);paths[n]=p;rows.append({'component':n,'source_sha256':digest(raw),'elf_sha256':digest(b),'bytes':len(b),'typed_sha256':digest(t),'decoded_instructions':dec})
    dump(out/'components.json',rows);return paths,rows

class Runner:
    def __init__(self,paths):self.paths=paths;self.rows=[];self.timing=[];self.label=''
    def call(self,n,b):
        t=time.perf_counter_ns();status,r=native_run(self.paths[n],b);dt=time.perf_counter_ns()-t
        self.rows.append({'ordinal':len(self.rows)+1,'label':self.label,'component':n,'input_sha256':digest(b),'output_sha256':digest(r),'input_bytes':len(b),'output_bytes':len(r),'exit':status});self.timing.append({'ordinal':len(self.rows),'elapsed_ns':dt});return status,r
    def __call__(self,n,b):
        st,r=self.call(n,b);need(st==0,'NATIVE_REFUSAL:'+n);return r

def fixture_tests(r):
    # Small interpreter-backed cases, separate from recorded host objects.
    tests=[]
    def test(n,b,expected,ok=True):
        r.label='fixture:'+str(len(tests)+1);st,out=r.call(n,b);p=parse((ROOT/NATIVE[n]).read_bytes());v=run(p,b);need((st==0 and out==expected and v['status']==0 and v['output']==expected) if ok else (st!=0 and not out and v['status']!=0 and not v['output']),'REFERENCE_FIXTURE:'+n);tests.append({'component':n,'case':r.label,'input_hex':b.hex(),'expected_hex':expected.hex(),'native_status':st,'reference_status':v['status'],'ok_expected':ok})
    for v in ({},{'é':'😀','a':[None,True,False,-9223372036854775808]}, {'a':'\b\f\n\r\t\u0000"\\','z':9223372036854775807}):
        for p in PROFILES:
            b=reference_bytes(v,p);test('receipt_commit',project(v,p),b+hashlib.sha256(b).digest())
    for v in (b'',b'abc',bytes(range(56)),bytes(range(64))):test('sha_blocks',IV+padded(v),hashlib.sha256(v).digest())
    # Plain documented shape/sequence refusal controls, not an adversarial campaign.
    test('sha_blocks',IV+b'a',b'',False);test('linkage',struct.pack('<Q',0),struct.pack('<Q',0));d=hashlib.sha256(b'fixture').digest();events=[{'sequence':1,'event_root':d.hex(),'predecessor':'0'*64}];wire=linkage_wire(events,[d]);test('linkage',wire,struct.pack('<Q',1));test('linkage',wire[:-1],b'',False)
    return tests

def campaign(args):
    need(args.authorize_fixture_execution,'EXPLICIT_SCRATCH_EXECUTION_OPT_IN_REQUIRED');need(sys.platform=='linux' and platform.machine()=='x86_64','NATIVE_HOST');w=Path(args.work).resolve();o=Path(args.out).resolve();need(all(p!=ROOT and ROOT not in p.parents and not p.exists() for p in (w,o)) and w!=o and w not in o.parents and o not in w.parents,'NEW_OUTPUTS_OUTSIDE_SOURCE');w.mkdir();o.mkdir()
    s,src,old,deps,cr,li,binding=inputs(args.supplementary,args.private,args.companions,w);dump(o/'source-bindings.json',binding);p=s/'receipts/state/ucm';raw=(p/'journal/EVENTS.jsonl').read_bytes()
    refs={k:json.loads(worker('maturity2-upstream.py',[v,p])) for k,v in [('r036',old),('r049',src)]};need(refs['r036']==refs['r049'] and refs['r049']['events']==138 and refs['r049']['operation_count']==23,'UPSTREAM_HISTORY_CORRESPONDENCE');dump(o/'upstream-replay.json',refs)
    # The supplied recorded trust anchors are not independently established trust roots.
    sys.path.insert(0,str(src));from uclop.canonical import strict_loads,canonical_bytes,root as uroot
    from ucm.journal import CampaignJournal
    ev=CampaignJournal(p/'journal').verify_read_only();head=strict_loads((p/'journal/HEAD.json').read_bytes());registry=strict_loads((p/'REVOCATION-REGISTRY-G1.json').read_bytes());prep=[strict_loads(x.read_bytes()) for x in sorted((p/'integration').glob('*.json'))];need(len(prep)==23,'PREPARATION_COUNT');by={e['payload']['operation_id']:{} for e in ev}
    for e in ev:by[e['payload']['operation_id']][e['event_type']]=e['payload']
    for v in prep:
        b=by[v['operation_id']];need((p/'integration'/(uroot({'operation_id':v['operation_id']})+'.json')).is_file(),'PREP_FILENAME');need(v['contract_root']==b['OPERATION_AUTHORIZED']['contract_root'] and v['gateway_g1_root']==b['OPERATION_G1_RECORDED']['g1']['receipt_root'] and v['dispatch_authorization_root']==b['OPERATION_DISPATCH_PREPARED']['dispatch_authorization']['receipt_root'] and v['dispatch_nonce']==b['OPERATION_DISPATCH_PREPARED']['dispatch_authorization']['dispatch_nonce'],'PREPARATION_LINKAGE')
    # The executor ledger and UCM permit IDs use distinct namespaces. Measure intersection; do not assume a join.
    consumed=[strict_loads(x) for x in (s/'receipts/state/executor/CONSUMED-PERMITS.jsonl').read_bytes().splitlines()];permitids={v['OPERATION_AUTHORIZED']['contract']['permit']['permit_id'] for v in by.values()};matched_permits=permitids & {x['permit_id'] for x in consumed};need(all(v['OPERATION_AUTHORIZED']['contract']['revocation_registry']==registry for v in by.values()),'REGISTRY_LINKAGE')
    ceiling=strict_loads((s/'receipts/constitution/evidence/S4B-COURT-RESULT-R4.json').read_bytes())['claim_ceiling'];need(ceiling=='GATED_BY_UNREVIEWED_UCM_R049_CANDIDATE','CLAIM_CEILING')
    paths,components=build(o);r=Runner(paths);tests=fixture_tests(r);dump(o/'fixtures.json',tests);print('PASS original donor histories and native interpreter fixtures',flush=True)
    # Prepare actual companion receiver first. Its fusion screen is a hint, not an authority.
    graph=dependency_graph(ev);dump(o/'dependency-graph.json',graph);lock=read(ROOT/'spec/research-companions-lock.json');atlas=cr/lock['companions'][0]['archive_root'];aclab=cr/lock['companions'][1]['archive_root'];worker('maturity2-knowledge.py',[atlas,aclab,deps['CGRE_CORE'],li,o/'dependency-graph.json',o/'knowledge']);print('PASS native Legend retrieval and ACLab/CGRE declared dependency graph',flush=True)
    roots=[];full=[];rows=[];counts=collections.Counter();before=len(r.rows)
    for role,i,value,expected in objects(ev,prep,registry,head):
        r.label=role+':'+str(i);b,fd,cmp=compare_commitment(value,PROFILES[0],canonical_bytes(value),r);need(expected is None or fd.hex()==expected,'RECORDED_ROOT:'+role);counts[role]+=1
        if role=='event_body':roots.append(fd)
        if role=='event_wire':full.append(b+b'\n')
        rows.append({'label':r.label,'profile':PROFILES[0],'recorded_root_checked':expected is not None,'comparison':cmp})
    recorded_calls=len(r.rows)-before;need(b''.join(full)==raw,'EXACT_JOURNAL_BYTES');r.label='journal_linkage';need(r('linkage',linkage_wire(ev,roots))==struct.pack('<Q',len(ev)),'NATIVE_LINKAGE');r.label='journal_file_sha256';stream_states=[]
    def block_call(n,b):
        z=r(n,b);stream_states.append(z.hex());return z
    h=stream_hash(raw,block_call);need(h.hex()==head['events_sha256']==digest(raw),'JOURNAL_FILE_DIGEST');dump(o/'stream-states.json',stream_states)
    # The supplied sources define the second convention but no actual constitution
    # document bodies were supplied. Use explicitly synthetic documents only.
    doc_source=s/'sources/govd/govd/constitution.py';tree=__import__('ast').parse(doc_source.read_text());node=next(n for n in tree.body if isinstance(n,__import__('ast').FunctionDef) and n.name=='canonical');ns={'json':json};exec(compile(__import__('ast').Module(body=[node],type_ignores=[]),'<pinned-canonical>','exec'),ns)
    for i,v in enumerate([{}, {'name':'Mosaic λ','order':[1,-1,None,True]}, {'z':'a\n','a':'é😀'}],1):
        for prof in PROFILES:
            r.label='document-fixture:'+str(i)+':'+prof;b,d,cmp=compare_commitment(v,prof,ns['canonical'](v)+(b'\n' if prof==PROFILES[1] else b''),r);rows.append({'label':r.label,'profile':prof,'recorded_root_checked':False,'comparison':cmp})
        need(reference_bytes(v,PROFILES[0])!=reference_bytes(v,PROFILES[1]),'DOMAIN_COLLAPSE')
    print('PASS recorded roots, full journal bytes and native streamed hash',flush=True)
    # Actual UCM RSC preference among matching computational candidates. Cost
    # criterion is process-call count, not an invented elapsed-time speedup.
    from ucm.realization import validate_contract
    c=make_rsc(read(ROOT/'contracts/realization-space.json'),{'program_root':commitment('MCCT.T2.RECEIPT.SUBJECT',{'profiles':list(PROFILES),'source':binding['source_correspondence']})},'WORK');c.pop('root',None);c['contract_id']='MCCT.T2.RECEIPT';c['contract_version']='T2.R001';c['subject']['subject_id']='MCCT.T2.RECEIPT';c['subject']['preserved_identity']=['EXACT_CANONICAL_PREIMAGE','EXACT_SHA256','ROOT_PROFILE'];c['subject']['forbidden_overrides']=['AUTHORITY','ROOT_PROFILE','SIGNING','EFFECTS'];c['possibility']['intended_variation']=['Split canonicalizer and hasher versus fused native commitment.'];c['objectives'][0].update(metric_id='INVOCATIONS',measurement='Observed native component process calls for the same receipt body roster');c['lowering']['targets'][0]['preservation_criteria']=['EXACT_CANONICAL_PREIMAGE','EXACT_SHA256','ROOT_PROFILE'];c=validate_contract(c)
    total=sum(counts.values());need(recorded_calls==3*total,'COST_DENOMINATOR');cs=[{'configuration':{'VARIANT':variant,'CORRESPONDS':True,'PINNED':True,'LOCAL_ONLY':True},'metrics':{'INVOCATIONS':n*total,'BASELINE_TIE':i}} for i,(variant,n) in enumerate([('BASELINE',2),('CANDIDATE',1)])];r.label='rsc_preference';native=decode_rsc(r('rsc',pack_rsc(c,cs)),c,cs);expect,up,tess=expected_rsc(c,cs);need(native==expect and native['selected_index']==1 and projected_tessera(c,native)==tess,'RSC_CORRESPONDENCE');dump(o/'selection.json',{'contract':c,'candidates':cs,'native':native,'upstream':up,'tessera':tess,'authority_effect':'NONE','optimization_scope':'PROCESS_CALL_COUNT_NOT_THROUGHPUT_OR_ADOPTION'})
    dump(o/'comparisons.json',rows);dump(o/'invocations.json',r.rows);dump(o/'timing.json',r.timing)
    result={'schema':'mcct.maturity2.shadow.v1','status':'PASS_RECORDED_CANDIDATE_SHADOW','recorded_events':len(ev),'operations':len(by),'operation_states':refs['r049']['states'],'preparations':len(prep),'consumed_permit_rows':len(consumed),'matched_launch_permits':len(matched_permits),'permit_ledger_relationship':'HELD_DISTINCT_ID_NAMESPACE_NO_JOIN_CONTRACT','recorded_commitment_cases':total,'recorded_root_checks':sum(x['recorded_root_checked'] for x in rows),'commitment_cases_by_role':dict(counts),'document_fixture_cases':6,'interpreter_fixtures':len(tests),'journal_bytes':len(raw),'native_journal_linkage':True,'native_streamed_file_digest':True,'native_calls':len(r.rows),'split_calls':2*total,'fused_calls':total,'native_components':components,'claim_ceiling':ceiling,'recorded_comparisons_root':commitment('MCCT.T2.COMPARISONS.V1',rows),'source_bindings_root':commitment('MCCT.T2.SOURCES.V1',binding),'invocation_roster_root':commitment('MCCT.T2.INVOCATIONS.V1',r.rows),'nonclaims':['NO_LIVE_HOST_ACCESS','NO_KEY_USE','NO_RESULT_PREIMAGE_RECOVERY','NO_FULL_R049_EQUIVALENCE','NO_DOCUMENT_ROOTS_FROM_UNSUPPLIED_DOCUMENTS','NO_PRODUCTION_UGK','NO_MOTIF_ADMISSION','NO_INDEPENDENT_QUALIFICATION'],**BOUNDARY}
    dump(o/'summary.json',result)
    # Feedback is a reviewable proposal, not a mutation of the authoritative Legend.
    legend=read(o/'knowledge/legend.json');ac=read(o/'knowledge/aclab.json')
    context={'id':'MCCT.T2.RECEIPT_COMMITMENT_ONLY','subject_root':commitment('MCCT.T2.SUBJECT.V1',result),'facts':[]}
    def fact(field,basis,*refs):
        context['facts'].append({'id':'T2:'+field,'scope':'whole','field':field,'basis':basis,'value':True,'unit':None,'evidence_refs':list(refs)})
    fact('observation.intermediate_separately_witnessed','OBSERVED',result['recorded_comparisons_root'])
    fact('dependency.complete','DECLARED','T2:PURE_TWO_STAGE_COMMITMENT_CONTRACT_NOT_FULL_HOST')
    fact('numeric.error_contract_defined','DECLARED','T2:EXACT_I64_UTF8_SHA256_BOUNDED_SHARED_DOMAIN')
    fact('governance.cm1_before_cm2','OBSERVED',c['root'])
    fact('governance.spec_fixed','DECLARED',c['root'])
    fact('search.roster_scope_defined','DECLARED',c['root'])
    fact('verification.candidate_evidence_roster_complete','OBSERVED',result['recorded_comparisons_root'])
    fact('identity.situation_bound','OBSERVED',result['source_bindings_root'])
    dump(o/'knowledge/context.json',context);worker('maturity2-feedback-screen.py',[atlas,li,o/'knowledge/context.json',o/'knowledge/post-screen.json'])
    post=read(o/'knowledge/post-screen.json');need(post['screens']['O024']['truth']=='TRUE' and post['screens']['O024']['CM1_admission']=='NOT_ESTABLISHED','ATLAS_CONTEXT_SCREEN')
    feedback={'schema':'mcct.maturity2.atlas-feedback.v1','parent_legend_root':legend['legend_root'],'motif':'O024','record_root':legend['motifs']['O024']['root'],'post_screen_root':post['screens']['O024']['root'],'subject':'Recorded S4b canonical serialization plus SHA-256','observation':{'exact_cases':total,'split_component_calls':2*total,'fused_component_calls':total,'selection':'FUSED_CANDIDATE','cost_scope':'PROCESS_CALL_COUNT_ONLY'},'negative_and_held':['NO_TRAINED_RECEIPT_APPLICABILITY_POLICY','FULL_R049_EQUIVALENCE_NOT_ESTABLISHED','FULL_DOCUMENT_DOMAIN_NOT_SUPPORTED','INPUT_VALIDATION_AND_TYPED_PROJECTION_REMAIN_HOSTED','LIVE_EFFECTS_HELD','CONSUMED_PERMIT_LEDGER_JOIN_HELD'],'related_motifs':['O033','O035','O039','O049'],'aclab_graph_observation_root':ac['observation_root'],'evidence_root':result['recorded_comparisons_root'],'standing':'FEEDBACK_PROPOSAL_NOT_ADMITTED','authority_effect':'NONE'};dump(o/'atlas-feedback.json',feedback)
    occurrence={'schema':'mcct.maturity2.occurrence.v1','subject_root':commitment('MCCT.T2.SUBJECT.V1',result),'host':{'platform':platform.system(),'arch':platform.machine(),'python':sys.version.split()[0]},'timing_root':commitment('MCCT.T2.TIMING.V1',r.timing),'knowledge_root':commitment('MCCT.T2.KNOWLEDGE.V1',{'legend':legend,'aclab':ac,'post_screen':post,'feedback':feedback}),'stream_states_root':commitment('MCCT.T2.STREAM_STATES.V1',stream_states),'source_manifest_sha256':sha(ROOT/'SHA256SUMS'),**BOUNDARY};dump(o/'occurrence.json',occurrence);print(json.dumps(result,sort_keys=True),flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('supplementary','private','companions','work','out'):p.add_argument('--'+n,required=True)
    p.add_argument('--authorize-fixture-execution',action='store_true');args=p.parse_args();campaign(args)
