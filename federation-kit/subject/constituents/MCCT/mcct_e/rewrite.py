"""Finite proposal generator. Exact CGRE graph transitions do not prove rule semantics."""
from mcct.atlas import graph
from mcct.model import validate,root

def expr(g):
    env={}
    for n in g['nodes']:
        op=n['op'];env[n['id']]=n['name'] if op=='input' else n['value'] if op=='const' else (op,*(env[x] for x in n['args']))
    return env[g['output']]
def isop(e,op):return isinstance(e,tuple) and e[0]==op

def rules(e):
    if not isinstance(e,tuple):return
    op,*a=e;x=a[0];y=a[1] if len(a)==2 else None
    # These are proposals, not axioms. Even pure operations may be partial.
    if op in ('add','or','xor') and y==0:yield 'right_zero',x
    if op in ('add','or','xor') and x==0:yield 'left_zero',y
    if op in ('sub','shl','lshr') and y==0:yield 'right_zero',x
    if op in ('sub','xor') and x==y:yield 'self_cancel',0
    if op in ('and','or') and x==y:yield 'idempotence',x
    if op in ('mul','and') and (x==0 or y==0):yield 'annihilator',0
    if op in ('mul','udiv') and y==1:yield 'right_one',x
    if op=='mul' and x==1:yield 'left_one',y
    if op=='urem' and y==1:yield 'rem_one',0
    if op in ('udiv','urem') and x==y:yield 'self_divrem_unconditional',1 if op=='udiv' else 0
    if op in ('mul','udiv','urem') and type(y) is int and y>1 and y&(y-1)==0:
        yield 'power_two',('shl' if op=='mul' else 'lshr',x,y.bit_length()-1) if op!='urem' else ('and',x,y-1)
    if op=='not' and isop(x,'not'):yield 'double_not',x[1]
    if op=='not' and (isop(x,'and') or isop(x,'or')):yield 'demorgan',('or' if x[0]=='and' else 'and',('not',x[1]),('not',x[2]))
    if op=='add' and isop(x,'sub') and x[2]==y:yield 'inverse_add',x[1]
    if op=='add' and isop(x,'xor') and isop(y,'shl') and y[2]==1 and isop(y[1],'and') and x[1:]==y[1][1:]:yield 'carry_add',('add',x[1],x[2])
    if op=='add' and isop(x,'and') and isop(y,'or') and x[1:]==y[1:]:yield 'and_or_add',('add',x[1],x[2])
    if op=='add' and isop(x,'mul') and isop(y,'mul') and x[1]==y[1]:yield 'factor_left',('mul',x[1],('add',x[2],y[2]))
    if op=='add' and x==y:yield 'double_add',('shl',x,1)
    if op=='or' and isop(y,'and') and x in y[1:]:yield 'absorb',x
    if op=='and' and isop(y,'or') and x in y[1:]:yield 'absorb',x
    if op=='xor' and isop(x,'not') and x[1]==y:yield 'xor_complement',0xffffffff
    if op=='add' and isop(x,'add') and type(x[2]) is int and type(y) is int:yield 'combine_constants',('add',x[1],(x[2]+y)&0xffffffff)

def sites(e,path=()):
    for name,alt in rules(e):yield name,path,alt
    if isinstance(e,tuple):
        for i,c in enumerate(e[1:],1):
            for name,sub,alt in sites(c,path+(i,)):yield name,sub,alt

def replace(e,path,alt):
    if not path:return alt
    a=list(e);a[path[0]]=replace(a[path[0]],path[1:],alt);return tuple(a)

def proposals(g,depth=2,max_states=6,max_edges=8):
    validate(g);assert g['width']==32
    graphs=[g];levels=[0];keys={root(g):0};edges=[];trunc=[]
    for i,a in enumerate(graphs):
        if levels[i]>=depth:continue
        for name,path,sub in sites(expr(a)):
            b=graph(32,a['inputs'],replace(expr(a),path,sub));r=root(b)
            if r==root(a):continue
            if len(b['nodes'])>24:trunc.append('HLIR_NODE_LIMIT');continue
            if len(edges)>=max_edges:trunc.append('EDGE_LIMIT');break
            if r not in keys:
                if len(graphs)>=max_states:trunc.append('STATE_LIMIT');continue
                keys[r]=len(graphs);graphs.append(b);levels.append(levels[i]+1)
            j=keys[r]
            # Strictly forward edges only, no graph cycles or equivalence closure implied.
            if j<=i or any(x['source']==i and x['target']==j for x in edges):continue
            edges.append({'id':f'r{len(edges):02d}','source':i,'target':j,'rule':name,'site':list(path)})
    return {'graphs':graphs,'edges':edges,'levels':levels,'generation_limits':{'depth':depth,'states':max_states,'edges':max_edges},'cutoffs':sorted(set(trunc)),'scope':'bounded syntactic proposals; not complete; tree reification may change eager order, proof required'}
