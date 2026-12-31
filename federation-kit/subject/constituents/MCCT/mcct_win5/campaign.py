"""Fixed fixture qualification. Linux ABI execution is not Windows loader acceptance."""
import os,platform,struct,sys,subprocess,shutil,json
from pathlib import Path
from mcct_lift5 import lift,validate,portable,campaign as old
from mcct_general2 import source_oracle as oracle,frontend as f
from mcct_e.proof import Z3
from mcct_boot4 import campaign as base
from . import emit,inspect
ROOT=Path(__file__).resolve().parents[1];FIX=ROOT/'fixtures/maturity5r1';BRIDGE=ROOT/'fixtures/maturity5r2';SENTINEL=0xdeadbeefcafebabe
BOUND=old.BOUND;save=old.save;load=old.load;blob=old.blob;need=old.need
LANES=('direct_gcc_msabi','direct_clang_msabi','direct_checked_registers','coff_linked_checked_registers')

def result(status,value):return {'status':status,'output':value,'register_mask':0,'guards_intact':True}
def abi_expected(h):
    if h['status']=='COMPUTED':return result(0,h['value'])
    need(h=={'status':'REFUSED','reason':'SHIFT_RANGE'},'TARGET_OUTCOME_HELD');return result(1,SENTINEL)

def case_specs(n,ast,hl,a):
    o=oracle.check_sources([hl],lift.config(a));rows=[]
    for inp in load(FIX/'roster.json')[n]:
        c=validate.expected(ast,inp);h=oracle.execute(o,struct.pack('<'+'Q'*a,*inp));need(h==old.expected_h(c),'ORACLE_CORRESPONDENCE');rows.append({'id':'kernel:'+str(len(rows)),'kind':'kernel','args':inp,'count':a,'nulls':0,'source':c,'hlir':h,'expected':abi_expected(h)})
    def add(name,count,nulls,expected):rows.append({'id':name,'kind':'abi','args':[0]*a,'count':count,'nulls':nulls,'expected':expected})
    add('arity-over',a+1,0,result(2,SENTINEL));add('arity-before-null',a+1,3,result(2,SENTINEL));add('null-output',a,2,result(3,SENTINEL))
    if a:add('arity-under',a-1,0,result(2,SENTINEL));add('null-input',a,1,result(3,SENTINEL))
    else:
        h=oracle.execute(o,b'');add('zero-arity-null-input',0,1,abi_expected(h))
    return rows

def artifacts(raw,d):
    art,meta=emit.build(raw);d.mkdir(parents=True,exist_ok=False)
    for n,b in art.items():(d/n).write_bytes(b)
    save(d/'lowering.json',meta);return art,meta

def structural(d):
    a=inspect.read_pe((d/'kernel.dll').read_bytes());b=inspect.read_coff((d/'kernel.obj').read_bytes());l=inspect.read_pe((d/'linked.dll').read_bytes());need(a[:2]==b[:2]==l[:2],'PE_COFF_CORRESPONDENCE');need(a[0]==(d/'kernel.text').read_bytes() and a[1]==(d/'kernel.unwind').read_bytes(),'TEXT_UNWIND');need(l[0]==(d/'linked.text').read_bytes(),'LINKED_TEXT');return {'direct':a[2],'coff':b[2],'linked':l[2]}

def cmd(args,log=None,raw=None):
    p,r=old.run(args,raw,30)
    if log:save(log,r)
    need(p.returncode==0,'COMMAND_FAILURE:'+str(args[0])+':'+p.stderr.decode(errors='replace'));return p.stdout

def observe(args,case,lane,logs,path,raw=None):
    p,r=old.run(args,raw,30);logs.append({'case':case['id'],'lane':lane,'input_hex':None if raw is None else raw.hex(),**r})
    if p.returncode or p.stderr:save(path,logs);raise ValueError('WITNESS_ENVIRONMENT_FAILURE:'+lane+':'+case['id'])
    return p.stdout

def parse_bridge(r):
    parts=r.decode('ascii').split();need(len(parts)==4,'BRIDGE_PROTOCOL');s,v,m,g=map(int,parts);need(g in (0,1),'BRIDGE_GUARDS');return {'status':s,'output':v,'register_mask':m,'guards_intact':g==1}

def execute(bridge,text,case,checked,lane,logs,path):
    vals=case['args']+[0]*(4-len(case['args']));r=observe([bridge,text,case['count'],case['nulls'],int(checked),*vals],case,lane,logs,path);return parse_bridge(r)

