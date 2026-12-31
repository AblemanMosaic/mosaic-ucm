"""Conventional cross-target witness artifacts; no target code execution.
No MCCT target backend or ABI execution qualification is claimed.
"""
import os,struct,subprocess,shutil
from pathlib import Path
from . import lift
from mcct_boot4 import campaign as b
ROOT=Path(__file__).resolve().parents[1];FIX=ROOT/'fixtures/maturity5r1'
TARGETS={'windows-x64':('x86_64-pc-windows-msvc',0x8664),'aarch64':('aarch64-linux-gnu',183),'riscv64':('riscv64-linux-gnu',243)}
# Clang defines __LONG_LONG_MAX__, not necessarily __ULLONG_MAX__. Check value range by conversion.
PRELUDE=b'_Static_assert(__CHAR_BIT__==8 && sizeof(unsigned long long)==8 && (unsigned long long)-1==18446744073709551615ULL,"required ABI");\n'
need=b.need;save=b.save;load=b.load;sha=b.sha

def blob(x):return {'bytes':len(x),'sha256':sha(x)}
def u16(x,o):return struct.unpack_from('<H',x,o)[0]
def u32(x,o):return struct.unpack_from('<I',x,o)[0]
def u64(x,o):return struct.unpack_from('<Q',x,o)[0]
def cstr(x,i):
    j=x.find(b'\0',i);need(0<=i<j,'STRING_BOUND');return x[i:j].decode('ascii')

def elf_object(x,m):
    need(x[:7]==b'\x7fELF\x02\x01\x01' and u16(x,16)==1 and u16(x,18)==m,'ELF64_REL_HEADER')
    so=u64(x,40);es=u16(x,58);n=u16(x,60);need(es==64 and n>0 and so+es*n<=len(x),'ELF_SECTIONS')
    sections=[struct.unpack_from('<IIQQQQIIQQ',x,so+i*es) for i in range(n)]
    found=[]
    for sec in sections:
        if sec[1]!=2:continue
        _,_,_,_,off,size,link,_,_,ent=sec;need(ent==24 and size%ent==0 and off+size<=len(x) and link<n,'ELF_SYMBOL_TABLE');st=sections[link];strings=x[st[4]:st[4]+st[5]]
        for i in range(off,off+size,ent):
            name,info,other,shndx,value,z=struct.unpack_from('<IBBHQQ',x,i)
            if name and cstr(strings,name)=='kernel':
                need(info>>4==1 and info&15==2 and 0<shndx<n and sections[shndx][2]&4 and z>0,'ELF_KERNEL_SYMBOL');found.append({'size':z,'section':shndx})
    need(len(found)==1,'ELF_KERNEL_COUNT');return {'format':'ELF64_REL','machine':m,'kernel':found[0],'flags':u32(x,48)}

def coff_object(x):
    machine,n,ts,sp,sn,op,flags=struct.unpack_from('<HHIIIHH',x,0);need(machine==0x8664 and n>0 and op==0 and sp+18*sn+4<=len(x),'COFF_HEADER')
    i=0;found=[]
    while i<sn:
        off=sp+i*18;name=x[off:off+8].rstrip(b'\0');value,section,typ,storage,aux=struct.unpack_from('<IhHBB',x,off+8)
        if name==b'kernel':
            need(0<section<=n and storage==2 and typ&0x20 and u32(x,20+(section-1)*40+36)&0x20000000,'COFF_KERNEL_SYMBOL');found.append({'section':section,'offset':value})
        i+=aux+1
    need(i==sn and len(found)==1,'COFF_KERNEL_COUNT');return {'format':'COFF_REL','machine':machine,'kernel':found[0],'timestamp':ts}

def pe_dll(x):
    need(x[:2]==b'MZ','PE_DOS');p=u32(x,60);need(x[p:p+4]==b'PE\0\0','PE_SIGNATURE');c=p+4;m,n,ts,_,_,ops,flags=struct.unpack_from('<HHIIIHH',x,c);o=c+20
    need(m==0x8664 and flags&0x2000 and flags&2 and u16(x,o)==0x20b and ops>=240 and u32(x,o+16)==0,'PE_DLL_HEADER');need(u32(x,o+108)>=2,'PE_DATA_DIRECTORIES');erva,esz,irva,isz=struct.unpack_from('<IIII',x,o+112);need(erva and esz and irva==isz==0,'PE_EXPORT_IMPORT_BOUNDARY')
    secs=[]
    for i in range(n):
        a=o+ops+40*i;name=x[a:a+8].rstrip(b'\0').decode('ascii');vs,va,rs,rp=struct.unpack_from('<IIII',x,a+8);need(rp+rs<=len(x),'PE_SECTION_BOUND');secs.append((name,vs,va,rs,rp,u32(x,a+36)))
    def rva(v,size=1):
        for name,vs,va,rs,rp,flags in secs:
            if va<=v and v-va+size<=rs:return rp+v-va,flags
        raise ValueError('PE_RVA')
    pos,_=rva(erva,40);_,_,_,_,_,base,nf,nn,func,names,ord=struct.unpack_from('<IIHHIIIIIII',x,pos);need(nn==nf==1 and u16(x,rva(ord,2)[0])==0,'PE_SINGLE_EXPORT');name=cstr(x,rva(u32(x,rva(names,4)[0]))[0]);frva=u32(x,rva(func,4)[0]);need(name=='kernel' and not erva<=frva<erva+esz and rva(frva)[1]&0x20000000,'PE_KERNEL_EXPORT')
    return {'format':'PE32_PLUS_DLL','machine':m,'entrypoint':0,'imports':0,'export':'kernel','export_rva':frva,'timestamp':ts,'sections':n}

