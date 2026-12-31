"""Native source-to-executable and actual multigeneration bootstrap campaign.
Only locally generated, known fixture artifacts are executed. No historical binaries.
"""
import json,platform,re,shutil,subprocess,sys,struct
from pathlib import Path
from collections import Counter
from mcct_common import ROOT,need,sha,digest,dump,read,env,file_identity
from mcct.model import root
from ..selfhost.model import parse,evaluate
from ..selfhost.native import build
from ..selfhost.campaign import verify_elf,native_run
from ..dependencies import bind
from .fixtures import COMPILER,sources,cases,invalid_sources
from .trace import reference_trace,decode_trace
from .governance import compile_obligations

def putexe(path,data):
    verify_elf(data,data[4096:]);path.write_bytes(data);path.chmod(0o700);return path

def disassemble(tool,code,out):
    b=out/'entry.text.bin';b.write_bytes(code)
    d=subprocess.run([tool,'-D','-b','binary','-m','i386:x86-64','--insn-width=16',str(b)],env=env(),capture_output=True,text=True,check=True).stdout.replace(str(b),'entry.text.bin');(out/'disassembly.txt').write_text(d)
    pos=0;count=0
    for line in d.splitlines():
        m=re.match(r'^\s*([0-9a-f]+):\s+((?:[0-9a-f]{2}\s+)+)(.*)$',line)
        if m:
            bs=bytes.fromhex(m[2]);need(int(m[1],16)==pos and code[pos:pos+len(bs)]==bs and '(bad)' not in m[3] and '.byte' not in m[3],'SH2_EXTERNAL_DECODE');pos+=len(bs);count+=1
    need(pos==len(code),'SH2_DECODE_COVERAGE');return count