def summarize(programs,rows):
    kernels=[r for r in rows if r['kind']=='kernel'];controls=[r for r in rows if r['kind']=='abi'];return {'schema':'mcct.win5.qualification.v1','status':'PASS_BOUNDED' if all(r['match'] for r in rows) else 'HELD','programs':len(programs),'direct_pe_dlls':len(programs),'direct_coff_objects':len(programs),'conventionally_linked_coff_dlls':len(programs),'structural_artifacts':3*len(programs),'solver_queries_unsat':sum(r['solver']=='unsat' for r in programs.values()),'kernel_cases':len(kernels),'defined_cases':sum(r['source']['status']=='COMPUTED' for r in kernels),'undefined_cases':sum(r['source']['status']=='C_UNDEFINED_BEHAVIOR' for r in kernels),'abi_controls':len(controls),'cases':len(rows),'matching_cases':sum(r['match'] for r in rows),'native_linux_msabi_observations':sum(len(r['lanes']) for r in rows),'explicit_register_check_observations':sum(2 for r in rows),'conventional_c_observations':sum(len(r['conventional']) for r in rows),'native_windows_loader_executions':0,'target_unwind_execution':'NOT_RUN','turn4_external_disposition':'HELD','adversarial_campaign':False,**BOUND}

def identities(d,programs,rows,summary):
    subject={'source_manifest':blob((ROOT/'SHA256SUMS').read_bytes()),'programs':{n:{k:r[k] for k in ('source','arity','query','artifacts','lowering')} for n,r in programs.items()},'roster':[{k:v for k,v in r.items() if k not in ('lanes','conventional','match')} for r in rows],**BOUND}
    sr=f.root('MCCT.WIN5.SUBJECT.V1',subject)
    correspondence={'subject_root':sr,'cases':rows,'summary':summary,'solver':{n:r['solver'] for n,r in programs.items()}}
    cr=f.root('MCCT.WIN5.CORRESPONDENCE.V1',correspondence)
    occurrence={'correspondence_root':cr,'artifacts':{k:v for k,v in old.inventory(d).items() if k not in ('identity.json','REVIEW-HANDOFF.md','unit-tests.log','git-revision.json','verification.json')}}
    return {'subject_root':sr,'correspondence_root':cr,'occurrence_root':f.root('MCCT.WIN5.OCCURRENCE.V1',occurrence),'occurrence':occurrence}

def qualify(d,zpath,authorized):
    need(authorized,'FIXTURE_AUTHORIZATION_REQUIRED');need(sys.platform=='linux' and platform.machine()=='x86_64','LINUX_X86_64_REQUIRED');d.mkdir(parents=True,exist_ok=False);z=Z3(zpath);save(d/'environment.json',{**base.metadata(),'solver':z.identity,'source_manifest':blob((ROOT/'SHA256SUMS').read_bytes()),'host':'Linux x86-64; RX mapping of extracted PE code, not PE loader','portable_tools':portable.tool_info(),**BOUND})
    for cc in ('gcc','clang'):
        cmd([cc,'-O2','-Wall','-Wextra','-Werror',BRIDGE/'bridge.c',BRIDGE/'bridge.S','-o',d/(cc+'-bridge')],d/(cc+'-bridge.build.json'))
    programs={};rows=[]
    for n in sorted(load(FIX/'roster.json')):
        pd=d/'programs'/n;raw=(FIX/(n+'.c')).read_bytes();art,m=artifacts(raw,pd);a=m['arity'];(pd/'source.c').write_bytes(raw);ast=validate.clang_ast(pd/'source.c');save(pd/'clang-ast.json',ast);q=validate.query(ast,art['lifted.hlir'],a);(pd/'divergence.smt2').write_text(q,encoding='ascii');s=z.run(q).strip();need(s=='unsat','TRANSLATION_HELD:'+n);(pd/'solver.txt').write_text(s+'\n')
        cmd(['lld-link','/dll','/noentry','/nodefaultlib','/export:mcct_eval','/timestamp:0','/out:'+str(pd/'linked.dll'),'/implib:'+str(pd/'linked.lib'),pd/'kernel.obj'],pd/'lld-link.json');(pd/'linked.text').write_bytes(inspect.read_pe((pd/'linked.dll').read_bytes())[0]);st=structural(pd)
        for name,args in [('direct.headers',['-p','--unwind-info',pd/'kernel.dll']),('direct.disassembly',['-d',pd/'kernel.dll']),('coff.headers',['-r','-t',pd/'kernel.obj']),('linked.headers',['-p','--unwind-info',pd/'linked.dll'])]:
            (pd/(name+'.txt')).write_bytes(cmd(['llvm-objdump',*args],pd/(name+'.log.json')))
        (pd/'wrapper.c').write_bytes(old.wrapper(a))
        for cc in ('gcc','clang'):cmd([cc,'-std=c11','-pedantic-errors','-Werror','-fno-builtin','-O2',pd/'source.c',pd/'wrapper.c','-o',pd/(cc+'-c')],pd/(cc+'-c.build.json'))
        programs[n]={'source':blob(raw),'arity':a,'solver':s,'query':blob(q.encode('ascii')),'artifacts':{k:blob(v) for k,v in art.items()},'linked_dll':blob((pd/'linked.dll').read_bytes()),'linked_text':blob((pd/'linked.text').read_bytes()),'structural':st,'lowering':m}
        logs=[];logpath=pd/'observations.json'
        for c in case_specs(n,ast,art['lifted.hlir'],a):
            obs={lane:execute(d/(cc+'-bridge'),pd/text,c,check,lane,logs,logpath) for lane,cc,text,check in [(LANES[0],'gcc','kernel.text',False),(LANES[1],'clang','kernel.text',False),(LANES[2],'gcc','kernel.text',True),(LANES[3],'clang','linked.text',True)]};cv={}
            if c['kind']=='kernel' and c['source']['status']=='COMPUTED':
                for cc in ('gcc','clang'):
                    out=observe([pd/(cc+'-c')],c,'c_'+cc,logs,logpath,raw=struct.pack('<'+'Q'*a,*c['args']));need(len(out)==8,'C_OUTPUT');cv[cc]={'status':'COMPUTED','value':int.from_bytes(out,'little')}
            row={'program':n,**c,'lanes':obs,'conventional':cv,'match':all(v==c['expected'] for v in obs.values()) and all(v==c.get('source') for v in cv.values())};rows.append(row);save(logpath,logs)
            if not row['match']:save(d/'cases.json',rows);raise ValueError('WITNESS_DISAGREEMENT:'+n+':'+c['id'])
        save(d/'cases.json',rows);save(d/'programs.json',programs);print(n,'PASS',len(rows),file=sys.stderr,flush=True)
    s=summarize(programs,rows);save(d/'summary.json',s);save(d/'identity.json',identities(d,programs,rows,s));old.seal(d);return s

