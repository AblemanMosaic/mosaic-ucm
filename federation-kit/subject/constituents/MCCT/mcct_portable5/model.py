"""Bounded ELF/ISA/process model. Decodes actual bytes, never consumes IR or emitter metadata.
Uses historical scalar decoders for shared encodings; added call, byte memory and syscall semantics.
Not a Linux loader, full ISA emulator, or hardware evidence.
"""
import struct,hashlib
from mcct_risc5.model import arm,rv,sx,MASK
from mcct_general3.direct import STOPS

def need(x,m):
    if not x:raise ValueError(m)

def inspect(data,target):
    need(target in ('aarch64','riscv64'),'TARGET');machine={'aarch64':183,'riscv64':243}[target]
    need(data[:16]==b'\x7fELF\x02\x01\x01'+bytes(9) and len(data)>=232,'ELF')
    typ,m,ver,entry,ph,sh,flags,hs,ps,pn,ss,sn,st=struct.unpack_from('<HHIQQQIHHHHHH',data,16)
    need((typ,m,ver,ph,sh,flags,hs,ps,pn,ss,sn,st)==(2,machine,1,64,0,0,64,56,3,0,0,0),'ELF_HEADER')
    rx,rw,stack=[struct.unpack_from('<IIQQQQQQ',data,ph+56*i) for i in range(pn)]
    t,f,o,va,pa,fs,ms,al=rx;need(t==1 and f==5 and o==0 and fs==ms==len(data) and va==pa and va%al==0 and al==65536 and va+232<=entry<va+fs,'RX')
    t,f,o,dv,dp,df,dm,al=rw;need(t==1 and f==6 and o==0 and df==0 and dv==dp and dv%al==0 and al==65536 and 0<dm<64*1024*1024 and dv>=va+fs,'RW')
    need(stack==(0x6474e551,6,0,0,0,0,0,16),'STACK_HEADER');need(entry%4==0,'ENTRY')
    code=data[entry-va:];need(len(code)%4==0,'CODE_ALIGNMENT')
    return code,{'entry':entry,'data_address':dv,'data_bytes':dm,'machine':machine,'code_bytes':len(code),'segments':3}

def decode(target,code):
    isarm=target=='aarch64';out=[]
    for w, in struct.iter_unpack('<I',code):
        if isarm:
            if w&0xfc000000==0x94000000:op,a='call',(sx(w&0x3ffffff,26)*4,)
            elif w&0xfffffc00 in (0x39000000,0x39400000):op,a=('bstore' if w&0xfffffc00==0x39000000 else 'bload'),(w&31,w>>5&31,0)
            elif w==0xd4000001:op,a='syscall',()
            else:op,a=arm(w)
        else:
            opc=w&127;d=w>>7&31;f=w>>12&7;s=w>>15&31;t=w>>20&31
            if w==0x8067:op,a='ret',()
            elif opc==0x17:op,a='auipc',(d,sx(w>>12,20)<<12)
            elif opc==0x67 and f==0:op,a='jalr',(d,s,sx(w>>20,12))
            elif opc==3 and f==4:op,a='bload',(d,s,sx(w>>20,12))
            elif opc==0x23 and f==0:op,a='bstore',(t,s,sx(((w>>25)<<5)|d,12))
            elif w==0x73:op,a='syscall',()
            else:op,a=rv(w)
        if op in ('call','jmp','cond','branch'):need(len(out)*4+a[-1] in range(0,len(code),4),'STATIC_BRANCH')
        out.append((op,a))
    return out

