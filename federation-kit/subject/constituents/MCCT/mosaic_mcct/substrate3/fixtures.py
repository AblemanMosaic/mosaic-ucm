"""Closed, ordinary fixture domain; no arbitrary user code or live effects."""
from ..substrate1.fixtures import MIN,MAX

def cases():
    def mk(id,x,op,arg,steps=4,expected=None,compute=True,publish=True,policy='WORK'):
        return dict(id=id,value=x,op=op,operand=arg,max_steps=steps,expected=x if expected is None else expected,compute=compute,publish=publish,policy=policy)
    for op,k in [('ADD',0),('SUB',0),('MUL',1),('DIV',1)]:
        for i,x in enumerate((MIN,MIN+1,-7,0,1,42,MAX)):
            yield mk(f'{op.lower()}_{i}',x,op,k,policy='SIZE' if i%2 else 'WORK')
    for i,x in enumerate((-5,0,1,MAX)):
        yield mk(f'dup_{i}',x,'DUP_DROP',0)
    # Deliberately proposed deletion of a non-neutral operation, under a correct
    # baseline expectation. Candidate must be rejected, not optimized on cost.
    yield mk('nonneutral_add',41,'ADD',1,expected=42)
    yield mk('nonneutral_sub',43,'SUB',1,expected=42)
    yield mk('nonneutral_mul',21,'MUL',2,expected=42)
    yield mk('nonneutral_div',84,'DIV',2,expected=42)
    # A cheaper candidate cannot launder the baseline refusal into success.
    yield mk('baseline_step_refusal',42,'ADD',0,steps=2)
    yield mk('baseline_overflow',MAX,'ADD',1)
    yield mk('baseline_divzero',42,'DIV',0)
    yield mk('wrong_expectation',42,'ADD',0,expected=43)
    yield mk('compute_denied',42,'ADD',0,compute=False)
    yield mk('publication_denied',42,'ADD',0,publish=False)
    yield mk('both_denied',42,'ADD',0,compute=False,publish=False)