def verify(d,zpath):
    base.check_manifest(d);need(load(d/'environment.json')['source_manifest']==blob((ROOT/'SHA256SUMS').read_bytes()),'SOURCE_MANIFEST_BINDING');z=Z3(zpath);programs=load(d/'programs.json');rows=load(d/'cases.json');need(set(programs)==set(load(FIX/'roster.json')),'PROGRAM_ROSTER');idx=0
    for n in sorted(programs):
        pd=d/'programs'/n;raw=(FIX/(n+'.c')).read_bytes();art,m=emit.build(raw);a=m['arity'];need((pd/'source.c').read_bytes()==raw and all((pd/k).read_bytes()==v for k,v in art.items()),'DIRECT_REGENERATION');need(load(pd/'lowering.json')==m,'LOWERING');ast=validate.clang_ast(pd/'source.c');q=validate.query(ast,art['lifted.hlir'],a);need((pd/'divergence.smt2').read_text()==q and z.run(q).strip()=='unsat' and (pd/'solver.txt').read_text().strip()=='unsat','SOLVER_REPLAY');record={'source':blob(raw),'arity':a,'solver':'unsat','query':blob(q.encode('ascii')),'artifacts':{k:blob(v) for k,v in art.items()},'linked_dll':blob((pd/'linked.dll').read_bytes()),'linked_text':blob((pd/'linked.text').read_bytes()),'structural':structural(pd),'lowering':m};need(record==programs[n],'PROGRAM_RECORD')
        logs=load(pd/'observations.json');li=0
        for c in case_specs(n,ast,art['lifted.hlir'],a):
            r=rows[idx];idx+=1;need({k:v for k,v in r.items() if k not in ('lanes','conventional','match')}=={'program':n,**c},'CASE_RECORD');need(set(r['lanes'])==set(LANES) and all(v==c['expected'] for v in r['lanes'].values()),'ABI_OBSERVATIONS');expected_c={'gcc','clang'} if c['kind']=='kernel' and c['source']['status']=='COMPUTED' else set();need(set(r['conventional'])==expected_c and all(v==c.get('source') for v in r['conventional'].values()) and r['match'] is True,'C_OBSERVATIONS')
            for lane in [*LANES,*('c_'+cc for cc in ('gcc','clang') if cc in expected_c)]:
                log=logs[li];li+=1;need(log['case']==c['id'] and log['lane']==lane and log['returncode']==0 and log['stderr_hex']=='','RAW_OBSERVATION_IDENTITY');b=bytes.fromhex(log['stdout_hex'])
                if lane in LANES:need(log['input_hex'] is None and parse_bridge(b)==r['lanes'][lane],'RAW_ABI_OBSERVATION')
                else:need(log['input_hex']==struct.pack('<'+'Q'*a,*c['args']).hex() and len(b)==8 and int.from_bytes(b,'little')==r['conventional'][lane[2:]]['value'],'RAW_C_OBSERVATION')
        need(li==len(logs),'RAW_OBSERVATION_ROSTER')
    need(idx==len(rows) and summarize(programs,rows)==load(d/'summary.json'),'SUMMARY');need(load(d/'identity.json')==identities(d,programs,rows,load(d/'summary.json')),'EVIDENCE_IDENTITIES');return {'status':'PASS_PASSIVE','direct_pe_regenerated':len(programs),'direct_coff_regenerated':len(programs),'linked_pe_structures':len(programs),'solver_replayed':len(programs),'recorded_cases_checked':idx,'archived_binaries_executed':0,**BOUND}
