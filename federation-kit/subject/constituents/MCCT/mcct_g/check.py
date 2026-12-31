"""External tools are witnesses only, never part of direct lowering."""
import re,subprocess,hashlib,shutil,json,os
from pathlib import Path
from .lower import PROFILES,require
from .machine import instructions

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def digest(b):return hashlib.sha256(b).hexdigest()
def dump(p,x):Path(p).write_text(json.dumps(x,sort_keys=True,indent=2,allow_nan=False)+'\n')
def run(argv,cwd,log,timeout=90):
    argv=list(map(str,argv));r=subprocess.run(argv,cwd=cwd,capture_output=True,timeout=timeout,env={**os.environ,'LC_ALL':'C','PYTHONDONTWRITEBYTECODE':'1'});p=Path(log);p.with_suffix('.stdout').write_bytes(r.stdout);p.with_suffix('.stderr').write_bytes(r.stderr);dump(p.with_suffix('.json'),{'argv':argv,'exit':r.returncode,'stdout_sha256':sha(p.with_suffix('.stdout')),'stderr_sha256':sha(p.with_suffix('.stderr'))});r.check_returncode();return r.stdout

def assembly(functions):
    lines=['.text','.option norvc','.option norelax']
    for i,(name,code,plan) in enumerate(functions):
        lines+=['.globl '+name,'.type '+name+', @function',name+':']
        for r in plan:
            pc,op,a=r['offset'],r['op'],r['args'];lines.append(f'.L{i}_{pc}:')
            if op in ('beq','bne','bltu','bgeu'):s=f'x{a[0]}, x{a[1]}, {a[2]}'
            elif op=='lui':s=f'x{a[0]}, {a[1]}'
            elif op=='jalr':s=f'x{a[0]}, {a[2]}(x{a[1]})'
            elif op in ('addi','xori','andi','slli','srli'):s=f'x{a[0]}, x{a[1]}, {a[2]}'
            else:s=', '.join('x'+str(v) for v in a)
            lines.append(f'  {op} {s}')
        lines.append(f'.size {name}, .-{name}')
    return '\n'.join(lines)+'\n'

def identity(out):
    tools={}
    for name in ('readelf','llvm-objdump','clang','ld.lld'):
        path=Path(shutil.which(name) or '').absolute();require(path.is_file(),'MISSING_WITNESS_'+name);v=run([path,'--version'],out,out/('tool-'+name)).decode().splitlines()[0];tools[name]={'path':str(path),'sha256':sha(path),'version':v}
    dump(out/'tools.json',tools);return tools

