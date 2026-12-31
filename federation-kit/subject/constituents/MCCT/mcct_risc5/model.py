"""Local instruction-byte models for AArch64 and RV64IM subsets.
No import of the emitter, no use of its assembly or source plan. Not an ISA emulator
or a proof of physical target behavior. Bounded memory and control checks.
"""
import hashlib,struct
MASK=(1<<64)-1; SENTINEL=0xdeadbeefcafebabe
INPUT=0x100000; OUTPUT=0x200000; STACK=0x400000

def need(ok,msg):
    if not ok:raise ValueError(msg)

def sx(x,n):return x-(1<<n) if x&(1<<(n-1)) else x

def arm(w):
    d=w&31;s=w>>5&31;t=w>>16&31
    if w==0xd65f03c0:return 'ret',()
    if w&0xfc000000==0x14000000:return 'jmp',(sx(w&0x3ffffff,26)*4,)
    if w&0xff000010==0x54000000:
        c=w&15;need(c in (0,1,2,3),'ARM_CONDITION');return 'cond',(c,sx(w>>5&0x7ffff,19)*4)
    k=w&0xffc00000
    if k in (0x91000000,0xd1000000):return 'imm',(d,s,((w>>10)&4095)*(-1 if k==0xd1000000 else 1))
    if k in (0xf9400000,0xf9000000):return ('load' if k==0xf9400000 else 'store'),(d,s,8*(w>>10&4095))
    k=w&0xff800000
    if k in (0xd2800000,0xf2800000):return ('movz' if k==0xd2800000 else 'movk'),(d,w>>5&65535,16*(w>>21&3))
    if w&0xffe0fc1f==0xeb00001f:return 'cmp',(s,t)
    k=w&0xffe0fc00;ops={0x8b000000:'add',0xcb000000:'sub',0x9b007c00:'mul',0x8a000000:'and',0xaa000000:'or',0xca000000:'xor',0x9ac02000:'sll',0x9ac02400:'srl'}
    need(k in ops,'ARM_UNKNOWN:'+hex(w));return ops[k],(d,s,t)

def rv(w):
    opc=w&127;d=w>>7&31;f=w>>12&7;s=w>>15&31;t=w>>20&31;f7=w>>25;imm=sx(w>>20,12)
    if w==0x8067:return 'ret',()
    if opc==0x6f and d==0:
        k=((w>>31)<<20)|((w>>21&1023)<<1)|((w>>20&1)<<11)|(w&0xff000);return 'jmp',(sx(k,21),)
    if opc==0x63 and f in (0,1,6,7):
        k=((w>>31)<<12)|((w>>25&63)<<5)|((w>>8&15)<<1)|((w>>7&1)<<11);return 'branch',(f,s,t,sx(k,13))
    if opc==0x13 and f==0:return 'imm',(d,s,imm)
    if opc==0x13 and f==1 and w>>26==0:return 'shli',(d,s,w>>20&63)
    if opc==3 and f==3:return 'load',(d,s,imm)
    if opc==0x23 and f==3:return 'store',(t,s,sx((f7<<5)|d,12))
    ops={(0,0):'add',(0,32):'sub',(0,1):'mul',(7,0):'and',(6,0):'or',(4,0):'xor',(1,0):'sll',(5,0):'srl'}
    need(opc==0x33 and (f,f7) in ops,'RV_UNKNOWN:'+hex(w));return ops[(f,f7)],(d,s,t)

def decode(target,code):
    need(target in ('aarch64','riscv64') and 0<len(code)<65536 and len(code)%4==0,'CODE')
    ins=[(arm if target=='aarch64' else rv)(w) for (w,) in struct.iter_unpack('<I',code)]
    for i,(op,a) in enumerate(ins):
        if op in ('jmp','cond','branch'):need(i*4+a[-1] in range(0,len(code),4),'BRANCH_TARGET')
    return ins

