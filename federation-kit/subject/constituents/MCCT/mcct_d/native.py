"""Concrete u32 specimens for UCM's I64 native core, with explicit scope.
Bitwise ops except NOT and shifts remain held in this adapter; not full UCL-SH.
"""
from .hlir import check_profile
from mcct.model import evaluate,check_inputs,Held
M=2**32;H=2**16
SUPPORTED={'input','const','add','sub','mul','udiv','urem','not'}

def lower_specimen(decl,values,program_id):
    from ucm.native_core import build_native_program
    g=decl['graph'];check_profile(decl['computation'],g);check_inputs(g,values)
    if any(n['op'] not in SUPPORTED for n in g['nodes']):raise Held('NATIVE_OPCODE_ADAPTER_NOT_IMPLEMENTED')
    expected=evaluate(g,values);result=expected['value'] if expected['status']=='DEFINED' else -2
    reg={n['id']:i for i,n in enumerate(g['nodes'])};registers=[0]*len(reg);ins=[];end=[]
    def emit(op,arg=None):
        ins.append({'op':op} if arg is None else {'op':op,'arg':arg});return len(ins)-1
    def load(i):emit('LOAD',i)
    def push(v):emit('PUSH',v)
    def limb(i,high=False):load(i);push(H);emit('DIV' if high else 'MOD')
    for n in g['nodes']:
        op=n['op'];r=reg[n['id']]
        if op=='input':registers[r]=values[n['name']];continue
        if op=='const':registers[r]=n['value'];continue
        a=reg[n['args'][0]];b=reg[n['args'][1]] if len(n['args'])==2 else None
        if op=='not':push(M-1);load(a);emit('SUB')
        elif op=='mul':
            limb(a);limb(b);emit('MUL');limb(a);limb(b,True);emit('MUL');limb(a,True);limb(b);emit('MUL');emit('ADD');push(H);emit('MOD');push(H);emit('MUL');emit('ADD');push(M);emit('MOD')
        else:
            if op in ('udiv','urem'):
                load(b);push(0);emit('EQ');j=emit('JZ',0);push(-2);end.append(emit('JMP',0));ins[j]['arg']=len(ins)
            load(a);load(b);emit({'add':'ADD','sub':'SUB','udiv':'DIV','urem':'MOD'}[op])
            if op=='sub':push(M);emit('ADD')
            if op in ('add','sub'):push(M);emit('MOD')
        emit('STORE',r)
    load(reg[g['output']]);halt=emit('HALT')
    for j in end:ins[j]['arg']=halt
    return build_native_program(program_id=program_id,registers=registers,max_steps=len(ins),instructions=ins,expected_result_i64=result)