def observe(d,profile,functions,tools):
    from mcct_c.elf import inspect
    from mcct_c.observe import parse_symbols
    x,m,march,abi=PROFILES[profile];wanted={n for n,c,p in functions};readelf=tools['readelf']['path'];objdump=tools['llvm-objdump']['path'];clang=tools['clang']['path'];lld=tools['ld.lld']['path']
    arch=f'rv{x}i2p1'+('_m2p0' if m else '');attrs=run([readelf,'-A','kernels.o'],d,d/'attributes').decode();require('Tag_RISCV_arch: "'+arch+'"' in attrs and '16-bytes' in attrs,'ISA_ATTRIBUTES')
    sy,und=parse_symbols(run([readelf,'-sW','kernels.o'],d,d/'symbols').decode());require(set(sy)==wanted and not und,'SYMBOL_CLOSURE');reg=inspect(d/'kernels.o',sy);require(reg['elf_class']==x and reg['e_machine']==243 and reg['e_flags']==0,'ELF_PROFILE');raw=(d/'kernels.o').read_bytes();expected={}
    for name,code,plan in functions:
        r=reg['regions'][name];require(r['size_bytes']==len(code) and raw[r['file_offset']:r['file_offset']+len(code)]==code and not r['section_relocation_tables'],'REGION_BYTES');expected.update({r['section_offset']+p['offset']:(int.from_bytes(code[p['offset']:p['offset']+4],'little'),p['op']) for p in plan})
    text=run([objdump,'-d','--mattr='+('+m' if m else '-m'),'-M','no-aliases,numeric','kernels.o'],d,d/'disassembly').decode();obs={}
    for l in text.splitlines():
        mt=re.match(r'\s*([0-9a-f]+):\s+([0-9a-f]{8})\s+([a-z][a-z0-9.]+)\b',l)
        if mt:obs[int(mt[1],16)]=(int(mt[2],16),mt[3])
    require(obs==expected,'EXTERNAL_DECODE_DIVERGENCE');dump(d/'regions.json',reg)
    (d/'witness.s').write_text(assembly(functions));run([clang,f'--target=riscv{x}-unknown-elf',f'-march={march}',f'-mabi={abi}','-c','witness.s','-o','witness.o'],d,d/'assemble');s2,u2=parse_symbols(run([readelf,'-sW','witness.o'],d,d/'witness-symbols').decode());require(set(s2)==wanted and not u2,'ASSEMBLER_SYMBOLS');wreg=inspect(d/'witness.o',s2);wraw=(d/'witness.o').read_bytes()
    for name,code,_ in functions:
        r=wreg['regions'][name];require(r['size_bytes']==len(code) and wraw[r['file_offset']:r['file_offset']+len(code)]==code and not r['section_relocation_tables'],'ASSEMBLER_BYTE_DIVERGENCE')
    # Link-only interoperability witness; never executes the resulting object.
    run([lld,'-m',f'elf{x}lriscv','-r','kernels.o','-o','linked.o'],d,d/'link');ls,lu=parse_symbols(run([readelf,'-sW','linked.o'],d,d/'linked-symbols').decode());require(set(ls)==wanted and not lu,'LINK_SYMBOL_CLOSURE');lr=inspect(d/'linked.o',ls);lraw=(d/'linked.o').read_bytes()
    for name,code,_ in functions:
        r=lr['regions'][name];require(lraw[r['file_offset']:r['file_offset']+r['size_bytes']]==code and not r['section_relocation_tables'],'LINK_REGION_DIVERGENCE')
    return {'object_sha256':sha(d/'kernels.o'),'region_count':len(wanted),'decoded_words':len(expected),'assembler_exact_regions':len(wanted),'link_exact_regions':len(wanted),'unresolved_symbols':und,'regions':reg['regions'],'status':'ENCODING_AND_ET_REL_WITNESS_PASS','external_execution':'NOT_RUN'}

def make_operator_harness(d,profile,drows,tools):
    """Optional later QEMU/Linux-user witness; external tools are not lowering."""
    x,m,march,abi=PROFILES[profile];lines=['.text','.option norvc','.option norelax','.globl _start','_start:'];n=0
    def signed32(v):return v if v<2**31 else v-2**32
    for row in drows:
        for c in row['cases']:
            for j,k in enumerate(row['declaration']['graph']['inputs']):lines.append(f'  li a{j}, {signed32(c["inputs"][k])}')
            lines.append('  call '+row['function']);o=c['expected'];v=o['value'] if o['status']=='DEFINED' else ((1<<64)-1 if o['reason']=='SHIFT_RANGE' else (1<<64)-2)
            expected=[v if v<2**63 else v-2**64] if x==64 else [signed32(v&0xffffffff),signed32(v>>32)]
            for j,val in enumerate(expected):lines += [f'  li t0, {val}',f'  beq a{j}, t0, .Lok{n}_{j}','  j .Lfail',f'.Lok{n}_{j}:']
            n+=1
    lines+=['  li a0, 0','  li a7, 93','  ecall','.Lfail:','  li a0, 1','  li a7, 93','  ecall']
    (d/'operator-harness.s').write_text('\n'.join(lines)+'\n');run([tools['clang']['path'],f'--target=riscv{x}-unknown-elf',f'-march={march}',f'-mabi={abi}','-c','operator-harness.s','-o','operator-harness.o'],d,d/'harness-assemble');run([tools['ld.lld']['path'],'-m',f'elf{x}lriscv','-static','-e','_start','operator-harness.o','kernels.o','-o','operator-harness.elf'],d,d/'harness-link');run([tools['readelf']['path'],'-h','-l','-sW','operator-harness.elf'],d,d/'harness-inspect')
    q=shutil.which('qemu-riscv'+str(x));return {'case_count':n,'elf_sha256':sha(d/'operator-harness.elf'),'execution':'HELD_NOT_RUN','qemu_detected':bool(q),'operator_command':f'qemu-riscv{x} operator-harness.elf','scope':'Linux user-mode exit 0 on fixture agreement, exit 1 on mismatch; external execution not established'}
