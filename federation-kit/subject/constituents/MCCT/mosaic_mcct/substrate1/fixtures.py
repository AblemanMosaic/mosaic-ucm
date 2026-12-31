"""Frozen ordinary fixtures with independently calculated signed arithmetic expectations."""
import random,hashlib
MIN=-(1<<63);MAX=(1<<63)-1
OPS='PUSH LOAD STORE ADD SUB MUL DIV MOD EQ LT AND OR NOT DUP DROP JZ JMP HALT'.split()

def raw_hash_cases():
    rng=random.Random(90101)
    yield 'empty',b''
    yield 'abc',b'abc'
    yield 'nist-long',b'abcdbcdecdefdefgefghfghighijhijkijkljklmklmnlmnomnopnopq'
    for n in (1,2,7,8,15,16,31,32,54,55,56,57,63,64,65,119,120,121,127,128,129,255,256,257,511,512,513,1023,1024,4095,4096,8192,32768,65535,65536,131071,131072):
        yield f'length-{n}',rng.randbytes(n)
    yield 'all-bytes',bytes(range(256))
    yield 'nul-block',bytes(64)

def row(op,arg=None):return {'op':op} if arg is None else {'op':op,'arg':arg}
def case(name,ins,result=None,refusal=None,regs=(),steps=None,actual_steps=None):
    return {'name':name,'instructions':ins,'registers':list(regs),'max_steps':steps if steps is not None else len(ins),'expected_result_i64':result if refusal is None else 0,'expected_refusal':refusal,'expected_steps':actual_steps if actual_steps is not None else (len(ins) if refusal is None else None)}

def calc(op,a,b):
    if op=='ADD':v=a+b
    elif op=='SUB':v=a-b
    elif op=='MUL':v=a*b
    elif op in ('DIV','MOD'):
        if not b:return None,'NATIVE_DIVISION_BY_ZERO'
        if a==MIN and b==-1:return None,'NATIVE_I64_OVERFLOW'
        q=(abs(a)//abs(b))*(-1 if (a<0)!=(b<0) else 1);v=q if op=='DIV' else a-q*b
    elif op=='EQ':v=int(a==b)
    elif op=='LT':v=int(a<b)
    elif op in ('AND','OR'):
        if a not in (0,1) or b not in (0,1):return None,'NATIVE_BOOL_REQUIRED'
        v=(a&b) if op=='AND' else (a|b)
    else:raise ValueError(op)
    return (v,None) if MIN<=v<=MAX else (None,'NATIVE_I64_OVERFLOW')

def vm_cases():
    values=[MIN,MIN+1,-4294967296,-2,-1,0,1,2,4294967296,MAX-1,MAX]
    for op in ('ADD','SUB','MUL','DIV','MOD','EQ','LT','AND','OR'):
        for i,a in enumerate(values):
            for j,b in enumerate(values):
                v,r=calc(op,a,b);yield case(f'{op}_{i}_{j}',[row('PUSH',a),row('PUSH',b),row(op),row('HALT')],v,r)
    rng=random.Random(90102)
    for i in range(48):
        op=('ADD','SUB','MUL','DIV','MOD','EQ','LT')[i%7];a=rng.randint(MIN,MAX);b=rng.randint(MIN,MAX);v,r=calc(op,a,b);yield case(f'random_{i}',[row('PUSH',a),row('PUSH',b),row(op),row('HALT')],v,r)
    for a in (0,1,2,-1):yield case(f'not_{a+1}',[row('PUSH',a),row('NOT'),row('HALT')],1-a if a in (0,1) else None,None if a in (0,1) else 'NATIVE_BOOL_REQUIRED')
    yield case('registers',[row('LOAD',0),row('LOAD',255),row('ADD'),row('STORE',1),row('LOAD',1),row('HALT')],-1,regs=[MIN]+[0]*254+[MAX])
    yield case('duplicate_drop',[row('PUSH',8),row('DUP'),row('DROP'),row('HALT')],8)
    for n in (0,1,2,10,100):
        # Loop: decrement a register until zero. LOAD JZ POP uses canonical boolean only.
        ins=[row('LOAD',0),row('PUSH',0),row('EQ'),row('JZ',6),row('LOAD',1),row('JMP',16),row('LOAD',0),row('PUSH',1),row('SUB'),row('STORE',0),row('LOAD',1),row('PUSH',1),row('ADD'),row('STORE',1),row('JMP',0),row('HALT'),row('HALT')]
        yield case(f'loop_{n}',ins,n,regs=[n,0],steps=15*n+7,actual_steps=13*n+7)
    yield case('jmp_forward',[row('JMP',2),row('PUSH',99),row('PUSH',3),row('HALT')],3,actual_steps=3)
    yield case('jz_invalid_bool',[row('PUSH',2),row('JZ',2),row('HALT')],refusal='NATIVE_BOOL_REQUIRED')
    yield case('exact_instruction_limit',[row('PUSH',1)]+[row('NOT')]*4094+[row('HALT')],1)
    yield case('exact_stack_limit',[row('PUSH',1)]*1024+[row('DROP')]*1023+[row('HALT')],1)
    yield case('stack_overflow',[row('PUSH',1)]*1025+[row('HALT')],refusal='NATIVE_STACK_BOUND_EXHAUSTED')
    yield case('step_limit',[row('JMP',0),row('HALT')],refusal='NATIVE_STEP_BOUND_EXHAUSTED',steps=1000000)
    yield case('step_limit_short',[row('PUSH',1),row('HALT')],refusal='NATIVE_STEP_BOUND_EXHAUSTED',steps=1)
    for op in ('DROP','DUP','ADD','NOT','STORE','JZ'):
        args={'STORE':0,'JZ':1};yield case(f'underflow_{op}',[row(op,args.get(op)),row('HALT')],refusal='NATIVE_STACK_UNDERFLOW',regs=[0])
    yield case('terminal_empty',[row('HALT')],refusal='NATIVE_TERMINAL_STACK_INVALID')
    yield case('terminal_extra',[row('PUSH',1),row('PUSH',2),row('HALT')],refusal='NATIVE_TERMINAL_STACK_INVALID')
