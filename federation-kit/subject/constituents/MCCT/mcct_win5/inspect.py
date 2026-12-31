"""PE/COFF structural receiver, independent of the emitter's layout construction."""
import struct

def need(x,s):
    if not x:raise ValueError(s)
def u16(x,o):return struct.unpack_from('<H',x,o)[0]
def u32(x,o):return struct.unpack_from('<I',x,o)[0]
def u64(x,o):return struct.unpack_from('<Q',x,o)[0]
def string(x,o):
    end=x.find(b'\0',o);need(0<=o<end,'STRING');return x[o:end].decode('ascii')

def read_pe(x):
    need(x[:2]==b'MZ','DOS');p=u32(x,60);need(x[p:p+4]==b'PE\0\0','SIGNATURE');c=p+4;o=c+20
    m,n,ts,sp,sn,os,flags=struct.unpack_from('<HHIIIHH',x,c);need(m==0x8664 and flags&0x2002==0x2002 and os==240 and 0<n<=8 and ts==0,'COFF_HEADER');need(u16(x,o)==0x20b and u32(x,o+16)==0 and u32(x,o+108)==16,'PE32_PLUS_NO_ENTRY');need(u16(x,o+70)&0x100,'NX_COMPAT');sa,fa=struct.unpack_from('<II',x,o+32);need(sa==4096 and fa==512,'ALIGNMENT');image,headers=struct.unpack_from('<II',x,o+56);need(headers%fa==0 and headers<=len(x) and image%sa==0,'IMAGE_BOUND');secs=[]
    for i in range(n):
        h=o+os+40*i;name=x[h:h+8].rstrip(b'\0').decode('ascii');vs,va,rs,rp=struct.unpack_from('<IIII',x,h+8);fl=u32(x,h+36)
        need(rp>=headers and rp%fa==0 and rs%fa==0 and rp+rs<=len(x) and va%sa==0 and va+vs<=image and vs<=rs and vs>0,'SECTION_BOUNDS');need(fl&0xa0000000!=0xa0000000,'WX_SECTION');secs.append((name,va,vs,rp,rs,fl))
    for i,a in enumerate(secs):
        for b in secs[i+1:]:need(a[1]+a[2]<=b[1] or b[1]+b[2]<=a[1],'VIRTUAL_OVERLAP');need(a[3]+a[4]<=b[3] or b[3]+b[4]<=a[3],'RAW_OVERLAP')
    def rva(r,s):
        for name,va,vs,rp,rs,fl in secs:
            if va<=r and r+s<=va+vs:return rp+r-va,fl
        raise ValueError('RVA_BOUND')
    dirs=[struct.unpack_from('<II',x,o+112+8*i) for i in range(16)];need(all(v==(0,0) for i,v in enumerate(dirs) if i not in (0,3)),'UNEXPECTED_DIRECTORY');er,ez=dirs[0];pr,pz=dirs[3];need(ez>=40 and pz==12,'EXPORT_EXCEPTION_DIR');ep,ef=rva(er,ez);pp,pf=rva(pr,pz);need(not (ef|pf)&0xa0000000,'METADATA_PERMISSIONS');_,_,_,_,dn,base,nf,nn,ft,nt,ot=struct.unpack_from('<IIHHIIIIIII',x,ep);need(base==nf==nn==1 and u16(x,rva(ot,2)[0])==0,'EXPORT_COUNT');fr=u32(x,rva(ft,4)[0]);nm=u32(x,rva(nt,4)[0]);need(string(x,rva(nm,10)[0])=='mcct_eval','EXPORT_NAME');start,end,uw=struct.unpack_from('<III',x,pp);need(start==fr and end>start and not er<=fr<er+ez,'FUNCTION_RANGE');off,fl=rva(start,end-start);need(fl&0x20000000 and not fl&0x80000000,'CODE_PERMISSIONS');code=x[off:off+end-start];uo,uf=rva(uw,8);need(not uf&0xa0000000,'UNWIND_PERMISSIONS');un=x[uo:uo+8];need(un[:6]==bytes([1,7,2,0,7,1]),'UNWIND_FORMAT');frame=u16(un,6)*8;need(8<=frame<=4088 and frame%16==8 and code[:3]==b'\x48\x81\xec' and u32(code,3)==frame and code[-8:-5]==b'\x48\x81\xc4' and u32(code,len(code)-5)==frame and code[-1]==0xc3,'UNWIND_PROLOGUE_EPILOGUE');return code,un,{'machine':m,'format':'PE32_PLUS_DLL','export':'mcct_eval','export_rva':fr,'code_bytes':len(code),'unwind_rva':uw,'stack_bytes':frame,'imports':0,'entry':0,'preferred_base':u64(x,o+24),'relocs_stripped':bool(flags&1),'dynamic_base':bool(u16(x,o+70)&0x40),'sections':[{'name':s[0],'rva':s[1],'size':s[2],'flags':s[5]} for s in secs]}

def read_coff(x):
    m,n,ts,sp,sn,op,flags=struct.unpack_from('<HHIIIHH',x,0);need((m,n,ts,sn,op)==(0x8664,3,0,3,0) and sp+sn*18+4<=len(x),'COFF_HEADER');secs={};relocs={}
    for i in range(n):
        nm,_,_,sz,rp,ro,_,nr,_,fl=struct.unpack_from('<8sIIIIIIHHI',x,20+40*i);nm=nm.rstrip(b'\0').decode();need(rp>=140 and rp+sz<=sp and not fl&0xa0000000==0xa0000000,'COFF_SECTION');secs[nm]=x[rp:rp+sz];relocs[nm]=[struct.unpack_from('<IIH',x,ro+10*j) for j in range(nr)]
    need(set(secs)=={'.text','.pdata','.xdata'} and relocs=={'.text':[],'.pdata':[(0,1,3),(4,1,3),(8,2,3)],'.xdata':[]},'COFF_RELOCS');st=sp+sn*18;need(st+u32(x,st)==len(x),'COFF_STRINGS');syms=[]
    for i in range(sn):
        nm,val,sec,ty,storage,aux=struct.unpack_from('<8sIhHBB',x,sp+18*i);name=string(x,st+u32(nm,4)) if nm[:4]==b'\0'*4 else nm.rstrip(b'\0').decode();syms.append((name,val,sec,ty,storage,aux))
    need(syms==[('mcct_eval',0,1,32,2,0),('.text',0,1,0,3,0),('.xdata',0,3,0,3,0)],'COFF_SYMBOLS');need(struct.unpack('<III',secs['.pdata'])==(0,len(secs['.text']),0),'COFF_PDATA');return secs['.text'],secs['.xdata'],{'format':'AMD64_COFF','sections':3,'relocations':3,'symbol':'mcct_eval','code_bytes':len(secs['.text'])}
