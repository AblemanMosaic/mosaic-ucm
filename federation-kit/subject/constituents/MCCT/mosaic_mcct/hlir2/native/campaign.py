"""Reproducible structured direct realization and actual dependency witnesses."""
import json,subprocess,shutil,zipfile,collections,re,sys,struct
from pathlib import Path
from mcct_common import ROOT,sha,digest,dump,read,need,env,file_identity
from mcct.model import root
from mcct_g.elf import build
from mcct_c.observe import parse_symbols
from mcct_c.elf import inspect
from mcct_i.mcrm_bridge import compare
from ..model import parse,execute,vector,UINT
from ..fixtures import cases,oracle
from ..governance import compile_obligations
from ...dependencies import bind
from .lower import compile_hlir2,PROFILES
from .machine import Machine,flatten,outcome,SENTINEL
from .executable import build_fixture,execute_fixture
from .governance import compile_native_contract,readiness

def run(cmd,cwd):
    r=subprocess.run([str(x) for x in cmd],cwd=cwd,env=env(),capture_output=True,timeout=90)
    if r.returncode:raise RuntimeError(str(cmd)+'\n'+r.stderr.decode(errors='replace'))
    return r.stdout

def external_witness(d,target,functions,tools):
    x,m,march,abi=PROFILES[target];obj,_,_=build([(name,code) for name,code,plan in functions],x,m);(d/'kernels.o').write_bytes(obj)
    def regions(p):
        text=run([tools['readelf'],'-sW',p.name],d).decode();(d/(p.stem+'-symbols.txt')).write_text(text);sy,und=parse_symbols(text);need(not und and set(sy)=={f[0] for f in functions},'SYMBOL_CLOSURE');return inspect(p,sy)['regions']
    rs=regions(d/'kernels.o');expected={};
    for name,code,plan in functions:
        r=rs[name];need(obj[r['file_offset']:r['file_offset']+r['size_bytes']]==code and not r['section_relocation_tables'],'OBJECT_REGION');expected.update({r['section_offset']+a['offset']:a['op'] for a in plan})
    dis=run([tools['llvm-objdump'],'-d','--no-show-raw-insn','-M','no-aliases,numeric','kernels.o'],d).decode();(d/'disassembly.txt').write_text(dis);lines=['.text','.option norvc','.option norelax'];seen={};current=None
    for l in dis.splitlines():
        label=re.fullmatch(r'([0-9a-f]+) <([^>]+)>:',l.strip())
        if label:
            if current:lines.append(f'.size {current}, .-{current}')
            current=label[2];need(current in rs,'DISASSEMBLY_SYMBOL');lines.extend([f'.globl {current}',f'.type {current}, @function',current+':']);continue
        mt=re.match(r'^\s*([0-9a-f]+):\s+([a-z][a-z0-9.]*)\s*(.*)$',l)
        if not mt:continue
        pc=int(mt[1],16);op=mt[2];args=mt[3].strip();need(pc not in seen,'DUPLICATE_INSTRUCTION');seen[pc]=op
        if op in ('beq','bne','bltu','bgeu','jal'):
            t=re.search(r'0x([0-9a-f]+)\s*<[^>]+>$',args);need(t is not None,'BRANCH_DISASSEMBLY');args=args[:t.start()]+str(int(t[1],16)-pc)
        lines.append(op+' '+args)
    if current:lines.append(f'.size {current}, .-{current}')
    need(seen==expected,'EXTERNAL_DECODE');(d/'witness.s').write_text('\n'.join(lines)+'\n');run([tools['clang'],f'--target=riscv{x}-unknown-elf',f'-march={march}',f'-mabi={abi}','-c','witness.s','-o','witness.o'],d)
    ars=regions(d/'witness.o');ar=(d/'witness.o').read_bytes();run([tools['ld.lld'],'-m',f'elf{x}lriscv','-r','kernels.o','-o','linked.o'],d);lr=regions(d/'linked.o');lb=(d/'linked.o').read_bytes()
    for name,code,_ in functions:
        for rr,b in ((ars[name],ar),(lr[name],lb)):
            need(b[rr['file_offset']:rr['file_offset']+rr['size_bytes']]==code and not rr['section_relocation_tables'],'REASSEMBLY_OR_LINK_REGION')
    return {'decoded_words':len(seen),'exact_regions':len(functions),'object_sha256':sha(d/'kernels.o'),'reassembled_object_sha256':sha(d/'witness.o'),'linked_object_sha256':sha(d/'linked.o'),'regions':rs,'external_execution':'NOT_RUN'}

