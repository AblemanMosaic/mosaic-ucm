"""Ordinary native qualification. Executes only locally emitted known fixture tools.
Independent expected-output implementations use standard parsing/collections,
not the HLIR evaluator. No native execution of the emitted jump fragments.
"""
import struct,subprocess,sys,platform,random,re,shutil
from pathlib import Path
from mcct_common import ROOT,read,dump,sha,digest,need,env,file_identity
from mcct.model import root
from .model import parse,evaluate,sexpr
from .native import build
from ..dependencies import bind
from .governance import compile_obligations
NAMES=('byte_mix','syntax_scan','intern_atoms','resolve_labels','semantic_controls')

def expected_tree(data):
    rows=[]
    def visit(x,parent=0):
        i=len(rows)+1;atom=x.encode('ascii') if isinstance(x,str) else b'';rows.append((2 if isinstance(x,str) else 1,parent,atom))
        if isinstance(x,list):
            for c in x:visit(c,i)
    visit(sexpr(data));return struct.pack('<I',len(rows))+b''.join(struct.pack('<III',k,p,len(a))+a for k,p,a in rows)

def expected_symbols(data):
    n,=struct.unpack_from('<I',data);i=4;ids={};out=[n];kinds=[]
    for _ in range(n):
        k,p,z=struct.unpack_from('<III',data,i);i+=12;a=data[i:i+z];i+=z
        assert k in (1,2) and (p==0 and not kinds and k==1 or 1<=p<=len(kinds) and kinds[p-1]==1)
        kinds.append(k);out.append(0 if k==1 else ids.setdefault(a,len(ids)+1))
    assert i==len(data);out.append(len(ids));return struct.pack('<'+'I'*len(out),*out)

def pack_records(rows):return b''.join(struct.pack('<II',*r) for r in rows)
def expected_labels(rows):
    offsets={};pos=0
    for kind,v in rows:
        if kind==0:
            assert v<256 and v not in offsets;offsets[v]=pos
        else:assert kind in (1,2);pos+=1 if kind==1 else 5
    out=bytearray()
    for kind,v in rows:
        if kind==1:out.append(v)
        elif kind==2:out.extend(b'\xe9'+struct.pack('<i',offsets[v]-len(out)-5))
    return bytes(out)

def inputs():
    # All inherited S-expression source modules plus the new compiler components.
    files=sorted(list((ROOT/'fixtures/hlir2').glob('*.hlir'))+list((ROOT/'fixtures/hlir3').glob('*.hlir'))+list((ROOT/'fixtures/bootstrap').glob('*.hlir'))+list((ROOT/'fixtures/selfhost').glob('*.hlir')))
    for f in files:
        a=f.read_bytes();tree=expected_tree(a)
        yield 'syntax_scan',str(f.relative_to(ROOT)),a,0,tree
        yield 'syntax_scan',str(f.relative_to(ROOT))+':comment',b'; alternate source layout\n\t'+a+b'\n; end\n',0,tree
        yield 'intern_atoms',str(f.relative_to(ROOT)),tree,0,expected_symbols(tree)
    # Lexical tree controls and ordinary syntax cases.
    for i,a in enumerate((b'()',b'(x)',b'(a b (c d) e (f))',b'(a a (a b b))',b'(one_two 0 18446744073709551615)',b'(a; note\n(b c))',b'('*80+b')'*80)):
        t=expected_tree(a);yield 'syntax_scan',f'syntax:{i}',a,0,t;yield 'intern_atoms',f'syntax:{i}',t,0,expected_symbols(t)
    for i,a in enumerate((b'',b'(a',b'(a) (b)',b'abc',b'(001)',b'(ABC)',b'(9x)',b'(a!)')):yield 'syntax_scan',f'normal-refusal:{i}',a,10,b''
    # Ordinary truncated or trailing record stream, no adversarial campaign.
    t=expected_tree(b'(a b)');yield 'intern_atoms','truncated',t[:2],4,b'';yield 'intern_atoms','trailing',t+b'x',10,b''
    rng=random.Random(704060)
    for n in (0,1,2,7,8,9,31,32,63,64,127,128,255,256,511,512):
        a=bytes(rng.randrange(256) for _ in range(n));yield 'byte_mix',f'length:{n}',a,0,bytes((((b+17)&255)^(i&255)) for i,b in enumerate(a))
    yield 'byte_mix','full-range',bytes(range(256))*2,0,bytes((((b+17)&255)^(i&255)) for i,b in enumerate(bytes(range(256))*2))
    yield 'byte_mix','input-limit',b'a'*513,2,b''
    for i,rs in enumerate(([],[(1,0),(1,255)],[(0,0),(2,0)],[(2,1),(1,144),(0,1)],[(0,3),(2,4),(1,144),(0,4),(2,3)])):
        yield 'resolve_labels',f'layout:{i}',pack_records(rs),0,expected_labels(rs)
    for i in range(32):
        n=2+i%8;rs=[]
        for j in range(n):rs.extend([(0,j),(1,rng.randrange(256)),(2,rng.randrange(n))]+[(1,rng.randrange(256)) for _ in range(i%4)])
        yield 'resolve_labels',f'layout:generated:{i}',pack_records(rs),0,expected_labels(rs)
    rs=[(0,0)]+[(2,0)]*1023;yield 'resolve_labels','exact-record-budget',pack_records(rs),0,expected_labels(rs)
    for nm,a in [('missing-label',pack_records([(2,1)])),('duplicate-label',pack_records([(0,0),(0,0)])),('partial-record',b'\x00')]:yield 'resolve_labels',nm,a,10,b''
    for i,status in enumerate((0,4,6,7,8,9,10,11)):yield 'semantic_controls',f'control:{i}',bytes([i]),status,b'\xa5\x40' if not status else b''
    yield 'semantic_controls','empty-input',b'',4,b''

