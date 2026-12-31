"""Local binary receiver and independent computational reference.

Not a canonical UCM/MCIR format, general CGRE or UGK implementation. The
program registry and fixture flags are not grants. No executable is run here.
"""
import hashlib
import re
import struct
from pathlib import Path
from mcct_general2 import frontend as f, source_oracle
from mosaic_mcct.substrate1.fixtures import OPS, MIN, MAX, vm_cases, row
from mosaic_mcct.substrate3.fixtures import cases as ss3_cases
from mosaic_mcct.substrate1.api import STATUS
ROOT=Path(__file__).resolve().parents[1]
FIX=ROOT/'fixtures/maturity6r1'
MASK=(1<<64)-1
DOMAIN=b'MCCT-T6R1-OUTV1\0'
VM=b'MCCTVM01'; CO=b'MCCTCO01'
BOUND={'standing':'INFORMATION_ONLY','authority_effect':'NONE','g0':'CLOSED','live_effect_grants':0,'turn4_external_disposition':'HELD','adversarial_campaign':False}
CONFIG={'entry':['coord','main'],'resource_envelope':f.JOURNAL_ENVELOPE,'limits':dict(fuel=1_000_000_000,heap_cells=40000,allocations=128,call_depth=64,loop_limit=524288,input_max=131072)}
CODES={v:k for k,v in STATUS.items()}
CODES['NATIVE_EXPECTED_RESULT_MISMATCH']=9


def need(ok,code):
    if not ok:raise ValueError(code)

def sources():return [(FIX/'i64vm.hlir').read_bytes(),(FIX/'coord.hlir').read_bytes(),(ROOT/'fixtures/maturity3r3/sha256.hlir').read_bytes()]
def make():
    ss=sources();return f.link([f.compile_module(s) for s in ss],CONFIG),source_oracle.check_sources(ss,CONFIG)
def words(*vals):return struct.pack('<'+'Q'*len(vals),*(v&MASK for v in vals))
def signed(x):return x if x<=MAX else x-(1<<64)
def computed(b):return {'status':'COMPUTED','output_hex':b.hex()}
def refuse():return {'status':'REFUSED','reason':'REQUIRE'}

def pack_vm(regs,ins,budget):
    need(type(regs) is list and len(regs)<=256 and all(type(x) is int and MIN<=x<=MAX for x in regs),'REGISTERS')
    need(type(ins) is list and 1<=len(ins)<=4096 and type(budget) is int and 1<=budget<=1000000,'PROGRAM_LIMIT')
    args=[]
    for r in ins:
        need(type(r) is dict and r.get('op') in OPS,'OPCODE');op=r['op'];hasarg=op in ('PUSH','LOAD','STORE','JZ','JMP');need(set(r)==({'op','arg'} if hasarg else {'op'}),'OPERAND_SHAPE');a=r.get('arg',0);need(type(a) is int and MIN<=a<=MAX,'OPERAND_RANGE')
        if op in ('LOAD','STORE'):need(0<=a<len(regs),'REGISTER_INDEX')
        if op in ('JZ','JMP'):need(0<=a<len(ins),'JUMP_TARGET')
        args.extend((OPS.index(op),a))
    need(ins[-1]['op']=='HALT','TERMINAL_HALT')
    return VM+words(len(regs),len(ins),budget,*regs,*args)

def unpack_vm(raw):
    need(len(raw)>=32 and raw[:8]==VM and len(raw)%8==0,'VM_WIRE');nr,ni,b=struct.unpack_from('<3Q',raw,8)
    need(nr<=256 and 1<=ni<=4096 and 1<=b<=1000000 and len(raw)==32+8*nr+16*ni,'VM_LENGTH')
    values=struct.unpack_from('<'+'Q'*(nr+2*ni),raw,32);regs=list(map(signed,values[:nr]));ins=[]
    for o,a in zip(values[nr::2],values[nr+1::2]):
        need(o<len(OPS),'OPCODE');op=OPS[o];arg=op in ('PUSH','LOAD','STORE','JZ','JMP');need(arg or a==0,'OPERAND_SHAPE');ins.append(row(op,signed(a)) if arg else row(op))
    need(pack_vm(regs,ins,b)==raw,'VM_ROUNDTRIP');return regs,ins,b