def campaign(private,work,out):
    work=Path(work).resolve();out=Path(out).resolve();need(ROOT not in work.parents and ROOT not in out.parents and work!=ROOT and out!=ROOT,'OUTPUT_OUTSIDE_SOURCE');need(sys.platform=='linux' and platform.machine()=='x86_64','NATIVE_HOST');work.mkdir(parents=True,exist_ok=False);out.mkdir(parents=True,exist_ok=False)
    tool=shutil.which('objdump');need(tool,'OBJDUMP_REQUIRED');dump(out/'tools.json',{'objdump':file_identity(tool),'python':file_identity(sys.executable),'host':'linux-x86_64','native_child_PATH':'/nonexistent'})
    boot=out/'bootstrap';boot.mkdir();source=COMPILER.read_bytes();(boot/'compiler.hlir').write_bytes(source);p=parse(source);seed=build(source);need(seed==build(source),'SEED_REPEAT');seedpath=putexe(boot/'stage1.elf',seed['elf']);dump(boot/'stage1-receipt.json',seed['receipt']);stages=[{'generation':1,'producer':'PYTHON_STAGE_ZERO','sha256':sha(seedpath),'bytes':len(seed['elf'])}];paths=[seedpath];native_calls=0
    for i in (2,3,4):
        st,v=native_run(paths[-1],source);native_calls+=1;need(st==0 and v.startswith(b'\x7fELF'),'NATIVE_SELF_COMPILE');path=putexe(boot/f'stage{i}.elf',v);stages.append({'generation':i,'producer':i-1,'sha256':sha(path),'bytes':len(v)});paths.append(path)
    need(stages[0]['sha256']!=stages[1]['sha256'] and len({r['sha256'] for r in stages[1:]})==1,'BOOTSTRAP_FIXED_POINT')
    # Independent typed semantic projection of the actual compiler source.
    t=reference_trace(source);typed=decode_trace(t);(boot/'reference.typed.bin').write_bytes(t)
    for i,path in enumerate(paths,1):
        st,v=native_run(path,b'(inspect '+source+b')');native_calls+=1;need((st,v)==(0,t),'NATIVE_COMPILER_TYPED_TRACE');(boot/f'stage{i}.typed.bin').write_bytes(v)
    alternate=b'; compiler source layout witness\n'+source+b'\n; end\n'
    v=native_run(paths[-1],alternate);w=native_run(paths[-1],b'(inspect '+alternate+b')');native_calls+=2
    need(v==(0,paths[-1].read_bytes()) and w==(0,t),'COMPILER_LAYOUT_IDENTITY')
    decode_count=0
    for i in (1,2):
        d=boot/f'decode-stage{i}';d.mkdir();code=paths[i-1].read_bytes()[4096:];decode_count+=disassemble(tool,code,d)
    (boot/'compiler-ir.json').write_text(json.dumps(p,sort_keys=True,indent=2)+'\n')
    bootmeta={'source_sha256':digest(source),'source_bytes':len(source),'profile':p['ir']['schema'],'functions':len(p['ir']['functions']),'regions':len(p['ir']['regions']),'stage1_arena_bytes':seed['receipt']['arena_bytes'],'stage1_entry_frame_bytes':seed['receipt']['entry_frame_bytes'],'typed_nodes':len(typed),'typed_sha256':digest(t),'typed_bytes':len(t),'stages':stages,'scope':'SINGLE_MODULE_HLIR_ARENA_NATIVE_X86_64','fixed_point':'STAGE2_STAGE3_STAGE4_EQUAL_ENTIRE_ELF','standing':'INFORMATION_ONLY','authority_effect':'NONE'};dump(boot/'bootstrap.json',bootmeta)
    mods={};srcrows=[];dmod=out/'modules';dmod.mkdir()
    for name,raw,group in sources():
        d=dmod/name;d.mkdir();(d/'source.hlir').write_bytes(raw);ref=build(raw);refp=putexe(d/'python-reference.elf',ref['elf']);rp=parse(raw);expected_trace=reference_trace(raw);(d/'reference.typed.bin').write_bytes(expected_trace)
        a=native_run(paths[1],raw);b=native_run(paths[2],raw);native_calls+=2;need(a[0]==b[0]==0 and a[1]==b[1],'SH2_GENERATION_PROGRAM_DRIFT:'+name)
        np=putexe(d/'native.elf',a[1]);np2=putexe(d/'native-next.elf',b[1]);trace1=native_run(paths[1],b'(inspect '+raw+b')');trace2=native_run(paths[2],b'(inspect ; comment normalization\n'+raw+b'\n)');native_calls+=2
        need(trace1==trace2==(0,expected_trace),'SH2_TYPED_TRACE:'+name);(d/'native.typed.bin').write_bytes(trace1[1]);variant=native_run(paths[2],b'; source comment\n'+raw+b'\n; end\n');native_calls+=1;need(variant==a,'SH2_LAYOUT_IDENTITY:'+name)
        count=disassemble(tool,a[1][4096:],d);decode_count+=count
        row={'name':name,'group':group,'source_sha256':digest(raw),'ir_root':rp['ir_root'],'reference_elf_sha256':sha(refp),'native_elf_sha256':sha(np),'native_bytes':len(a[1]),'typed_sha256':digest(expected_trace),'typed_nodes':len(decode_trace(expected_trace)),'external_decode_count':count,'generations_equal':True,'comment_normalized':True,'distinct_from_python_seed':a[1]!=ref['elf']};srcrows.append(row);mods[name]={'raw':raw,'paths':[refp,np,np2],'group':group,'row':row}
    dump(out/'modules.json',srcrows)
    rows=[];counts=Counter();refcounts=Counter()
    for name,case,data,st,expected in cases():
        mod=mods[name];observed=[]
        # The prior SH1 fixture corpus already has independent Python expectations;
        # the fresh workload corpus additionally exercises the semantic evaluator.
        if mod['group']!='inherited':
            q=evaluate(mod['raw'],data);need((q['status'],q['output'])==(st,expected),'REFERENCE_EXPECTATION:'+name+':'+case);refcounts[name]+=1
        for path in mod['paths']:
            r=native_run(path,data);native_calls+=1;need(r==(st,expected),'SH2_EXECUTION:'+name+':'+case);observed.append({'status':r[0],'output_sha256':digest(r[1]),'output_hex':r[1].hex()})
        rows.append({'module':name,'case':case,'input_sha256':digest(data),'input_bytes':len(data),'input_hex':data.hex(),'status':st,'expected_sha256':digest(expected),'expected_hex':expected.hex(),'observations':observed});counts[name]+=1
    dump(out/'observations.json',rows)
    refusal=[];control_dir=out/'refusals';control_dir.mkdir()
    for n,raw in invalid_sources():
        try:parse(raw)
        except (ValueError,UnicodeError,IndexError):pass
        else:raise ValueError('EXPECTED_REFERENCE_REFUSAL:'+n)
        (control_dir/f'{n}.hlir').write_bytes(raw);rs=[native_run(path,raw) for path in paths[1:3]];native_calls+=2;need(rs==[(10,b''),(10,b'')],'SH2_NATIVE_REFUSAL:'+n);refusal.append({'case':n,'source_sha256':digest(raw),'statuses':[r[0] for r in rs],'published_bytes':[len(r[1]) for r in rs]})
    # Exact native compiler input ceiling, using source comments only.
    base=mods['typed_calls']['raw'];padded=base+b'\n;'+b'x'*(65536-len(base)-2);need(len(padded)==65536,'PAD_LENGTH');st,v=native_run(paths[2],padded);native_calls+=1;need(st==0 and digest(v)==mods['typed_calls']['row']['native_elf_sha256'],'NATIVE_SOURCE_LIMIT_EXACT');r=native_run(paths[2],padded+b'x');native_calls+=1;need(r==(2,b''),'NATIVE_SOURCE_LIMIT_OVER');dump(out/'refusals.json',refusal);dump(out/'source-boundary.json',{'exact_bytes':len(padded),'exact_source_sha256':digest(padded),'exact_elf_sha256':digest(v),'over_bytes':65537,'over_status':r[0],'over_output_bytes':len(r[1])})
    deps,pins=bind(private,work/'dependencies',('UCM','JNANA_STAGE_D'));dump(out/'dependency.json',pins)
    subject={'bootstrap':bootmeta,'compiler_functions':{n:root(f) for n,f in p['ir']['functions'].items()},'compiler_regions':{n:root(r) for n,r in p['ir']['regions'].items()},'module_inventory_root':root(srcrows),'observations_root':root(rows),'refusals_root':root(refusal)};g=compile_obligations(subject);dump(out/'governance.json',g)
    from mcct_i.mcrm_bridge import actual_stdout,text
    comparisons=[]
    for name in mods:
        exp=[{'case':r['case'],'status':r['status'],'output_sha256':r['expected_sha256']} for r in rows if r['module']==name]
        obs=[{'case':r['case'],**{k:r['observations'][2][k] for k in ('status','output_sha256')}} for r in rows if r['module']==name]
        w=actual_stdout(exp,text(obs),0,'NATIVE_COMPILER_OUTPUT_EXECUTION_STATUS_AND_HASH_ADAPTER_NOT_RAW_TARGET_STDOUT');need(w['verdict']['mcrm']=='behavior_match','SH2_MCRM');comparisons.append({'module':name,'comparison':w})
    dump(out/'mcrm.json',comparisons)
    summary={'schema':'mosaic.mcct.selfhost.sh2.summary.v1','standing':'INFORMATION_ONLY','authority_effect':'NONE','bootstrap':bootmeta,'modules':len(mods),'fresh_modules':sum(m['group']!='inherited' for m in mods.values()),'typed_projection_matches':len(mods)+1,'module_compiler_generation_comparisons':len(mods),'layout_normalization_comparisons':len(mods)+1,'module_execution_cases':len(rows),'execution_observations':3*len(rows),'success_cases':sum(r['status']==0 for r in rows),'refusal_cases':sum(r['status']!=0 for r in rows),'fresh_reference_evaluations':sum(refcounts.values()),'source_refusal_controls':len(refusal),'source_refusal_native_runs':2*len(refusal),'native_processes':native_calls,'decoded_instruction_records':decode_count,'mcrm_matches':len(comparisons),'requirements':g['requirement_count'],'obligations':len(g['amcas_ir']['obligations']),'parent_amcas_ir_root':g['parent_amcas_ir_root'],'amcas_ir_root':g['amcas_ir']['ir_root'],'obligations_discharged':0,'module_inventory_sha256':sha(out/'modules.json'),'observations_sha256':sha(out/'observations.json'),'refusals_sha256':sha(out/'refusals.json'),'holds':['WHOLE_MCCT_SELF_HOSTING','INDEPENDENT_COMPILER_PROOF','CANONICAL_MCIR_CEIR','NEW_PROFILE_UCL_EXECUTION','LIVE_UGK','MULTI_MODULE_LINK','INDEPENDENT_CCP','PUBLICATION_LICENSE']};dump(out/'summary.json',summary);return summary
