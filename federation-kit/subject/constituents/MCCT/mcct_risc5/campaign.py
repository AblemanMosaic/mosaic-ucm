"""Portable pure-kernel fixed roster: direct object + cross-assembler + local byte models.
Target execution is separate and requires an explicit fresh receiver invocation.
"""
import hashlib,json,platform,shutil,struct,sys
from pathlib import Path
from mcct_lift5 import lift,validate,campaign as old,portable
from mcct_win5 import campaign as win
from mcct_general2 import source_oracle as oracle,frontend as frontend
from mcct_e.proof import Z3
from mcct_boot4 import campaign as base
from . import emit,model,inspect
ROOT=Path(__file__).resolve().parents[1];FIX=ROOT/'fixtures/maturity5r3';C_FIX=old.FIX
BOUND=old.BOUND;save=old.save;load=old.load;blob=old.blob;need=old.need
EXTRA='scalar-multimodule'

def names():return sorted([*load(C_FIX/'roster.json'),EXTRA])
def subject(n):
    if n==EXTRA:return [(FIX/'scalar.hlir').read_bytes(),(FIX/'application.hlir').read_bytes()],2,None
    raw=(C_FIX/(n+'.c')).read_bytes();h,a=lift.lift(raw);return [h],a,raw

def expected_h(h):
    if h['status']=='COMPUTED':return win.result(0,h['value'])
    need(h['status']=='REFUSED' and h['reason'] in ('REQUIRE','SHIFT_RANGE'),'ORACLE_HOLD');return win.result(4 if h['reason']=='REQUIRE' else 1,model.SENTINEL)

def cases(n,sources,a,ast=None):
    if n!=EXTRA:
        # Same case IDs and semantics as R002. No C execution on undefined inputs.
        if ast is None:ast=validate.clang_ast(C_FIX/(n+'.c'))
        rows=win.case_specs(n,ast,sources[0],a)
    else:
        o=oracle.check_sources(sources,lift.config(a));rows=[]
        for args in [[0,0],[0,64],[1,0],[1,63],[1,64],[3,5],[7,2],[2**64-1,1],[2**64-1,63],[2**63,0],[2**63,1],[2**63,63],[2**64-1,2**64-1],[5,65],[1,32],[255,8]]:
            h=oracle.execute(o,struct.pack('<QQ',*args));rows.append({'id':'hlir:'+str(len(rows)),'kind':'hlir','args':args,'count':a,'nulls':0,'hlir':h,'expected':expected_h(h)})
        for id,count,nulls,status in [('arity-over',3,0,2),('arity-before-null',3,3,2),('arity-under',1,0,2),('null-input',2,1,3),('null-output',2,2,3)]:rows.append({'id':id,'kind':'abi','args':[0]*a,'count':count,'nulls':nulls,'expected':win.result(status,model.SENTINEL)})
    # Exercise complete 64-bit count rather than a truncated target comparison.
    rows.append({'id':'arity-high-bits','kind':'abi','args':[0]*a,'count':a+(1<<32),'nulls':3,'expected':win.result(2,model.SENTINEL)})
    return rows

def cmd(argv,log):
    p,r=old.run(argv,timeout=60);save(log,r);need(p.returncode==0,'COMMAND_FAILURE:'+str(argv[0])+':'+p.stderr.decode(errors='replace'));return p.stdout

def artifacts(n,t,d):
    src,a,raw=subject(n);art,meta=emit.lower(src,lift.config(a),('lifted','fkernel'),a,t);d.mkdir(parents=True,exist_ok=False)
    for k,b in art.items():(d/k).write_bytes(b)
    save(d/'lowering.json',meta);return art,meta

def build_receiver(t,d):
    triple,m,flags=emit.TARGETS[t];cc=['clang','--target='+triple,*flags]
    cmd([*cc,'-c',d/'kernel.s','-o',d/'assembler.o'],d/'assembler.log.json')
    direct=inspect.function((d/'kernel.o').read_bytes(),m,1);asm=inspect.function((d/'assembler.o').read_bytes(),m,1);need(direct[0]==asm[0]==(d/'kernel.text').read_bytes(),'ASSEMBLER_BYTE_CORRESPONDENCE')
    cmd([*cc,'-nostdlib','-static','-fuse-ld=lld','-ffreestanding','-fno-builtin','-fno-stack-protector','-O2',FIX/'runner.c',FIX/'start.S',d/'kernel.o','-Wl,-e,_start,--no-relax','-o',d/'receiver.elf'],d/'receiver.log.json')
    linked=inspect.function((d/'receiver.elf').read_bytes(),m,2);need(linked[0]==direct[0],'LINKED_CODE_CORRESPONDENCE')
    (d/'direct.disassembly.txt').write_bytes(cmd(['llvm-objdump','-d','-t','-r',d/'kernel.o'],d/'decode.log.json'))
    return structural(t,d)