class VMRefusal(Exception):pass

def execute(regs,ins,budget):
    # Independent Python integers and list VM. Checked operations are not modulo I64.
    regs=list(regs);stack=[];pc=steps=0
    def req(b,n):
        if not b:raise VMRefusal(n)
    def pop():req(bool(stack),3);return stack.pop()
    def checked(x):req(MIN<=x<=MAX,6);return x
    try:
        while True:
            req(0<=pc<len(ins),1);req(steps<budget,2);steps+=1
            r=ins[pc];pc+=1;o=r['op'];a=r.get('arg')
            if o=='PUSH':stack.append(a)
            elif o=='LOAD':stack.append(regs[a])
            elif o=='STORE':regs[a]=pop()
            elif o=='DUP':req(bool(stack),3);stack.append(stack[-1])
            elif o=='DROP':pop()
            elif o=='NOT':v=pop();req(v in (0,1),5);stack.append(1-v)
            elif o=='JMP':pc=a
            elif o=='JZ':v=pop();req(v in (0,1),5);pc=a if v==0 else pc
            elif o=='HALT':req(len(stack)==1,7);return (0,stack[0],steps)
            else:
                y=pop();x=pop()
                if o=='ADD':v=checked(x+y)
                elif o=='SUB':v=checked(x-y)
                elif o=='MUL':v=checked(x*y)
                elif o in ('DIV','MOD'):
                    req(y!=0,8);req(not(x==MIN and y==-1),6);q=abs(x)//abs(y)*(-1 if (x<0)!=(y<0) else 1);v=q if o=='DIV' else x-q*y
                elif o=='EQ':v=int(x==y)
                elif o=='LT':v=int(x<y)
                else:req(x in (0,1) and y in (0,1),5);v=(x&y) if o=='AND' else (x|y)
                stack.append(v)
            req(len(stack)<=1024,4)
    except VMRefusal as e:return (e.args[0],0,0)


def programs(c):
    return ([row('LOAD',0),row('DUP'),row('DROP'),row('HALT')] if c['op']=='DUP_DROP' else [row('LOAD',0),row('PUSH',c['operand']),row(c['op']),row('HALT')]),[row('LOAD',0),row('HALT')]

def pack_co(c):
    from mosaic_mcct.substrate3.pipeline import validate_case
    validate_case(c);need(re.fullmatch(r'[A-Za-z][A-Za-z0-9_]{0,39}',c['id']) is not None,'ID')
    return CO+words(c['value'],OPS.index('DUP' if c['op']=='DUP_DROP' else c['op']),c['operand'],c['max_steps'],c['expected'],int(c['compute']),int(c['publish']),int(c['policy']=='SIZE'))+c['id'].encode('ascii')

def unpack_co(raw):
    need(73<=len(raw)<=112 and raw[:8]==CO,'CO_WIRE');x,o,a,b,e,cp,pp,p=struct.unpack_from('<8Q',raw,8);need(o in (3,4,5,6,13) and cp in (0,1) and pp in (0,1) and p in (0,1),'CO_FLAGS')
    c=dict(id=raw[72:].decode('ascii'),value=signed(x),op='DUP_DROP' if o==13 else OPS[o],operand=signed(a),max_steps=b,expected=signed(e),compute=bool(cp),publish=bool(pp),policy='SIZE' if p else 'WORK');need(pack_co(c)==raw,'CO_ROUNDTRIP');return c

def projection_size(c,ins,i):
    # Construct a structurally faithful UCLN projection using fixed-length digest placeholders.
    name=c['id']+('_baseline' if i==0 else '_candidate');code=''.join(r['op']+('\t'+str(r['arg']) if 'arg' in r else '')+'\n' for r in ins)
    b=f'UCM-NATIVE-CORE\t1\tI64\nPROGRAM\t{name}\nREGISTERS\t1\t{c["value"]}\nMAX_STEPS\t{c["max_steps"]}\nINSTRUCTIONS\t{len(ins)}\nCODE_SHA256\t'+('0'*64)+'\nBEGIN\n'+code+f'END\t{len(ins)}\t'+('0'*64)+'\n';return len(b.encode('ascii'))

