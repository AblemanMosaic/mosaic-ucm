"""Fixed ordinary cross-target campaign, passive replay, fresh target receiver."""
import hashlib,json,os,platform,shutil,struct,subprocess,sys
from pathlib import Path
from mcct_boot4 import campaign as base
from mcct_boot4r4 import model as parent,campaign as prior
from mcct_boot4r3 import model as objects
from mcct_general2 import frontend as f,reference as ir,source_oracle as oracle
from mcct_general3 import direct
from mcct_risc5.target import execution_route
from . import emit,model
ROOT=Path(__file__).resolve().parents[1];TARGETS=tuple(emit.TARGETS);BOUND={'standing':'INFORMATION_ONLY','authority_effect':'NONE','g0':'CLOSED','live_effect_grants':0,'turn4_external_disposition':'HELD'}
need=base.need;save=base.save;load=base.load;sha=base.sha
STEP_LIMIT=3_000_000
# Fixed before campaign. No private data. Large inherited workloads remain target work.
JSON_IDS={'null','max','min','array','object','escapes','event_body','duplicate','float','unicode','missing_colon','input_limit'}
RECEIPT_IDS={'fused-null','fused-object','fused-duplicate'}
HASH_IDS={'sha-empty','sha-abc','sha-len-55','sha-len-56','sha-len-64'}
JOURNAL_SUFFIXES={'empty','one','missing_final_lf','wrong_event_root','above_input_bound'}

def roster():
    rows=[]
    for c in parent.roster():
        n,i=c['program'],c['id']
        if n=='json' and i not in JSON_IDS:continue
        if n=='receipt' and i not in RECEIPT_IDS:continue
        if n=='hash' and i not in HASH_IDS:continue
        if n in ('whole_journal','reuse_plain','reuse_observe') and i[len(n)+1:] not in JOURNAL_SUFFIXES:continue
        if n=='v1_journal' and i in ('v1-journal_32','v1-journal_1024'):continue
        rows.append(c)
    return rows

def blob(b):return {'sha256':sha(b),'bytes':len(b)}
def computed(b):return {'status':'COMPUTED','output_hex':b.hex()}
def images():return {n:parent.program_contract(n,*v) for n,v in parent.programs().items()}

def section_text(b,target):
    """Read cross-assembler object independently; no relocation may touch text."""
    need(b[:7]==b'\x7fELF\x02\x01\x01','ASSEMBLER_ELF');typ,m,ver,entry,ph,sh,flags,hs,ps,pn,ss,sn,st=struct.unpack_from('<HHIQQQIHHHHHH',b,16)
    need(typ==1 and m==emit.TARGETS[target][1] and flags==0 and ss==64 and 0<st<sn and sh+64*sn<=len(b),'ASSEMBLER_HEADER');secs=[struct.unpack_from('<IIQQQQIIQQ',b,sh+64*i) for i in range(sn)]
    def get(s):need(s[4]+s[5]<=len(b),'SECTION_RANGE');return b[s[4]:s[4]+s[5]]
    names=get(secs[st]);matches=[(i,s) for i,s in enumerate(secs) if names[s[0]:].split(b'\0',1)[0]==b'.text'];need(len(matches)==1,'TEXT');i,s=matches[0];need(s[2]&7==6 and not any(x[1] in (4,9) and x[7]==i and x[5] for x in secs),'TEXT_RELOCATIONS');return get(s)

def artifact(d,im,t,assemble):
    d.mkdir(parents=True,exist_ok=False);art,meta=emit.build(im,t)
    for n,b in art.items():(d/n).write_bytes(b)
    (d/'entry.elf').chmod(0o755);p=model.ProcessModel(t,art['entry.elf']);need(p.code==art['entry.text'],'ELF_TEXT');save(d/'build.json',meta);save(d/'structural.json',p.meta)
    if assemble:
        trip,_,flags=emit.TARGETS[t];cmd=['clang','--target='+trip,*flags,'-c','entry.s','-o','assembler.o'];r=subprocess.run(cmd,cwd=d,capture_output=True,timeout=90);save(d/'assembly.json',{'argv':cmd,'returncode':r.returncode,'stdout':r.stdout.decode(errors='replace'),'stderr':r.stderr.decode(errors='replace')});need(r.returncode==0,'CROSS_ASSEMBLER');need(section_text((d/'assembler.o').read_bytes(),t)==p.code,'ENCODING_DISAGREEMENT')
    return p,meta

