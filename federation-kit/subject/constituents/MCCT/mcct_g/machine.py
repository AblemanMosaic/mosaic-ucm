"""Separate, closed instruction decoder/interpreter. Consumes bytes, not emitter metadata.
No loads/stores, system calls, external jumps, or privileged instructions supported.
"""
import struct,hashlib

def sx(x,b):return (x^(1<<(b-1)))-(1<<(b-1))

def decode(w,xlen,m):
    op=w&127;rd=(w//128)%32;f=(w//4096)%8;rs=(w//32768)%32;rt=(w//1048576)%32;h=w>>25
    if op==51:
        if h==0 and f in (0,1,4,5,6,7):return ({0:'add',1:'sll',4:'xor',5:'srl',6:'or',7:'and'}[f],[rd,rs,rt])
        if h==32 and f==0:return ('sub',[rd,rs,rt])
        if h==1 and m and f in (0,5,7):return ({0:'mul',5:'divu',7:'remu'}[f],[rd,rs,rt])
    if op==19:
        k=w>>20
        if f in (0,4,7):return ({0:'addi',4:'xori',7:'andi'}[f],[rd,rs,sx(k,12)])
        if f in (1,5) and k<xlen:return ('slli' if f==1 else 'srli',[rd,rs,k])
    if op==55:return ('lui',[rd,w>>12])
    if op==99 and f in (0,1,6,7):
        k=((w>>31)&1)*4096+((w>>7)&1)*2048+((w>>25)&63)*32+((w>>8)&15)*2
        return ({0:'beq',1:'bne',6:'bltu',7:'bgeu'}[f],[rs,rt,sx(k,13)])
    if op==103 and f==0 and rd==0 and rs==1 and w>>20==0:return ('jalr',[0,1,0])
    raise ValueError(f'UNSUPPORTED_WORD {w:08x}')

def instructions(code,xlen,m):
    if not code or len(code)%4 or len(code)>4096:raise ValueError('CODE_SHAPE')
    out=[]
    for pc in range(0,len(code),4):
        op,a=decode(int.from_bytes(code[pc:pc+4],'little'),xlen,m)
        if op in ('beq','bne','bltu','bgeu') and (pc+a[2] not in range(0,len(code),4)):raise ValueError('BRANCH_TARGET')
        if op not in ('beq','bne','bltu','bgeu','jalr') and a[0] not in [5,6,7,*range(10,18),28,29,30,31]:raise ValueError('REGISTER_CLOBBER')
        out.append({'offset':pc,'op':op,'args':a})
    return out

def execute(code,xlen,m,values,seed=0):
    if len(values)>2 or any(type(v)!=int or not 0<=v<2**32 for v in values):raise ValueError('INPUT_RANGE')
    rows=instructions(code,xlen,m);mask=(1<<xlen)-1;retaddr=0x100000;reg=[(0x9e3779b9*(i+1)+seed*0x123456789)&mask for i in range(32)];reg[0]=0;reg[1]=retaddr;reg[2]=0x400000
    for i,v in enumerate(values):reg[10+i]=(sx(v,32)&mask)
    before=reg.copy();pc=0;steps=0;trace=hashlib.sha256()
    while steps<40000:
        if pc%4 or not 0<=pc<len(code):raise ValueError('PC_OUTSIDE')
        r=rows[pc//4];op=r['op'];a=r['args'];steps+=1;trace.update(struct.pack('<I',pc));nextpc=pc+4
        if op=='jalr':
            if reg[1]!=retaddr:raise ValueError('RETURN_ADDRESS')
            if any(reg[i]!=before[i] for i in [1,2,3,4,8,9,*range(18,28)]):raise ValueError('CALLEE_SAVE')
            result=reg[10] if xlen==64 else reg[10]|(reg[11]<<32)
            if result in ((1<<64)-1,(1<<64)-2):out={'status':'UNDEFINED','reason':'SHIFT_RANGE' if result==(1<<64)-1 else 'DIVISION_BY_ZERO'}
            elif result<2**32:out={'status':'DEFINED','value':result}
            else:raise ValueError('RESULT_ABI')
            return {'outcome':out,'steps':steps,'pc_trace_sha256':trace.hexdigest(),'return_u64':result,'preserved_registers':True}
        if op in ('beq','bne','bltu','bgeu'):
            x,y=reg[a[0]],reg[a[1]];cond={'beq':x==y,'bne':x!=y,'bltu':x<y,'bgeu':x>=y}[op]
            if cond:nextpc=pc+a[2]
        else:
            d=a[0]
            if op=='lui':v=sx(a[1]<<12,32)
            elif op in ('addi','andi','xori','slli','srli'):
                x=reg[a[1]];k=a[2]
                if op=='addi':v=x+k
                elif op=='andi':v=x&k
                elif op=='xori':v=x^k
                elif op=='slli':v=x<<k
                else:v=x>>k
            else:
                x,y=reg[a[1]],reg[a[2]]
                if op=='add':v=x+y
                elif op=='sub':v=x-y
                elif op=='xor':v=x^y
                elif op=='or':v=x|y
                elif op=='and':v=x&y
                elif op=='sll':v=x<<(y&(xlen-1))
                elif op=='srl':v=x>>(y&(xlen-1))
                elif op=='mul':v=x*y
                elif op=='divu':v=x//y if y else mask
                elif op=='remu':v=x%y if y else x
                else:raise ValueError('OP')
            if d:reg[d]=v&mask
        reg[0]=0;pc=nextpc
    raise ValueError('STEP_BUDGET')
