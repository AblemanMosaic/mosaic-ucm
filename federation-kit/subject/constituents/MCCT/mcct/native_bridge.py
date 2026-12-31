"""Narrow concrete specimen adapter into the real UCM Native Core I64 profile.
No claim to general UCL-SH, Tessera preservation, canonical CEIR or compiler correctness.
"""
from .model import validate,check_inputs,root,evaluate,need,Held
from .oracle import bit_eval

def lower_specimen(g,values,program_id):
    validate(g);check_inputs(g,values)
    if g['width']>30:raise Held('I64_INTERMEDIATE_RANGE_UNESTABLISHED')
    if any(n['op'] not in {'input','const','add','sub','mul','udiv','urem'} for n in g['nodes']):raise Held('NATIVE_OPCODE_CORRESPONDENCE_UNESTABLISHED')
    out=evaluate(g,values)
    if out['status']!='DEFINED':raise Held('UNDEFINED_SPECIMEN')
    from ucm.native_core import build_native_program
    # 0 <= node value < modulus. At most (2^30-1)^2 < 2^60, or
    # sub + modulus in [1, 2*modulus-1]; no negative MOD operands.
    mod=2**g['width'];ins=[];reg={n['id']:i for i,n in enumerate(g['nodes'])};vals=[0]*len(reg)
    def emit(op,arg=None):ins.append({'op':op} if arg is None else {'op':op,'arg':arg})
    for n in g['nodes']:
        op=n['op'];r=reg[n['id']]
        if op=='input':vals[r]=values[n['name']];continue
        if op=='const':vals[r]=n['value'];continue
        a,b=n['args'];emit('LOAD',reg[a]);emit('LOAD',reg[b]);emit({'add':'ADD','sub':'SUB','mul':'MUL','udiv':'DIV','urem':'MOD'}[op])
        if op=='sub':emit('PUSH',mod);emit('ADD')
        if op in ('add','sub','mul'):emit('PUSH',mod);emit('MOD')
        emit('STORE',r)
    emit('LOAD',reg[g['output']]);emit('HALT')
    program=build_native_program(program_id=program_id,registers=vals,max_steps=len(ins),instructions=ins,expected_result_i64=bit_eval(g,values))
    return {'source_root':root(g),'inputs_root':root(values),'inputs':values,'expected':out,'range_argument':'All nodes are nonnegative < 2^w; w<=30; products <2^60; subtraction adjusted before MOD; division defined for this specimen. No bitwise substitution for UCM Boolean AND/OR.','program':program,'standing':'INFORMATION_ONLY','authority_effect':'NONE','nonclaims':['NOT_GENERAL_LOWERING_PROOF','NO_CEIR_ADMISSION','NO_ISA_CORRESPONDENCE']}
