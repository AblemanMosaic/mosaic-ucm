"""Bounded native compiler bootstrap. Builder observations, no authority."""
import struct,subprocess,shutil,random,zipfile,io,platform,sys
from pathlib import Path
from mcct_common import ROOT,digest,sha,read,dump,need,env,file_identity
from mcct_c.elf import inspect
from mcct_c.observe import parse_symbols
from mcct_g.machine import execute
from mcct_i.mcrm_bridge import compare
from ..dependencies import bind
from ..hlir2.model import evaluate
from ..hlir2.native.lower import compile_hlir2,PROFILES
from ..hlir2.native.machine import Machine,decode_all,SENTINEL
from ..hlir2.native.campaign import external_witness,run
from ..hlir2.portable.lower import compile_portable,TARGETS
from ..hlir2.portable.application import build_upper
from ..hlir2.ucl import compile_bound,run_bound
from ..hlir2.governance import compile_obligations
from .encoder import SOURCE,TARGET,OPS,BY_OP,LIMIT,pack,records_for,reference,values,stage0,model_encode
from .application import build_encoder_app,build_chain_app
from . import chain

def encoder_cases():
    rng=random.Random(47021);valid=[];bad=[]
    for op in OPS:
        oid,f=op['id'],op['format'];bounds={0:[0],1:[0,1,2047,2048,4095],2:[0,1,31,32,63],3:[0,1,2047,2048,4095],4:[0,4,4092,4096,8188],5:[0,1,524287,524288,1048575],6:[0,4,1048572,1048576,2097148]}[f]
        for i in range(12):
            d,s,t=[0,31,1] if i==0 else [rng.randrange(32) for _ in range(3)];k=bounds[i%len(bounds)]
            if f in (1,2):t=0
            if f in (3,4):d=0
            if f in (5,6):s=t=0
            valid.append([oid,d,s,t,k])
        r=valid[-1].copy();r[4]={0:1,1:4096,2:64,3:4096,4:8192,5:1048576,6:2097152}[f];bad.append(r)
        if f in (1,2):r=valid[-1].copy();r[3]=1;bad.append(r)
        if f in (3,4):r=valid[-1].copy();r[1]=1;bad.append(r)
        if f in (5,6):r=valid[-1].copy();r[2]=1;bad.append(r)
        if f in (4,6):r=valid[-1].copy();r[4]=2;bad.append(r)
    bad += [[26,0,0,0,0],[2**32-1,0,0,0,0],[0,32,0,0,0],[0,0,32,0,0],[0,0,0,32,0]]
    need(all(reference(r) is not None for r in valid) and all(reference(r) is None for r in bad),'CASE_PROFILE');return valid,bad

def asm_line(r):
    oid,d,s,t,k=r;op=OPS[oid];n,f=op['op'],op['format'];sx=lambda x,w:x-(1<<w) if x>=1<<(w-1) else x
    if f==0:return f'{n} x{d}, x{s}, x{t}'
    if f==1:
        k=sx(k,12)
        return f'{n} x{d}, {k}(x{s})' if n in ('lw','lwu','jalr') else f'{n} x{d}, x{s}, {k}'
    if f==2:return f'{n} x{d}, x{s}, {k}'
    if f==3:return f'{n} x{t}, {sx(k,12)}(x{s})'
    if f==4:return f'{n} x{s}, x{t}, {sx(k,13)}'
    if f==5:return f'{n} x{d}, {k}'
    if f==6:return f'{n} x{d}, {sx(k,21)}'
    raise ValueError('FORMAT')

def run_app(app,data,status,expected,stdout_path=None):
    r=subprocess.run([str(app)],input=data,capture_output=True,env={**env(),'PATH':'/nonexistent'},timeout=15);need((r.returncode,r.stdout,r.stderr)==(status,expected,b''),'NATIVE_APP_DIVERGENCE')
    if stdout_path is not None:stdout_path.write_bytes(r.stdout)
    return {'input_sha256':digest(data),'input_bytes':len(data),'exit':r.returncode,'stdout_sha256':digest(r.stdout),'output_bytes':len(r.stdout)}

def native_app(out,kind,artifact):
    d=out/kind;d.mkdir();p=d/'compiler.elf';p.write_bytes(artifact['elf']);p.chmod(0o700);(d/'compiler.text.bin').write_bytes(artifact['code']);dump(d/'receipt.json',artifact['receipt']);return p,d