def fixture_cases(im):
    # Freeze the complete case identities before executing. Use source, IR and native witnesses.
    rows=[]
    for c in roster():
        n=c['program'];i,o=im[n];a=oracle.execute(o,c['raw']);b=ir.evaluate(i,c['raw']);need(a==b==c['expected'],'REFERENCE_DISAGREEMENT:'+c['id']);rows.append(c)
    return rows

def specimen():
    ss=[objects.simple('sample','(u64 42)')];cfg={'entry':['sample','main'],'limits':dict(fuel=10,heap_cells=0,allocations=0,call_depth=1,loop_limit=0,input_max=0)};im=f.link([f.compile_module(s) for s in ss],cfg);return ss,cfg,im

def compile_chain(observe,ss,cfg,im):
    exobj,exframe,exlink,exreq,exelf,_=prior.expected_compile(ss,cfg,im);out=[];recs=[]
    for raw,expected in zip(ss,exobj):
        v,detail=observe('object',raw);recs.append({'stage':'object','input':blob(raw),'expected':blob(expected),'observed':v,'details':detail});need(v==computed(expected),'OBJECT_CORRESPONDENCE');out.append(bytes.fromhex(v['output_hex']))
    frame=objects.frame(out,cfg['entry']);need(frame==exframe,'FRAME');v,detail=observe('link',frame);recs.append({'stage':'link','input':blob(frame),'expected':blob(exlink),'observed':v,'details':detail});need(v==computed(exlink),'LINK_CORRESPONDENCE')
    request=parent.request(bytes.fromhex(v['output_hex']),cfg);need(request==exreq,'REQUEST');v,detail=observe('backend',request);recs.append({'stage':'backend','input':blob(request),'expected':blob(exelf),'observed':v,'details':detail});need(v==computed(exelf),'BACKEND_CORRESPONDENCE');return bytes.fromhex(v['output_hex']),recs

def model_case(p,meta,c):return p.run(c['raw'],meta['returns'],max_steps=STEP_LIMIT,chunk=17)

def observed_row(c,observations,host):
    expected=c['expected'];agree=all(x['outcome']==expected for x in observations.values());held=any(x['outcome']['status']=='MODEL_HELD' for x in observations.values());disagree=any(x['outcome']!=expected and x['outcome']['status']!='MODEL_HELD' for x in observations.values()) or host!=expected
    return {'id':c['id'],'program':c['program'],'input':blob(c['raw']),'expected':expected,'source_and_ir_match':True,'x64_native':host,'models':observations,'disposition':'DISAGREEMENT' if disagree else 'MODEL_RESOURCE_HELD' if held else 'MATCH_BOUNDED' if agree else 'DISAGREEMENT'}

def summary(rows,chains,holds,im):
    counts={k:sum(x['disposition']==k for x in rows) for k in ('MATCH_BOUNDED','MODEL_RESOURCE_HELD','DISAGREEMENT')}
    return {'schema':'mcct.maturity5r4.general-portable.qualification.v1','status':'HELD_WITNESS_DISAGREEMENT' if counts['DISAGREEMENT'] else 'PASS_BOUNDED_WITH_MODEL_HOLDS' if counts['MODEL_RESOURCE_HELD'] or holds else 'PASS_BOUNDED','programs':len(im),'direct_elfs':len(im)*2,'cross_assembler_matches':len(im)*2,'cases':len(rows),'case_dispositions':counts,'model_observations':2*len(rows),'native_x64_observations':len(rows)+len(chains),'compiler_chain_matches':len(chains),'compiler_stage_model_observations':sum(len(x['stages']) for x in chains),'model_step_holds':holds,'target_executions':0,'target_selfhosting':'NOT_ESTABLISHED','target_compiler_output_isa':'x86_64','external_acceptance':'HELD','adversarial_campaign':False,**BOUND}