def tool_info():
    r={}
    for n in ('clang','lld-link','llvm-objdump'):
        p=shutil.which(n);need(p,'MISSING_PORTABLE_TOOL:'+n);r[n]={'binary':blob(Path(p).resolve().read_bytes()),'version':subprocess.check_output([p,'--version'],text=True,stderr=subprocess.STDOUT).splitlines()[0]}
    return r

def invoke(cmd,log):
    p=subprocess.run([str(x) for x in cmd],capture_output=True,timeout=30,env={**os.environ,'LC_ALL':'C','SOURCE_DATE_EPOCH':'0'});save(log,{'argv':[str(x) for x in cmd],'returncode':p.returncode,'stdout':p.stdout.decode('utf8','replace'),'stderr':p.stderr.decode('utf8','replace')});need(p.returncode==0,'PORTABLE_BUILD:'+str(cmd[0])+':'+str(log));return p.stdout

def summary(rows):return {'schema':'mcct.lift5.portable-witness.v1','programs':len(rows),'coff_objects':len(rows),'arm64_elf_objects':len(rows),'riscv64_elf_objects':len(rows),'pe_dlls':len(rows),'status':'STRUCTURAL_WITNESS_ONLY','target_executions':0,'mcct_native_portable_targets':'NOT_ESTABLISHED','windows_dll_imports':0,'standing':'INFORMATION_ONLY','authority_effect':'NONE'}

def qualify(d):
    d.mkdir();save(d/'tools.json',tool_info());rows={}
    for n in sorted(load(FIX/'roster.json')):
        p=d/n;p.mkdir();raw=(FIX/(n+'.c')).read_bytes();lift.lift(raw);src=p/'source.c';src.write_bytes(PRELUDE+raw);r={}
        for k,(t,m) in TARGETS.items():
            obj=p/(k+'.o');invoke(['clang','--target='+t,'-std=c11','-pedantic-errors','-Werror','-O2','-ffreestanding','-fno-builtin','-c',src,'-o',obj],p/(k+'.build.json'));x=obj.read_bytes();r[k]={'artifact':blob(x),'structural':coff_object(x) if k=='windows-x64' else elf_object(x,m)}
            (p/(k+'.disassembly.txt')).write_bytes(invoke(['llvm-objdump','-d',obj],p/(k+'.decode.json')))
        dll=p/'kernel.dll';lib=p/'kernel.lib';invoke(['lld-link','/dll','/noentry','/nodefaultlib','/export:kernel','/timestamp:0','/out:'+str(dll),'/implib:'+str(lib),p/'windows-x64.o'],p/'dll.build.json');x=dll.read_bytes();r['dll']={'artifact':blob(x),'structural':pe_dll(x),'import_library':blob(lib.read_bytes())};(p/'dll.headers.txt').write_bytes(invoke(['llvm-objdump','-p',dll],p/'dll.decode.json'));rows[n]=r
    save(d/'artifacts.json',rows);s=summary(rows);save(d/'summary.json',s);return s

def verify(d):
    rows={}
    for n in sorted(load(FIX/'roster.json')):
        p=d/n;need((p/'source.c').read_bytes()==PRELUDE+(FIX/(n+'.c')).read_bytes(),'PORTABLE_SOURCE');r={}
        for k,(_,m) in TARGETS.items():
            x=(p/(k+'.o')).read_bytes();r[k]={'artifact':blob(x),'structural':coff_object(x) if k=='windows-x64' else elf_object(x,m)}
        x=(p/'kernel.dll').read_bytes();r['dll']={'artifact':blob(x),'structural':pe_dll(x),'import_library':blob((p/'kernel.lib').read_bytes())};rows[n]=r
    s=summary(rows);need(rows==load(d/'artifacts.json') and s==load(d/'summary.json'),'PORTABLE_REPLAY');return s