def parent_parity(parent,out):
    pins={r['file']:r['sha256'] for r in read(ROOT/'spec/history-lock.json')};need(sha(parent)==pins[parent.name],'PARENT_HISTORY_PIN');prefix='MCCT-0.4.0a1-EVIDENCE-HISTORY/';h3name='MCCT-0.3.0a1-EVIDENCE-AND-HISTORY.zip';rows=[]
    with zipfile.ZipFile(parent) as z:
        h3=z.read(prefix+'history/'+h3name);need(digest(h3)==pins[h3name],'PARENT03_PIN')
        with zipfile.ZipFile(io.BytesIO(h3)) as a:
            for path in sorted((ROOT/'fixtures/hlir2').glob('*.hlir')):
                for t in PROFILES:
                    q=compile_hlir2(path.read_bytes(),t);old=a.read(f'MCCT-0.3.0a1-EVIDENCE-HISTORY/turn2/clean-out/{path.stem}/{t}/entry.o');need(q['object']==old,'PARENT_STRUCTURED_PARITY');rows.append([path.stem,t,digest(old)])
        for path in sorted((ROOT/'fixtures/hlir2').glob('*.hlir'))+[ROOT/'fixtures/hlir3/ascii_upper.hlir']:
            for t in TARGETS:
                q=compile_portable(path.read_bytes(),t);old=z.read(f'{prefix}turn3/clean-out/{path.stem}/{t}/entry.o');need(q['object']==old,'PARENT_PORTABLE_PARITY');rows.append([path.stem,t,digest(old)])
        candidates=[x for x in z.namelist() if x.startswith(prefix+'turn3/clean-out/migration/') and x.endswith('/upper.elf')];need(len(candidates)==1,'UPPER_PARENT_PATH');old=z.read(candidates[0]);need(build_upper()['elf']==old,'UPPER_PARENT_PARITY')
    result={'structured_objects':40,'portable_objects':22,'upper_elf_sha256':digest(old),'rows':rows};dump(out/'parent-parity.json',result);return result

