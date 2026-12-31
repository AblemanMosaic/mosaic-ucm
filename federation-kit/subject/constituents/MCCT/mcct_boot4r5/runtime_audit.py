"""Passive template provenance/ELF shape and syscall-site observations.
No claim of control-flow verification, runtime safety, sandbox or independent admission.
"""
import collections, hashlib, json, re, struct, subprocess, shutil
from pathlib import Path
from .seed import ROOT

def sha(b):return hashlib.sha256(b).hexdigest()
def need(ok,msg):
    if not ok:raise ValueError(msg)

def layout(l):
    align=lambda x,n:(x+n-1)//n*n
    count=l['allocations']; h=l['heap_cells']; ni=l['input_max']
    offsets=16; lengths=offsets+8*(count+1); heap=lengths+8*(count+1); inp=heap+8*h; out=align(inp+ni+1,8)
    total=align(out+max(8,h),4096)+align(l['call_depth']*128160+4096,4096)
    return dict(used=0,count=8,offsets=offsets,lengths=lengths,heap=heap,input=inp,output=out,total=total,input_plus=ni+1,**{k:l[k] for k in ('fuel','heap_cells','allocations','input_max')})

def templates():return json.loads((ROOT/'fixtures/maturity4r4/runtime-template.json').read_text())

def inspect_elf(b,limits,mode):
    """Independent binary-layout decode and dynamic patch reconstruction."""
    need(b[:16]==b'\x7fELF\x02\x01\x01'+bytes(9),'ELF_ID')
    hdr=struct.unpack_from('<HHIQQQIHHHHHH',b,16)
    need(hdr==(2,62,1,0x401000,64,0,0,64,56,2,0,0,0),'ELF_HEADER')
    ph=[struct.unpack_from('<IIQQQQQQ',b,64+i*56) for i in range(2)]
    need(ph==[(1,5,0,0x400000,0x400000,len(b),len(b),4096),(0x6474e551,6,0,0,0,0,0,16)],'ELF_SEGMENTS')
    need(not any(b[176:4096]),'ELF_HEADER_PADDING')
    t=templates()[mode];raw=bytearray.fromhex(t['template_hex']);values=layout(limits);p=t['entry_reloc'];occupied=set()
    need(raw[p-1]==0xe8 and raw[p:p+4]==bytes(4),'TEMPLATE_ENTRY_SLOT')
    for k,sites in t['patches'].items():
        for j in sites:
            need(0<=j<=len(raw)-4 and not occupied.intersection(range(j,j+4)) and not set(range(p,p+4)).intersection(range(j,j+4)),'PATCH_OVERLAP')
            occupied.update(range(j,j+4));struct.pack_into('<I',raw,j,values[k])
    actual=b[4096:4096+len(raw)];disp=struct.unpack_from('<i',actual,p)[0];entry=p+4+disp
    need(len(raw)<=entry<len(b)-4096,'ENTRY_RELOCATION_RANGE');struct.pack_into('<i',raw,p,disp)
    need(actual==raw,'RUNTIME_BYTES')
    return {'elf_bytes':len(b),'elf_sha256':sha(b),'mode':mode,'runtime_bytes':len(raw),'runtime_sha256':sha(actual),'patched_fields':len(t['patches']),'patch_sites':len(occupied)//4,'entry_code_offset':entry,'load_flags':'RX','stack_flags':'RW','pt_interp':False,'pt_dynamic':False,'reserved_mapping_bytes':values['total']}

def decode_sites(raw,disassembly):
    instructions=[]
    for line in disassembly.splitlines():
        match=re.match(r'^\s*([0-9a-f]+):\s+((?:[0-9a-f]{2}\s+)+)\s*(\S.*)$',line)
        if match:
            off=int(match[1],16);data=bytes.fromhex(match[2]);instructions.append((off,data,match[3].strip()))
    # Validate complete linear coverage of exactly the supplied bytes.
    pos=0
    for off,data,asm in instructions:
        need(off==pos and raw[off:off+len(data)]==data and '(bad)' not in asm and not asm.startswith('.byte'),'DISASSEMBLY_COVERAGE');pos+=len(data)
    need(pos==len(raw),'DISASSEMBLY_LENGTH');sites=[]
    for i,(off,data,asm) in enumerate(instructions):
        if asm=='syscall':
            need(i>0 and instructions[i-1][1][:2]==b'\x48\xb8' and len(instructions[i-1][1])==10,'SYSCALL_SELECTOR')
            n=int.from_bytes(instructions[i-1][1][2:],'little');sites.append({'offset':off,'number':n})
    need(collections.Counter(s['number'] for s in sites)=={9:1,0:1,1:1,60:15},'SYSCALL_ROSTER')
    return {'instruction_count':len(instructions),'sites':sites,'linear_decode_only':True}

def audit_templates(out):
    out=Path(out);out.mkdir();exe=shutil.which('objdump');need(exe,'OBJDUMP_REQUIRED');result={}
    for mode,t in sorted(templates().items()):
        raw=bytes.fromhex(t['template_hex']);p=out/(mode+'.bin');p.write_bytes(raw)
        cmd=[exe,'-D','-w','-b','binary','-m','i386:x86-64','-M','intel',p.name]
        r=subprocess.run(cmd,cwd=out,capture_output=True,timeout=30,check=True);text=r.stdout.decode('ascii');(out/(mode+'.disasm.txt')).write_text(text)
        result[mode]={'bytes':len(raw),'sha256':sha(raw),**decode_sites(raw,text)}
    return result