def verify_elf(image,code):
    # Independent of the emitter's ELF constructor. Exact entry, two PHDRs,
    # one RX PT_LOAD, non-executable stack; no dynamic loader/import segment.
    need(image[:7]==b'\x7fELF\x02\x01\x01','SH_ELF_IDENT');h=struct.unpack_from('<HHIQQQIHHHHHH',image,16);need(h[0:3]==(2,62,1) and h[3]==0x401000 and h[4]==64 and h[9]==2,'SH_ELF_HEADER')
    ph=[struct.unpack_from('<IIQQQQQQ',image,64+56*i) for i in range(2)];need(ph[0]==(1,5,0,0x400000,0x400000,len(image),len(image),4096) and ph[1][0:2]==(0x6474e551,6) and image[4096:]==code,'SH_ELF_LOAD');return {'entry':h[3],'load_bytes':ph[0][5],'load_flags':'RX','stack_flags':'RW','dynamic_loader':False}

def native_run(path,data):
    q=subprocess.run([str(path)],input=data,capture_output=True,env={**env(),'PATH':'/nonexistent'},timeout=10)
    need(not q.stderr,'SH_NATIVE_STDERR');return q.returncode,q.stdout

def campaign(private,work,out):
    work=Path(work).resolve();out=Path(out).resolve();need(ROOT not in work.parents and ROOT not in out.parents and work!=ROOT and out!=ROOT,'OUTPUT_OUTSIDE_SOURCE');need(sys.platform=='linux' and platform.machine()=='x86_64','NATIVE_HOST');work.mkdir(parents=True,exist_ok=False);out.mkdir(parents=True,exist_ok=False)
    mods={};subject=[];tool=shutil.which('objdump');need(tool,'OBJDUMP_REQUIRED');tools={'objdump':file_identity(tool),'python':file_identity(sys.executable),'host':'linux-x86_64'};dump(out/'tools.json',tools)
    for n in NAMES:
        raw=(ROOT/'fixtures/selfhost'/f'{n}.hlir').read_bytes();p=parse(raw);b=build(raw);need(b==build(raw),'SH_DETERMINISTIC_EMIT');d=out/n;d.mkdir();exe=d/'entry.elf';exe.write_bytes(b['elf']);exe.chmod(0o700);(d/'entry.text.bin').write_bytes(b['code']);dump(d/'receipt.json',b['receipt']);dump(d/'ir.json',p);dump(d/'elf-check.json',verify_elf(b['elf'],b['code']))
        dis=subprocess.run([tool,'-D','-b','binary','-m','i386:x86-64','--insn-width=16',str(d/'entry.text.bin')],capture_output=True,text=True,env=env(),check=True).stdout
        # Remove only the pathname header, preserve decoded offsets and words.
        dis=dis.replace(str(d/'entry.text.bin'),'entry.text.bin');(d/'disassembly.txt').write_text(dis)
        dec=[];offset=0
        for line in dis.splitlines():
            m=re.match(r'^\s*([0-9a-f]+):\s+((?:[0-9a-f]{2}\s+)+)(.*)$',line)
            if m:
                bs=bytes.fromhex(m[2]);need(int(m[1],16)==offset and '(bad)' not in m[3] and '.byte' not in m[3],'SH_EXTERNAL_DECODE');dec.append(bs);offset+=len(bs)
        need(b''.join(dec)==b['code'],'SH_DECODE_COVERAGE');mods[n]={'raw':raw,'path':exe,'receipt':b['receipt'],'decode_count':len(dec)}
        subject.append({'module':n,'ir_root':p['ir_root'],'source_sha256':p['source_sha256'],'elf_sha256':b['receipt']['elf_sha256'],'regions':p['ir']['regions'],'functions':{n:root(f) for n,f in p['ir']['functions'].items()}})
    rows=[];counts={n:{'cases':0,'ok':0,'refused':0,'reference_fuel':0} for n in NAMES}
    for n,case,data,status,expected in inputs():
        q=evaluate(mods[n]['raw'],data);need((q['status'],q['output'])==(status,expected),'SH_REFERENCE_EXPECTATION:'+n+':'+case);actual=native_run(mods[n]['path'],data);need(actual==(status,expected),'SH_NATIVE_EXPECTATION:'+n+':'+case)
        rows.append({'module':n,'case':case,'input_hex':data.hex(),'input_sha256':digest(data),'status':status,'output_hex':actual[1].hex(),'output_sha256':digest(actual[1]),'reference_fuel_used':q['fuel_used'],'native_elf_sha256':mods[n]['receipt']['elf_sha256']});c=counts[n];c['cases']+=1;c['ok']+=status==0;c['refused']+=status!=0;c['reference_fuel']+=q['fuel_used']
    dump(out/'observations.json',rows)
    # Direct executable-to-executable handoff, without Python preprocessing of the stream.
    handoffs=[]
    for f in sorted((ROOT/'fixtures/selfhost').glob('*.hlir')):
        data=f.read_bytes();q1=native_run(mods['syntax_scan']['path'],data);q2=native_run(mods['intern_atoms']['path'],q1[1]);need(q1==(0,expected_tree(data)) and q2==(0,expected_symbols(q1[1])),'SH_HANDOFF');handoffs.append({'source':f.name,'source_sha256':digest(data),'tree_sha256':digest(q1[1]),'symbols_sha256':digest(q2[1]),'nodes':struct.unpack_from('<I',q1[1])[0],'distinct_symbols':struct.unpack_from('<I',q2[1],len(q2[1])-4)[0]})
    dump(out/'handoffs.json',handoffs);deps,pins=bind(private,work/'dependencies',('UCM','JNANA_STAGE_D'));dump(out/'dependency.json',pins);g=compile_obligations(subject);dump(out/'governance.json',g)
    from mcct_i.mcrm_bridge import actual_stdout,text
    comparisons=[]
    for n in NAMES:
        expected=[{'case':c,'status':s,'output_sha256':digest(b)} for m,c,a,s,b in inputs() if m==n]
        observed=[{k:r[k] for k in ('case','status','output_sha256')} for r in rows if r['module']==n]
        w=actual_stdout(expected,text(observed),0,'NATIVE_ELF_BINARY_STDOUT_AND_EXIT_ADAPTER_TRANSCRIPT_NOT_RAW_TARGET_STDOUT');need(w['verdict']['mcrm']=='behavior_match','SH_MCRM');comparisons.append(w)
    dump(out/'mcrm.json',comparisons)
    summary={'schema':'mosaic.mcct.selfhost.sh1.summary.v1','standing':'INFORMATION_ONLY','authority_effect':'NONE','modules':[{**counts[n],'name':n,'code_bytes':mods[n]['receipt']['code_bytes'],'elf_sha256':mods[n]['receipt']['elf_sha256'],'arena_bytes':mods[n]['receipt']['arena_bytes'],'externally_decoded_instructions':mods[n]['decode_count']} for n in NAMES],'cases':len(rows),'successes':sum(r['status']==0 for r in rows),'refusals':sum(r['status']!=0 for r in rows),'native_processes':len(rows)+2*len(handoffs),'handoffs':handoffs,'observations_sha256':sha(out/'observations.json'),'mcrm_matches':len(comparisons),'requirements':g['requirement_count'],'obligations':len(g['amcas_ir']['obligations']),'parent_amcas_ir_root':g['parent_amcas_ir_root'],'amcas_ir_root':g['amcas_ir']['ir_root'],'obligations_discharged':0,'holds':['FULL_SELF_HOSTING','NATIVE_TYPECHECKER','NATIVE_GENERAL_LOWERING','CANONICAL_MCIR_CEIR','NEW_PROFILE_UCL_EXECUTION','LIVE_UGK','MULTI_MODULE_LINK','INDEPENDENT_CCP','PUBLICATION_LICENSE']};dump(out/'summary.json',summary);return summary