def run(target,code,frame,case):
    ins=decode(target,code);isarm=target=='aarch64';need(16<=frame<=2032 and frame%16==0,'FRAME')
    regs=[(0xaabbccddeeff0011^i)&MASK for i in range(32)];sp=STACK
    arg,count,out=(0,1,2) if isarm else (10,11,12);zr=31 if isarm else 0
    if not isarm:regs[0]=0;regs[2]=sp
    args=case['args']+[0]*(4-len(case['args']));nulls=case['nulls'];regs[arg]=0 if nulls&1 else INPUT;regs[count]=case['count'];regs[out]=0 if nulls&2 else OUTPUT
    before=regs[:];mem={INPUT+8*i:v for i,v in enumerate(args)};mem[OUTPUT]=SENTINEL;writes=[];reads=0;stores=0;minsp=sp;pc=0;flags=None;trace=hashlib.sha256()
    def rd(i,spok=False):
        if isarm and i==31:return sp if spok else 0
        return 0 if not isarm and i==0 else regs[i]
    def wr(i,v,spok=False):
        nonlocal sp
        v&=MASK
        if isarm and i==31:
            if spok:sp=v
        elif not isarm and i==0:return
        else:
            regs[i]=v
            if not isarm and i==2:sp=v
    def valid_stack(a):return STACK-frame<=a<STACK and a%8==0
    for step in range(1,1000001):
        need(pc in range(0,len(code),4),'PC');trace.update(struct.pack('<I',pc));op,a=ins[pc//4];nxt=pc+4
        if op=='ret':
            preserved=([18]+list(range(19,31))) if isarm else [1,3,4,8,9,*range(18,28)]
            need(sp==STACK and all(regs[i]==before[i] for i in preserved),'CALLEE_SAVE');status=rd(arg);need(status in range(5),'STATUS');need(writes==([] if status else [OUTPUT]),'OUTPUT_PUBLICATION');need(minsp==STACK-frame,'FRAME_REALIZATION')
            return {'status':status,'output':mem[OUTPUT],'register_mask':0,'guards_intact':True,'steps':step,'trace_sha256':trace.hexdigest(),'stack_bytes':STACK-minsp,'reads':reads,'writes':stores,'output_writes':len(writes)}
        if op=='jmp':nxt=pc+a[0]
        elif op=='cmp':flags=(rd(a[0])==rd(a[1]),rd(a[0])<rd(a[1]))
        elif op=='cond':need(flags is not None,'FLAGS');eq,lo=flags;nxt=pc+a[1] if (eq,not eq,not lo,lo)[a[0]] else nxt
        elif op=='branch':f,s,t,k=a;x,y=rd(s),rd(t);nxt=pc+k if {0:x==y,1:x!=y,6:x<y,7:x>=y}[f] else nxt
        elif op=='imm':d,s,k=a;wr(d,rd(s,True)+k,True)
        elif op=='shli':d,s,k=a;wr(d,rd(s)<<k)
        elif op in ('movz','movk'):
            d,v,k=a;wr(d,v<<k if op=='movz' else (rd(d)&~(65535<<k))|(v<<k))
        elif op in ('load','store'):
            d,s,k=a;addr=rd(s,True)+k
            if op=='load':
                need(valid_stack(addr) or (not nulls&1 and INPUT<=addr<INPUT+8*len(case['args']) and addr%8==0),'READ_BOUND');need(addr in mem,'UNINITIALIZED');wr(d,mem[addr]);reads+=1
            else:
                need(valid_stack(addr) or (not nulls&2 and addr==OUTPUT),'WRITE_BOUND');mem[addr]=rd(d);stores+=1
                if addr==OUTPUT:writes.append(addr)
        else:
            d,s,t=a;x,y=rd(s),rd(t);wr(d,{'add':lambda:x+y,'sub':lambda:x-y,'mul':lambda:x*y,'and':lambda:x&y,'or':lambda:x|y,'xor':lambda:x^y,'sll':lambda:x<<(y&63),'srl':lambda:x>>(y&63)}[op]())
        need(STACK-frame<=sp<=STACK and sp%16==0,'STACK');minsp=min(sp,minsp);pc=nxt
    raise ValueError('STEP_BOUND')