def qualify(d,authorized):
    need(authorized,'EXPLICIT_FIXTURE_AUTHORIZATION_REQUIRED');need(sys.platform=='linux' and platform.machine()=='x86_64','HOST');need(shutil.which('clang'),'CLANG');d.mkdir(parents=True,exist_ok=False);sys.setrecursionlimit(10000)
    im=images();cs=fixture_cases(im);save(d/'roster.json',[{'id':x['id'],'program':x['program'],'input':blob(x['raw']),'expected':x['expected']} for x in cs]);save(d/'environment.json',{'platform':platform.platform(),'machine':platform.machine(),'python':sys.version,'clang':subprocess.check_output(['clang','--version'],text=True).splitlines()[0],'source_manifest':blob((ROOT/'SHA256SUMS').read_bytes()),'model_step_limit':STEP_LIMIT,'model_io_chunk':17,**BOUND});ps={};host={}
    for n,(image,_) in im.items():
        for t in TARGETS:ps[n,t]=artifact(d/'programs'/n/t,image,t,True)
        if any(x['program']==n for x in cs):host[n]=direct.write(image,d/'host'/n)
        print('emitted',n,file=sys.stderr,flush=True)
    rows=[]
    for c in cs:
        n=c['program'];v=direct.run(host[n],c['raw'],direct.returns(im[n][0]));obs={t:model_case(*ps[n,t],c) for t in TARGETS};r=observed_row(c,obs,v);rows.append(r);save(d/'cases.json',rows)
        print(c['id'],r['disposition'],[x['steps'] for x in obs.values()],file=sys.stderr,flush=True)
        if r['disposition']=='DISAGREEMENT':base.seal(d);raise ValueError('WITNESS_DISAGREEMENT:'+c['id'])
    chains=[];ss,cfg,image=specimen()
    for t in TARGETS:
        def obs(n,raw):
            p,meta=ps[n,t];v=p.run(raw,meta['returns'],max_steps=STEP_LIMIT,chunk=17);return v['outcome'],{k:x for k,x in v.items() if k!='outcome'}
        b,recs=compile_chain(obs,ss,cfg,image);p=d/(t+'-generated-x64.elf');p.write_bytes(b);p.chmod(0o755);v=direct.run(p,b'','u64');need(v=={'status':'COMPUTED','value':42},'CROSS_GENERATED_EXECUTION');chains.append({'target':t,'stages':recs,'generated':blob(b),'actual_host_execution':v});save(d/'chains.json',chains)
    # Retain a larger ordinary compiler specimen at the same model ceiling, not a source refusal.
    larger=parent.programs()['scalar_ops'][0][0];holds=[]
    for t in TARGETS:
        p,meta=ps['object',t];v=p.run(larger,meta['returns'],max_steps=STEP_LIMIT,chunk=17);need(v['outcome']['status']=='MODEL_HELD' or v['outcome']==objects.object_reference(larger),'LARGE_OBJECT_DISAGREEMENT');holds.append({'target':t,'input':blob(larger),'observation':v})
    save(d/'larger-compiler-case.json',holds);s=summary(rows,chains,[x for x in holds if x['observation']['outcome']['status']=='MODEL_HELD'],im);save(d/'summary.json',s);base.seal(d);return s

def verify(d):
    base.check_manifest(d);sys.setrecursionlimit(10000);im=images();cs=fixture_cases(im);ps={}
    need(load(d/'environment.json')['source_manifest']==blob((ROOT/'SHA256SUMS').read_bytes()),'SOURCE_PIN')
    need(load(d/'roster.json')==[{'id':x['id'],'program':x['program'],'input':blob(x['raw']),'expected':x['expected']} for x in cs],'ROSTER')
    for n,(image,_) in im.items():
        for t in TARGETS:
            td=d/'programs'/n/t;a,m=emit.build(image,t);need(all((td/k).read_bytes()==b for k,b in a.items()) and load(td/'build.json')==m,'ARTIFACT_REGEN');p=model.ProcessModel(t,a['entry.elf']);need(p.meta==load(td/'structural.json') and section_text((td/'assembler.o').read_bytes(),t)==p.code,'STRUCTURAL_REPLAY');ps[n,t]=(p,m)
    rows=load(d/'cases.json');need(len(rows)==len(cs),'CASE_COUNT')
    for r,c in zip(rows,cs):need(r==observed_row(c,{t:model_case(*ps[c['program'],t],c) for t in TARGETS},r['x64_native']) and r['x64_native']==c['expected'],'CASE_REPLAY')
    chains=load(d/'chains.json');need([x['target'] for x in chains]==list(TARGETS),'CHAIN_ROSTER');ss,cfg,image=specimen()
    for chain in chains:
        t=chain['target']
        def obs(n,raw):
            p,m=ps[n,t];v=p.run(raw,m['returns'],max_steps=STEP_LIMIT,chunk=17);return v['outcome'],{k:x for k,x in v.items() if k!='outcome'}
        b,recs=compile_chain(obs,ss,cfg,image);need(chain=={'target':t,'stages':recs,'generated':blob(b),'actual_host_execution':{'status':'COMPUTED','value':42}} and (d/(t+'-generated-x64.elf')).read_bytes()==b,'CHAIN_REPLAY')
    larger=parent.programs()['scalar_ops'][0][0];holds=load(d/'larger-compiler-case.json');need([x['target'] for x in holds]==list(TARGETS),'HOLD_ROSTER')
    for x in holds:
        p,m=ps['object',x['target']];need(x=={'target':x['target'],'input':blob(larger),'observation':p.run(larger,m['returns'],max_steps=STEP_LIMIT,chunk=17)},'HOLD_REPLAY')
    s=summary(rows,chains,[x for x in holds if x['observation']['outcome']['status']=='MODEL_HELD'],im);need(s==load(d/'summary.json'),'SUMMARY');return {'status':'PASS_PASSIVE','direct_elfs_regenerated':len(im)*2,'cases_replayed':len(rows),'chains_replayed':len(chains),'archived_executables_run':False,**BOUND}