class ProcessModel:
    def __init__(self,target,elf):
        self.target=target;self.code,self.meta=inspect(elf,target);self.ins=decode(target,self.code)
    def run(self,raw,returns,max_steps=2_000_000,chunk=4096):
        need(type(raw) is bytes and returns in ('u64','rec_ru') and max_steps>0 and chunk>0,'REQUEST')
        arm=self.target=='aarch64';ins=self.ins;meta=self.meta;entry=meta['entry'];base=meta['data_address'];top=base+meta['data_bytes'];mem=bytearray(meta['data_bytes']);regs=[0]*32;sp=0;pc=0;flags=None;cursor=0;output=bytearray();reads=writes=0;minsp=top;maxdepth=0;links=[];arg=0 if arm else 10;lr=30 if arm else 1;sysreg=8 if arm else 17;trace=hashlib.sha256()
        def rd(i,spok=False):
            if arm and i==31:return sp if spok else 0
            return 0 if not arm and i==0 else regs[i]
        def wr(i,v,spok=False):
            nonlocal sp,minsp
            v&=MASK
            if arm and i==31:
                if spok:sp=v
            elif not arm and i==0:return
            else:
                regs[i]=v
                if not arm and i==2:sp=v
            if (arm and i==31 and spok) or (not arm and i==2):
                need(base<=sp<=top and sp%16==0,'STACK_ALIGNMENT_OR_RANGE');minsp=min(sp,minsp)
        def region(addr,n):need(base<=addr<=top and 0<=n<=top-addr,'MAPPED_MEMORY');return addr-base
        for step in range(1,max_steps+1):
            need(0<=pc<len(self.code) and pc%4==0,'PC');op,a=ins[pc//4];nxt=pc+4;trace.update(struct.pack('<I',pc))
            if op=='ret':
                nxt=rd(lr)-entry;need(links and links.pop()==nxt,'RETURN_CORRESPONDENCE')
            elif op=='call':wr(lr,entry+nxt);links.append(nxt);nxt=pc+a[0]
            elif op=='jmp':nxt=pc+a[0]
            elif op=='auipc':wr(a[0],entry+pc+a[1])
            elif op=='jalr':
                d,s,k=a;nxt2=((rd(s)+k)&~1)-entry
                if d==lr:links.append(nxt);wr(d,entry+nxt)
                else:need(d==0,'JALR_LINK')
                nxt=nxt2
            elif op=='cmp':x,y=rd(a[0]),rd(a[1]);flags=(x==y,x<y)
            elif op=='cond':need(flags is not None,'FLAGS');eq,lo=flags;nxt=pc+a[1] if (eq,not eq,not lo,lo)[a[0]] else nxt
            elif op=='branch':f,s,t,k=a;x,y=rd(s),rd(t);nxt=pc+k if {0:x==y,1:x!=y,6:x<y,7:x>=y}[f] else nxt
            elif op=='imm':d,s,k=a;wr(d,rd(s,True)+k,True)
            elif op=='shli':d,s,k=a;wr(d,rd(s)<<k)
            elif op in ('movz','movk'):
                d,v,k=a;wr(d,v<<k if op=='movz' else (rd(d)&~(65535<<k))|(v<<k))
            elif op in ('load','store','bload','bstore'):
                d,s,k=a;addr=rd(s,True)+k;n=1 if op.startswith('b') else 8;need(addr%n==0,'MEMORY_ALIGNMENT');i=region(addr,n)
                if op.endswith('load'):wr(d,int.from_bytes(mem[i:i+n],'little'))
                else:mem[i:i+n]=(rd(d)&((1<<(8*n))-1)).to_bytes(n,'little')
            elif op=='syscall':
                nr=rd(sysreg);fd,addr,n=rd(arg),rd(arg+1),rd(arg+2)
                if nr==63:
                    need(fd==0,'READ_FD');region(addr,n);r=min(n,len(raw)-cursor,chunk);i=region(addr,r);mem[i:i+r]=raw[cursor:cursor+r];cursor+=r;wr(arg,r);reads+=1
                elif nr==64:
                    need(fd==1,'WRITE_FD');region(addr,n);r=min(n,chunk);i=region(addr,r);output.extend(mem[i:i+r]);wr(arg,r);writes+=1
                elif nr==93:
                    if fd==0:
                        need(not links and sp==top,'SUCCESS_CALL_STACK');need(len(output)==8 if returns=='u64' else True,'OUTPUT_SHAPE');result={'status':'COMPUTED',**({'value':int.from_bytes(output,'little')} if returns=='u64' else {'output_hex':output.hex()})}
                    else:
                        need(fd in STOPS and not output,'REFUSAL_OUTPUT');s,r=STOPS[fd];result={'status':s,'reason':r}
                    return {'outcome':result,'steps':step,'trace_sha256':trace.hexdigest(),'read_calls':reads,'write_calls':writes,'max_call_nesting':maxdepth,'stack_bytes':top-minsp,'exit_code':fd}
                else:raise ValueError('SYSCALL_OUTSIDE_MODEL:'+str(nr))
            else:
                d,s,t=a;x,y=rd(s),rd(t)
                if op=='add':v=x+y
                elif op=='sub':v=x-y
                elif op=='mul':v=x*y
                elif op=='and':v=x&y
                elif op=='or':v=x|y
                elif op=='xor':v=x^y
                elif op=='sll':v=x<<(y&63)
                elif op=='srl':v=x>>(y&63)
                else:raise ValueError('OP:'+op)
                wr(d,v)
            maxdepth=max(maxdepth,len(links));pc=nxt
        return {'outcome':{'status':'MODEL_HELD','reason':'STEP_LIMIT'},'steps':max_steps,'trace_sha256':trace.hexdigest(),'read_calls':reads,'write_calls':writes,'max_call_nesting':maxdepth,'stack_bytes':top-minsp,'exit_code':None}