def campaign(private,parent,work,out):
    need(sys.platform=='linux' and platform.machine()=='x86_64','NATIVE_LINUX_X86_64_REQUIRED');out=Path(out).resolve();work=Path(work).resolve();need(ROOT not in out.parents and ROOT not in work.parents and not out.exists() and not work.exists(),'NEW_OUTSIDE_SOURCE');out.mkdir(parents=True);work.mkdir(parents=True);deps,dp=bind(private,work/'deps',('UCM','JNANA_STAGE_D'));dump(out/'dependency.json',dp)
    tools={k:shutil.which(k) for k in ('clang','llvm-objdump','readelf','ld.lld')};need(all(tools.values()),'WITNESS_TOOLS');dump(out/'tools.json',{k:file_identity(v) for k,v in tools.items()})
    encoder,ed=native_app(out,'encoder',build_encoder_app());compiler,cd=native_app(out,'chain',build_chain_app());s0,rec=stage0();(ed/'stage0.text.bin').write_bytes(s0['code']);(ed/'stage0.o').write_bytes(s0['object']);dump(ed/'stage0-plan.json',s0['receipt']);dump(ed/'stage0-records.json',rec);(ed/'stage0.records.bin').write_bytes(pack(rec));w=run_app(encoder,pack(rec),0,s0['code'],ed/'stage1-emitted.text.bin');re,steps=model_encode((ed/'stage1-emitted.text.bin').read_bytes(),rec,s0['receipt']['stack_bytes']);need(re==s0['code'],'SELF_ENCODING');(ed/'stage2-modeled.text.bin').write_bytes(re);dump(ed/'self-encoding.json',{'native_observation':w,'modeled_steps':steps,'records':len(rec),'stage0_sha256':digest(s0['code']),'stage1_sha256':sha(ed/'stage1-emitted.text.bin'),'stage2_sha256':digest(re),'standing':'INFORMATION_ONLY','scope':'RESOLVED_INSTRUCTION_ENCODER_ONLY'})
    print('bootstrap reproduced',len(rec),flush=True)
    good,bad=encoder_cases();expected=b''.join(struct.pack('<I',reference(r)) for r in good);dump(ed/'valid-records.json',good);dump(ed/'invalid-records.json',bad);obs=[run_app(encoder,pack(good),0,expected,ed/'valid-words.bin')];model=Machine(re,TARGET,stack_bytes=s0['receipt']['stack_bytes']);model_rows=[];raw=SOURCE.read_bytes()
    for r in good+bad:
        v=reference(r);ref=evaluate(raw,values(r));q=model.run(r,5,1)
        need((v is not None and ref=={'status':'OK','value':v} and q['status_code']==0 and q['words']==[v]) or (v is None and ref['status']=='REFUSED' and q['status_code']!=0 and q['words']==[SENTINEL]),'ENCODER_REFERENCE');model_rows.append(q)
    for r in bad:obs.append(run_app(encoder,pack([good[0],r]),4,b''))
    obs.extend([run_app(encoder,b'',0,b''),run_app(encoder,pack([good[0]])+b'\x00',5,b''),run_app(encoder,pack([good[0]]*LIMIT),0,struct.pack('<I',reference(good[0]))*LIMIT),run_app(encoder,pack([good[0]]*LIMIT)+b'\x00',2,b'')]);dump(ed/'native-observations.json',obs);dump(ed/'model-observations.json',model_rows)
    text='.text\n.option norvc\n.option norelax\n.globl mcct_record_corpus\n.type mcct_record_corpus,@function\nmcct_record_corpus:\n'+'\n'.join(asm_line(r) for r in good)+'\n.size mcct_record_corpus, .-mcct_record_corpus\n';(ed/'record-witness.s').write_text(text);run([tools['clang'],'--target=riscv64-unknown-elf','-march=rv64im','-mabi=lp64','-c','record-witness.s','-o','record-witness.o'],ed);sy,und=parse_symbols(run([tools['readelf'],'-sW','record-witness.o'],ed).decode());need(not und,'RECORD_WITNESS_SYMBOLS');rg=inspect(ed/'record-witness.o',sy)['regions']['mcct_record_corpus'];need((ed/'record-witness.o').read_bytes()[rg['file_offset']:rg['file_offset']+rg['size_bytes']]==expected,'EXTERNAL_RECORD_WORDS')
    modules=[];functions=[('mcct_rv64_encoder',re,decode_all(re,64,True))];module_dir=out/'regenerated';module_dir.mkdir()
    for path in sorted((ROOT/'fixtures/hlir2').glob('*.hlir'))+[ROOT/'fixtures/hlir3/ascii_upper.hlir',chain.CHAIN_SOURCE]:
        p=compile_hlir2(path.read_bytes(),TARGET);rs=records_for(p['receipt']['instruction_plan']);need(rs==records_for(decode_all(p['code'],64,True)),'PLAN_DECODE');w=run_app(encoder,pack(rs),0,p['code'],module_dir/(path.stem+'.native.text.bin'));q,s=model_encode(re,rs,s0['receipt']['stack_bytes']);need(q==p['code'],'REGENERATED_MODULE');(module_dir/(path.stem+'.text.bin')).write_bytes(q);dump(module_dir/(path.stem+'.records.json'),rs);modules.append({'module':path.stem,'words':len(rs),'sha256':digest(q),'native_observation':w,'model_steps':s});functions.append(('mcct_'+path.stem,q,decode_all(q,64,True)))
    wdir=out/'external';wdir.mkdir();ew=external_witness(wdir,TARGET,functions,tools);dump(wdir/'receipt.json',ew)
    print('native encoding + independent encoding witnesses',len(good),len(bad),ew['decoded_words'],flush=True)
    cr=list(chain.records());ce=b''.join(chain.expected_code(r) for r in cr);co=run_app(compiler,pack(cr),0,ce,cd/'compiled-chains.bin');ce=(cd/'compiled-chains.bin').read_bytes();dump(cd/'chain-records.json',cr);(cd/'chain-records.bin').write_bytes(pack(cr));dump(cd/'native-observation.json',co)
    cp=compile_hlir2(chain.CHAIN_SOURCE.read_bytes(),TARGET);cm=Machine((module_dir/'chain_compiler.text.bin').read_bytes(),TARGET,stack_bytes=cp['receipt']['stack_bytes']);rng=random.Random(47022);pairs=[[0,0],[0xffffffff,1],[0x80000000,0x80000000],[0xffffffff,0xffffffff],[1,0],[0xdeadbeef,0x10203040]]+[[rng.getrandbits(32),rng.getrandbits(32)] for _ in range(10)];dump(cd/'execution-pairs.json',pairs);rows=[];total=0;compiler_steps=0
    for i,r in enumerate(cr):
        code=ce[i*28:i*28+28];ref=chain.expected_code(r);words=list(struct.unpack('<7I',ref));q=cm.run(r,5,7);need(q['status_code']==0 and q['words']==words and evaluate(chain.CHAIN_SOURCE.read_bytes(),chain.values(r))=={'status':'OK','value':words},'CHAIN_NATIVE_MODEL');compiler_steps+=q['steps'];res=[]
        for x,y in pairs:
            o=execute(code,64,True,[x,y]);need(o['outcome']=={'status':'DEFINED','value':chain.semantic(r,x,y)},'COMPILED_CHAIN_DIVERGENCE');res.append(o['outcome']['value']);total+=1
        rows.append({'record':r,'region_sha256':digest(code),'outcomes':res,'compiler_model_steps':q['steps']})
    controls=[[5,1,1,1,1],[0,1,0,0,0],[2,1,0,0,0],[1,7,0,0,0],[1,0,0,0,0],[1,1,0,0,7]];cobs=[]
    for r in controls:
        cobs.append(run_app(compiler,pack([cr[0],r]),4,b''));q=cm.run(r,5,7);need(q['status_code']!=0 and q['words']==[SENTINEL]*7,'CHAIN_REFUSAL')
    cobs.extend([run_app(compiler,b'',0,b''),run_app(compiler,pack([cr[0]])+b'\x00',5,b''),run_app(compiler,pack([cr[0]]*LIMIT),0,chain.expected_code(cr[0])*LIMIT),run_app(compiler,pack([cr[0]]*LIMIT)+b'\x00',2,b'')]);dump(cd/'controls.json',cobs);dump(cd/'execution.json',rows)
    print('native chain compilation',len(cr),total,flush=True)
    ucl=[];go=[]
    from uclsh.canonical import canonical_bytes
    from uclsh.vm import Machine as UclMachine
    for src,examples,adapt in [(SOURCE,good[::12]+bad[::8],values),(chain.CHAIN_SOURCE,cr[::97]+controls,chain.values)]:
        b,c=compile_bound(src.read_bytes(),deps['UCM']);m=UclMachine(c);a=[]
        for r in examples:
            v=adapt(r);ref=evaluate(src.read_bytes(),v);o=run_bound(src.read_bytes(),v,m);need(o==ref,'UCL_BOOTSTRAP');a.append({'record':r,'outcome':o})
        (out/(src.stem+'.ucl.json')).write_bytes(b);(out/(src.stem+'.compiled.json')).write_bytes(canonical_bytes(c));dump(out/(src.stem+'.ucl-observations.json'),a);ucl.append({'module':src.stem,'cases':len(a),'compiled_sha256':digest(canonical_bytes(c))});g=compile_obligations(src.read_bytes());dump(out/(src.stem+'.governance.json'),g);go.append({'module':src.stem,'requirements':g['requirement_count'],'obligations':len(g['amcas_ir']['obligations']),'ir_root':g['amcas_ir']['ir_root']})
    comparisons=[compare({'sha256':digest(s0['code'])},{'sha256':digest(re)}),compare({'sha256':digest(expected)},{'sha256':obs[0]['stdout_sha256']}),compare({'sha256':digest(ce)},{'sha256':co['stdout_sha256']})];need(all(c['verdict']['mcrm']=='behavior_match' for c in comparisons),'MCRM_BOOTSTRAP');dump(out/'mcrm.json',comparisons)
    parity=parent_parity(parent,out)
    summary={'standing':'INFORMATION_ONLY','authority_effect':'NONE','obligations_discharged':0,'encoder':{'native_elf_sha256':sha(encoder),'native_elf_bytes':encoder.stat().st_size,'self_region_sha256':digest(re),'self_words':len(rec),'self_modeled_steps':steps,'operations':len(OPS),'valid_records':len(good),'invalid_records':len(bad),'native_processes':1+len(obs)+len(modules),'modeled_record_controls':len(model_rows),'regenerated_modules':modules,'external_corpus_words':len(good),'external_region_words':ew['decoded_words'],'external_regions':ew['exact_regions']},'chain':{'native_elf_sha256':sha(compiler),'native_elf_bytes':compiler.stat().st_size,'canonical_programs':len(cr),'compiled_bytes':len(ce),'native_compilation_processes':1+len(cobs),'modeled_compiler_calls':len(cr)+len(controls),'modeled_compiler_steps':compiler_steps,'emitted_function_executions':total,'compiled_corpus_sha256':digest(ce),'refused_program_controls':len(controls)},'ucl':ucl,'governance':go,'mcrm_matches':len(comparisons),'parent_parity':{'structured_objects':parity['structured_objects'],'portable_objects':parity['portable_objects'],'upper_elf_sha256':parity['upper_elf_sha256']},'holds':['FULL_SELF_HOSTING','INDEPENDENT_RISCV_EXECUTION','CANONICAL_MCIR_CEIR','LIVE_UGK','GCC_LLVM_SOURCE_BUILD','INDEPENDENT_CCP','PUBLICATION_LICENSE']};dump(out/'summary.json',summary);return summary