def structural(t,d):
    _,m,_=emit.TARGETS[t];a=inspect.function((d/'kernel.o').read_bytes(),m,1);b=inspect.function((d/'assembler.o').read_bytes(),m,1);l=inspect.function((d/'receiver.elf').read_bytes(),m,2)
    need(a[0]==b[0]==l[0]==(d/'kernel.text').read_bytes(),'STRUCTURAL_CORRESPONDENCE');return {'direct':a[1],'assembler':b[1],'receiver':l[1]}

def program_record(n,t,d,art,meta):
    return {'lowering':meta,'artifacts':{k:blob(v) for k,v in art.items()},'structural':structural(t,d),'assembler_object':blob((d/'assembler.o').read_bytes()),'receiver':blob((d/'receiver.elf').read_bytes())}

def summarize(programs,rows):
    return {'schema':'mcct.risc5.qualification.v1','status':'PASS_BOUNDED_MODELED','programs':len(programs),'direct_elf_objects':sum(len(p['targets']) for p in programs.values()),'cross_assembler_exact':sum(len(p['targets']) for p in programs.values()),'linked_receiver_exact':sum(len(p['targets']) for p in programs.values()),'solver_queries_unsat':sum(p['solver']=='unsat' for p in programs.values()),'cases':len(rows),'matching_cases':sum(r['match'] for r in rows),'c_cases':sum(r['kind']=='kernel' for r in rows),'defined_c_cases':sum(r.get('source',{}).get('status')=='COMPUTED' for r in rows),'undefined_c_cases':sum(r.get('source',{}).get('status')=='C_UNDEFINED_BEHAVIOR' for r in rows),'hlir_only_cases':sum(r['kind']=='hlir' for r in rows),'abi_controls':sum(r['kind']=='abi' for r in rows),'modeled_instruction_observations':sum(len(r['models']) for r in rows),'conventional_host_c_observations':sum(len(r['conventional']) for r in rows),'target_hardware_executions':0,'external_emulator_executions':0,'turn4_external_disposition':'HELD','adversarial_campaign':False,**BOUND}

def identities(d,programs,rows,s):
    sub={'source_manifest':blob((ROOT/'SHA256SUMS').read_bytes()),'programs':{n:{'sources':p['sources'],'arity':p['arity'],'query':p['query'],'targets':{t:{'artifacts':q['artifacts'],'lowering':q['lowering']} for t,q in p['targets'].items()}} for n,p in programs.items()},'cases':[{k:v for k,v in r.items() if k not in ('models','conventional','match')} for r in rows],**BOUND}
    sr=frontend.root('MCCT.RISC5.SUBJECT.V1',sub);cor={'subject_root':sr,'cases':rows,'summary':s,'solver':{n:p['solver'] for n,p in programs.items()}};cr=frontend.root('MCCT.RISC5.CORRESPONDENCE.V1',cor)
    occ={'correspondence_root':cr,'files':{n:h for n,h in old.inventory(d).items() if n not in ('identity.json','REVIEW-HANDOFF.md','unit-tests.log','git-revision.json','verification.json')}}
    return {'subject_root':sr,'correspondence_root':cr,'occurrence_root':frontend.root('MCCT.RISC5.OCCURRENCE.V1',occ),'occurrence':occ}

def qualify(d,zpath,authorized):
    need(authorized,'FIXTURE_AUTHORIZATION_REQUIRED');need(sys.platform=='linux' and platform.machine()=='x86_64','BUILDER_HOST');d.mkdir(parents=True,exist_ok=False);z=Z3(zpath)
    tools={}
    for n in ('clang','gcc','ld.lld','llvm-objdump'):
        exe=shutil.which(n);need(exe,'TOOL:'+n);p,r=old.run([exe,'--version']);need(p.returncode==0,'TOOL_VERSION');tools[n]={'path':str(Path(exe).resolve()),'binary':blob(Path(exe).resolve().read_bytes()),'version':p.stdout.decode(errors='replace').splitlines()[0]}
    save(d/'environment.json',{**base.metadata(),'tools':tools,'solver':z.identity,'source_manifest':blob((ROOT/'SHA256SUMS').read_bytes()),'target_execution':'NOT_RUN','qemu_available':{t:bool(shutil.which('qemu-'+t)) for t in emit.TARGETS},**BOUND});programs={};rows=[]
    for n in names():
        pd=d/'programs'/n;pd.mkdir(parents=True);src,a,raw=subject(n)
        for i,b in enumerate(src):(pd/f'source-{i}.hlir').write_bytes(b)
        ast=None;query=None;solver=None
        if raw is not None:
            (pd/'source.c').write_bytes(raw);ast=validate.clang_ast(pd/'source.c');save(pd/'clang-ast.json',ast);q=validate.query(ast,src[0],a);(pd/'divergence.smt2').write_text(q,encoding='ascii');solver=z.run(q).strip();need(solver=='unsat','TRANSLATION_HELD:'+n);query=blob(q.encode('ascii'));(pd/'solver.txt').write_text(solver+'\n');(pd/'wrapper.c').write_bytes(old.wrapper(a))
            for cc in ('gcc','clang'):cmd([cc,'-std=c11','-pedantic-errors','-Werror','-fno-builtin','-O2',pd/'source.c',pd/'wrapper.c','-o',pd/(cc+'-c')],pd/(cc+'-c.log.json'))
        targets={};data={}
        for t in emit.TARGETS:
            td=pd/t;art,meta=artifacts(n,t,td);build_receiver(t,td);targets[t]=program_record(n,t,td,art,meta);data[t]=(art['kernel.text'],meta['stack_bytes'])
        programs[n]={'sources':[blob(b) for b in src],'arity':a,'query':query,'solver':solver,'targets':targets};logs=[]
        for c in cases(n,src,a,ast):
            obs={t:model.run(t,*data[t],c) for t in emit.TARGETS};cv={}
            if c['kind']=='kernel' and c['source']['status']=='COMPUTED':
                raw_in=struct.pack('<'+'Q'*a,*c['args'])
                for cc in ('gcc','clang'):
                    p,r=old.run([pd/(cc+'-c')],raw_in,30);logs.append({'id':c['id'],'lane':cc,'input_hex':raw_in.hex(),**r});need(p.returncode==0 and not p.stderr and len(p.stdout)==8,'C_WITNESS_FAILURE');cv[cc]={'status':'COMPUTED','value':int.from_bytes(p.stdout,'little')}
            match=all(all(v[k]==x for k,x in c['expected'].items()) for v in obs.values()) and all(v==c.get('source') for v in cv.values());rows.append({'program':n,**c,'models':obs,'conventional':cv,'match':match})
            if not match:save(d/'cases.json',rows);raise ValueError('WITNESS_DISAGREEMENT:'+n+':'+c['id'])
        save(pd/'c-observations.json',logs);save(d/'cases.json',rows);save(d/'programs.json',programs);print(n,'PASS',len(rows),file=sys.stderr,flush=True)
    s=summarize(programs,rows);save(d/'summary.json',s);save(d/'identity.json',identities(d,programs,rows,s));old.seal(d);return s

