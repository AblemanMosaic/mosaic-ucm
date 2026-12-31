"""Known algebraic identity seeds, not discoveries. Instantiate exact local graph specimens."""
from .model import SCHEMA, validate, compare, root, BOUNDARY, Refused
# Tuple expressions are authoring shorthand for the local fixture generator only.
SEEDS=[
 ('carry_add','Addition via XOR and carry',('x','y'),('add',('xor','x','y'),('shl',('and','x','y'),1)),('add','x','y'),'width >= 2; unsigned modular arithmetic'),
 ('add_zero','Additive identity',('x',),('add','x',0),'x','unsigned modular arithmetic'),
 ('sub_self','Self subtraction',('x',),('sub','x','x'),0,'pure input value'),
 ('xor_self','XOR cancellation',('x',),('xor','x','x'),0,'pure input value'),
 ('and_self','AND idempotence',('x',),('and','x','x'),'x','pure input value'),
 ('or_self','OR idempotence',('x',),('or','x','x'),'x','pure input value'),
 ('double_not','Involution of complement',('x',),('not',('not','x')),'x','bitwise complement'),
 ('mul_two','Doubling via shift',('x',),('mul','x',2),('shl','x',1),'width >= 2; shift in range'),
 ('demorgan','De Morgan law',('x','y'),('not',('and','x','y')),('or',('not','x'),('not','y')),'bitwise Boolean algebra'),
 ('add_neg','Modular additive inverse',('x','y'),('add',('sub','x','y'),'y'),'x','unsigned modular arithmetic'),
 ('div_one','Unsigned divide by one',('x',),('udiv','x',1),'x','nonzero divisor constant'),
 ('rem_one','Unsigned remainder by one',('x',),('urem','x',1),0,'nonzero divisor constant'),
 ('div_pow2','Unsigned divide by two',('x',),('udiv','x',2),('lshr','x',1),'width >= 2'),
 ('rem_pow2','Unsigned remainder by two',('x',),('urem','x',2),('and','x',1),'width >= 2'),
 ('shift_reflexive','Definedness of identical variable shift',('x','y'),('shl','x','y'),('shl','x','y'),'out of range shift is undefined; same reason required'),
 ('div_reflexive','Definedness of identical division',('x','y'),('udiv','x','y'),('udiv','x','y'),'zero divisor is undefined; same reason required')]
def graph(width,ins,expr):
    ns=[{'id':n,'op':'input','name':n} for n in ins];cache={}
    def rec(e):
        if type(e) is str:return e
        if e in cache:return cache[e]
        if type(e) is int:n={'op':'const','value':e}
        else:n={'op':e[0],'args':[rec(x) for x in e[1:]]}
        n['id']='n'+str(len(ns));ns.append(n);cache[e]=n['id'];return n['id']
    out=rec(expr);return validate({'schema':SCHEMA,'width':width,'inputs':list(ins),'nodes':ns,'output':out,'effects':[]})
def instantiate(seed_id,width):
    for i,title,ins,a,b,guard in SEEDS:
        if i==seed_id:return graph(width,ins,a),graph(width,ins,b)
    raise Refused('SEED_UNKNOWN')
def build_atlas():
    rows=[]
    for i,title,ins,a,b,guard in SEEDS:
        w=4 if len(ins)>1 else 8
        x,y=instantiate(i,w);result=compare(x,y);assert result['status']=='PASS_BOUNDED_EXACT_OUTCOME'
        rows.append({'id':'MCCT-'+i,'title':title,'origin':'KNOWN_IDENTITY_OR_REFLEXIVE_DEFINEDNESS_CONTROL','guard':guard,'source':x,'candidate':y,'witness':result,'wider_width_status':'HELD_INDEPENDENT_PROOF_REQUIRED','compiler_status':'NOT_OBSERVED','cost_status':'NOT_MEASURED','projection_targets':['GCC_GIMPLE','LLVM_IR','RISCV32','RISCV64','AARCH64','X86_64'],'nonclaims':['NO_NOVELTY','NO_TARGET_CORRESPONDENCE','NO_AUTOMATIC_ADMISSION']})
    body={'schema':'mosaic.mcct.computational-atlas.v0.1','entries':rows,**BOUNDARY};return {**body,'atlas_root':root(body)}