def target_observe(prefix,path,raw,ret):
    try:r=subprocess.run([*prefix,str(path.resolve())],input=raw,capture_output=True,timeout=180)
    except (OSError,subprocess.TimeoutExpired) as e:return {'status':'ENVIRONMENT_FAILURE','reason':type(e).__name__},{}
    detail={'returncode':r.returncode,'stdout':blob(r.stdout),'stderr_hex':r.stderr.hex()}
    if r.stderr:return {'status':'ENVIRONMENT_FAILURE','reason':'STDERR'},detail
    if not r.returncode:
        if ret=='u64':return ({'status':'COMPUTED','value':int.from_bytes(r.stdout,'little')} if len(r.stdout)==8 else {'status':'ENVIRONMENT_FAILURE','reason':'OUTPUT_SHAPE'}),detail
        return computed(r.stdout),detail
    if r.returncode in direct.STOPS and not r.stdout:s,k=direct.STOPS[r.returncode];return {'status':s,'reason':k},detail
    return {'status':'ENVIRONMENT_FAILURE','reason':'EXIT_OR_PARTIAL_OUTPUT'},detail

def target_qualify(d,target,runner,authorized):
    need(authorized,'EXPLICIT_FIXTURE_AUTHORIZATION_REQUIRED');prefix,route=execution_route(target,runner);d.mkdir(parents=True,exist_ok=False);sys.setrecursionlimit(10000);save(d/'environment.json',{'target':target,'execution_route':route,'platform':platform.platform(),'runner':prefix,'source_manifest':blob((ROOT/'SHA256SUMS').read_bytes()),**BOUND});im=images();paths={};rows=[];chains=[]
    for n,(image,_) in im.items():
        td=d/'programs'/n;_,m=artifact(td,image,target,False);paths[n]=(td/'entry.elf',m['returns'])
    def obs(n,raw):p,r=paths[n];return target_observe(prefix,p,raw,r)
    try:
        for c in parent.roster():
            v,detail=obs(c['program'],c['raw']);r={'id':c['id'],'input':blob(c['raw']),'expected':c['expected'],'observed':v,'process':detail};rows.append(r);save(d/'cases.json',rows);need(v==c['expected'],'TARGET_CASE:'+c['id'])
        # Reconstruct the x86 compiler fixed point using target-executed compiler stages.
        for n in parent.STAGES:
            ss,cfg=parent.programs()[n];b,rec=compile_chain(obs,ss,cfg,im[n][0]);(d/(n+'-generated-x64.elf')).write_bytes(b);chains.append({'stage':n,'generated':blob(b),'observations':rec});save(d/'reconstruction.json',chains)
    except (ValueError,OSError,RuntimeError) as e:
        save(d/'summary.json',{'status':'HELD','reason':str(e),'completed_cases':len(rows),'completed_reconstructions':len(chains),**BOUND});base.seal(d);raise
    result={'status':'PASS_BOUNDED_TARGET_OCCURRENCE','route':route,'target':target,'cases':len(rows),'x86_compiler_reconstructions':len(chains),'target_selfhosting':'NOT_ESTABLISHED',**BOUND};save(d/'summary.json',result);base.seal(d);return result