def verify(d,zpath):
    base.check_manifest(d);need(load(d/'environment.json')['source_manifest']==blob((ROOT/'SHA256SUMS').read_bytes()),'SOURCE_MANIFEST_BINDING');z=Z3(zpath);programs=load(d/'programs.json');rows=load(d/'cases.json');need(set(programs)==set(names()),'ROSTER');idx=0
    for n in names():
        pd=d/'programs'/n;src,a,raw=subject(n);need(all((pd/f'source-{i}.hlir').read_bytes()==b for i,b in enumerate(src)),'SOURCES');ast=None;query=solver=None
        if raw is not None:
            need((pd/'source.c').read_bytes()==raw,'C_SOURCE');ast=validate.clang_ast(pd/'source.c');q=validate.query(ast,src[0],a);need((pd/'divergence.smt2').read_text()==q and z.run(q).strip()=='unsat' and (pd/'solver.txt').read_text().strip()=='unsat','SOLVER_REPLAY');query=blob(q.encode('ascii'));solver='unsat'
        targets={};data={}
        for t in emit.TARGETS:
            td=pd/t;art,meta=emit.lower(src,lift.config(a),('lifted','fkernel'),a,t);need(all((td/k).read_bytes()==v for k,v in art.items()) and load(td/'lowering.json')==meta,'DIRECT_REGENERATION');targets[t]=program_record(n,t,td,art,meta);data[t]=(art['kernel.text'],meta['stack_bytes'])
        need(programs[n]=={'sources':[blob(b) for b in src],'arity':a,'query':query,'solver':solver,'targets':targets},'PROGRAM_RECORD');logs=load(pd/'c-observations.json');li=0
        for c in cases(n,src,a,ast):
            r=rows[idx];idx+=1;obs={t:model.run(t,*data[t],c) for t in emit.TARGETS};cv={}
            if c['kind']=='kernel' and c['source']['status']=='COMPUTED':
                for cc in ('gcc','clang'):
                    l=logs[li];li+=1;need(l['id']==c['id'] and l['lane']==cc and l['input_hex']==struct.pack('<'+'Q'*a,*c['args']).hex() and l['returncode']==0 and not l['stderr_hex'],'C_OBSERVATION_BINDING');v=bytes.fromhex(l['stdout_hex']);need(len(v)==8,'C_OBSERVATION_LENGTH');cv[cc]={'status':'COMPUTED','value':int.from_bytes(v,'little')}
            need(all(all(v[k]==x for k,x in c['expected'].items()) for v in obs.values()) and all(v==c.get('source') for v in cv.values()),'REPLAY_DISAGREEMENT');need(r=={'program':n,**c,'models':obs,'conventional':cv,'match':True},'CASE_RECORD')
        need(li==len(logs),'C_OBSERVATION_ROSTER')
    need(idx==len(rows) and summarize(programs,rows)==load(d/'summary.json'),'SUMMARY');need(load(d/'identity.json')==identities(d,programs,rows,load(d/'summary.json')),'IDENTITIES');return {'status':'PASS_PASSIVE','direct_objects_regenerated':2*len(programs),'model_observations_replayed':2*idx,'solver_queries_replayed':sum(p['solver']=='unsat' for p in programs.values()),'archived_binaries_executed':0,**BOUND}