def co_reference(c):
    raw=pack_co(c)
    if c['compute']:
        ps=programs(c);b,a=[execute([c['value']],ins,c['max_steps']) for ins in ps];bs,cs=[projection_size(c,ins,i) for i,ins in enumerate(ps)]
    else:b=a=(10,0,0);bs=cs=0
    bc,cc=[r[0] if r[0] else 0 if r[1]==c['expected'] else 9 for r in (b,a)]
    choice=0 if bc else 2 if not cc and (a[2]<b[2] if c['policy']=='WORK' else cs<bs) else 1
    result=words(choice,int(choice!=0 and c['publish']),*b,*a,bs,cs,bc,cc)
    return result+hashlib.sha256(DOMAIN+raw+result).digest()

def reference(raw):
    if len(raw)>CONFIG['limits']['input_max']:return {'status':'INPUT_REFUSED','reason':'INPUT_LIMIT'}
    try:
        if raw[:8]==VM:return computed(words(*execute(*unpack_vm(raw))))
        return computed(co_reference(unpack_co(raw)))
    except (ValueError,UnicodeError,struct.error):return refuse()

def decode_vm(b):
    need(len(b)==24,'VM_OUT');s,v,n=struct.unpack('<3Q',b);need((s==0 and n>0) or (s in STATUS and v==0 and n==0),'VM_OUT_STATUS');return s,signed(v),n

def decode_co(raw,b):
    need(len(b)==128 and hashlib.sha256(DOMAIN+raw+b[:96]).digest()==b[96:],'CO_RESULT_COMMITMENT');a=struct.unpack('<12Q',b[:96]);return {'choice':a[0],'fixture_stage':a[1],'baseline':[a[2],signed(a[3]),a[4]],'candidate':[a[5],signed(a[6]),a[7]],'projection_bytes':list(a[8:10]),'checked_status':list(a[10:12]),'commitment':b[96:].hex(),**BOUND}

def roster():
    for c in vm_cases():
        raw=pack_vm(c['registers'],c['instructions'],c['max_steps']);exp=(CODES[c['expected_refusal']],0,0) if c['expected_refusal'] else (0,c['expected_result_i64'],c['expected_steps']);yield {'id':'vm/'+c['name'],'raw':raw,'expected':computed(words(*exp)),'kind':'vm','case':c,'interpret':c['name'] in ('registers','duplicate_drop','loop_0','loop_2','jmp_forward','jz_invalid_bool','step_limit_short','underflow_add','underflow_ADD','terminal_extra','DIV_0_4','MUL_0_4','MOD_0_5','ADD_0_0','LT_0_10','AND_5_6','NOT_0','not_1')}
    for c in ss3_cases():yield {'id':'co/'+c['id'],'raw':pack_co(c),'expected':computed(co_reference(c)),'kind':'co','case':c,'interpret':True}
    # Ordinary ABI validation, not an adversarial campaign.
    for name,raw in [('empty',b''),('unknown',b'MCCTNO01'),('short-vm',VM),('zero-steps',VM+words(0,1,0,17,0)),('no-halt',VM+words(0,1,1,0,1)),('register-index',VM+words(0,2,2,1,0,17,0)),('jump-index',VM+words(0,2,2,16,2,17,0)),('unused-arg',VM+words(0,1,1,17,1)),('co-empty-id',CO+words(42,3,0,4,42,1,1,0)),('co-bad-flag',CO+words(42,3,0,4,42,2,1,0)+b'abc'),('co-bad-op',CO+words(42,17,0,4,42,1,1,0)+b'abc')]:
        yield {'id':'wire/'+name,'raw':raw,'expected':refuse(),'kind':'wire','case':None,'interpret':True}