def campaign(private,parent_history,work,out):
    work=Path(work).resolve();out=Path(out).resolve();need(not work.exists() and not out.exists(),'NEW_DIRS');work.mkdir(parents=True);out.mkdir(parents=True);pin=next(r for r in read(ROOT/'spec/history-lock.json') if r['file']=='MCCT-0.2.0a1-EVIDENCE-AND-HISTORY.zip');need(sha(parent_history)==pin['sha256'],'PARENT_EVIDENCE_PIN');deps,records=bind(private,work/'deps',('UCM','JNANA_STAGE_D','UGK'));dump(out/'dependency.json',records)
    tools={k:shutil.which(k) for k in ('clang','llvm-objdump','readelf','ld.lld')};need(all(tools.values()),'WITNESS_TOOLS');dump(out/'tools.json',{k:file_identity(v) for k,v in tools.items()});counts=collections.Counter();targets={t:[] for t in PROFILES};rows=[];outcomes=collections.Counter();per_target={t:collections.Counter() for t in PROFILES};hist='MCCT-0.2.0a1-EVIDENCE-HISTORY/turn1/clean-out/'
    with zipfile.ZipFile(parent_history) as z:
        def prior(n):return json.loads(z.read(hist+n))
        for p in sorted((ROOT/'fixtures/hlir2').glob('*.hlir')):
            name=p.stem;raw=p.read_bytes();d=parse(raw);vs=cases(name);ex=[oracle(name,v) for v in vs];old=prior(name+'/cases.json');need([r['input'] for r in old]==vs and [r['expected'] for r in old]==ex,'PARENT_CASE_BIND');a0=prior(name+'/abi.json');need(d['ir_root']==a0['ir_root'],'PARENT_IR');g=compile_obligations(raw);oldg=prior(name+'/governance.json');need(g['amcas_ir']==oldg['amcas_ir'],'T1_AMCAS_DRIFT');counts['parent_module_amcas_exact']+=1;counts['parent_requirements']+=g['requirement_count'];counts['parent_obligations']+=len(g['amcas_ir']['obligations']);dest=out/name;dest.mkdir();dump(dest/'parent-governance.json',g);dump(dest/'abi.json',a0);dump(dest/'cases.json',[{'input':v,'expected':e} for v,e in zip(vs,ex)]);counts['unique_cases']+=len(vs);outcomes.update(e.get('reason','OK') for e in ex);old_lanes=[prior(name+'/'+k+'-runtime.json') for k in ('O0','O2','wasm')];need(all(len(k)==len(ex) for k in old_lanes),'PARENT_LANES');row={'module':name,'ir_root':d['ir_root'],'cases':len(vs),'targets':{}}
            for target in PROFILES:
                q=compile_hlir2(raw,target);a=q['abi'];need(a==a0,'ABI_DRIFT');f=dest/target;f.mkdir();(f/'entry.o').write_bytes(q['object']);(f/'entry.text.bin').write_bytes(q['code']);dump(f/'lowering.json',q['receipt']);dump(f/'execution-ir.json',q['execution_ir']);mac=Machine(q['code'],target,stack_bytes=q['receipt']['stack_bytes']);need(mac.rows==q['receipt']['instruction_plan'],'BYTE_DECODE');obs=[];expected=[]
                for i,(v,e) in enumerate(zip(vs,ex)):
                    need(execute(raw,v)['outcome']==e,'LOCAL_ORACLE');rr=mac.run(flatten(a,v),a['input_words'],a['output_words'],seed=i%7);o=outcome(a,rr['status_code'],rr['words']);need(o==e,'DIRECT_DIVERGENCE');need(all([rr['status_code'],rr['words']]==lane[i] for lane in old_lanes),'PARENT_NATIVE_TRANSCRIPT_DIVERGENCE');obs.append(rr);expected.append(o);counts['direct_calls']+=1;counts['historical_native_wasm_comparisons']+=3;counts['steps']+=rr['steps'];per_target[target]['calls']+=1;per_target[target]['steps']+=rr['steps'];per_target[target]['memory_reads']+=rr['memory_reads'];per_target[target]['memory_writes']+=rr['memory_writes'];per_target[target]['max_stack_bytes']=max(per_target[target]['max_stack_bytes'],rr['max_stack_bytes'])
                dump(f/'execution.json',obs);comp=compare(ex,expected);need(comp['verdict']['mcrm']=='behavior_match','MCRM_BEHAVIOR');dump(f/'mcrm.json',comp);counts['mcrm_lanes']+=1
                w=flatten(a,vs[0]);ni=a['input_words'];no=a['output_words'];control=[]
                for kw in ({'input_length':ni+1},{'output_length':no+1}):
                    r=mac.run(w,ni,no,**kw);need(r['status_code']==a['status_codes']['ABI_LENGTH'] and not r['output_writes'] and r['words']==[SENTINEL]*no and r['memory_reads']==0,'ABI_LENGTH');control.append({'input':kw,'witness':r});counts['abi_length_checks']+=1
                off=0
                for pa in a['params']:
                    t=pa['type'];v=vector(t);base=v[0] if v else t
                    if base!='u32':
                        b=w.copy();b[off]=2 if base=='bool' else 1<<UINT[base];r=mac.run(b,ni,no);need(r['status_code']==a['status_codes']['INPUT_TYPE_OR_RANGE'] and not r['output_writes'] and r['words']==[SENTINEL]*no,'ABI_RANGE');control.append({'input_words':b,'witness':r});counts['abi_range_checks']+=1;break
                    off+=v[1] if v else 1
                dump(f/'abi-controls.json',control)
                for label,idx in [('ok',next(i for i,e in enumerate(ex) if e['status']=='OK')),('refused',next((i for i,e in enumerate(ex) if e['status']=='REFUSED'),None))]:
                    if idx is None:continue
                    o=build_fixture(raw,target,vs[idx]);r=execute_fixture(o);need(r['outcome']==ex[idx],'FIXTURE_EXEC_DIVERGENCE');(f/(label+'.elf')).write_bytes(o['elf']);dump(f/(label+'-executable.json'),{'input':vs[idx],'expected':ex[idx],'receipt':o['receipt'],'witness':r});(f/(label+'-readelf.txt')).write_bytes(run([tools['readelf'],'-h','-l',label+'.elf'],f));counts['direct_fixture_executables']+=1
                targets[target].append(('mcct_'+name,q['code'],q['receipt']['instruction_plan']));row['targets'][target]={'code_sha256':q['receipt']['code_sha256'],'object_sha256':q['receipt']['object_sha256'],'code_bytes':len(q['code']),'stack_bytes':q['receipt']['stack_bytes'],'transcript_root':root(obs)};per_target[target]['code_bytes']+=len(q['code']);counts['direct_objects']+=1
            rows.append(row);print(name,len(vs),'PASS',flush=True)
    external={}
    for t,fs in targets.items():
        d=out/('external-'+t);d.mkdir();w=external_witness(d,t,fs,tools);dump(d/'witness.json',w);external[t]={k:v for k,v in w.items() if k!='regions'};counts['external_instruction_words']+=w['decoded_words'];counts['external_exact_regions']+=w['exact_regions']
    g=compile_native_contract(rows);dump(out/'native-governance.json',g);counts['new_requirements']=g['requirement_count'];counts['new_obligations']=len(g['amcas_ir']['obligations']);counts['new_rsc_configs']=len(g['configurations']);counts['new_rsc_refusals']=len(g['refusal_controls']);dump(out/'mcir-readiness.json',readiness(rows))
    # Isolated native UGK public fixture; raw native receipt roots are intentionally non-deterministic.
    ugko=out/'ugk';run([sys.executable,'-B',ROOT/'tools/ugk-fixture-worker.py','--ugk',deps['UGK'],'--state',work/'ugk-state','--out',ugko],work);u=read(ugko/'summary.json');need(u['chain_verified'] and read(ugko/'unfounded.json')['callback_calls']==0,'UGK_FIXTURE');counts['ugk_fixture_cases']=u['cases'];counts['ugk_fixture_successes']=u['success'];counts['ugk_fixture_refusals']=u['refused'];counts['ugk_native_receipts']=u['receipts'];counts['ugk_receipt_before_callbacks']=u['callback_count']
    result={'schema':'mosaic.mcct.maturity.t2.replay.v1','counts':dict(counts),'outcomes':dict(outcomes),'modules':rows,'per_target':{k:dict(v) for k,v in per_target.items()},'external':external,'parent_evidence_sha256':pin['sha256'],'native_amcas_ir_root':g['amcas_ir']['ir_root'],'ugk':u,'mcir_ceir_admission':'HELD','independent_isa_execution':'NOT_RUN','live_host_effects':'HELD','standing':'INFORMATION_ONLY','authority_effect':'NONE','obligations_discharged':0};dump(out/'summary.json',result);return result
