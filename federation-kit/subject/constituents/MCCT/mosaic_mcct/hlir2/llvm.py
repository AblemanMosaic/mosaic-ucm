"""Direct LLVM projection of the bounded structured profile. No C frontend.
Native boundary: entry(in_words, in_count, out_words, out_count) -> i32 status.
Caller owns valid aligned buffers of declared lengths; no host pointer authority.
"""
from .model import parse,vector,UINT,check_inputs,value_ok
from mcct.model import need
from llvmlite import ir
I32=ir.IntType(32)
def n32(v):return ir.Constant(I32,v)
def ty(t):
    v=vector(t)
    if v:return ir.VectorType(ty(v[0]),v[1])
    return ir.IntType(UINT[t] if t in UINT else 1)
def zero(t):return ir.Constant(t,None)
def width(t):return vector(t)[1] if vector(t) else 1

def emit(raw):
    d=parse(raw);m=ir.Module(name='mcct_structured');fs={};codes={'INPUT_TYPE_OR_RANGE':1,'INDEX_RANGE':2,'DIVISION_BY_ZERO':3,'SHIFT_RANGE':4,'ABI_LENGTH':5};decls=d['ir']['functions']
    for f in decls:
        for k in ('PRECONDITION_','POSTCONDITION_'):codes[k+f['name']]=len(codes)+1
        rt=ty(f['returns']);ft=ir.FunctionType(ir.LiteralStructType([I32,rt]),[ty(p['type']) for p in f['params']]);fs[f['name']]=ir.Function(m,ft,name='hlir_'+f['name'])
    def pair(b,ft,status,v=None):
        p=b.insert_value(zero(ft),status,0)
        return b.insert_value(p,v,1) if v is not None else p
    for f in decls:
        fn=fs[f['name']];ft=fn.function_type.return_type;b=ir.IRBuilder(fn.append_basic_block('entry'));env=dict(zip([p['name'] for p in f['params']],fn.args))
        def guard(c,reason=None,status=None):
            ok=fn.append_basic_block('ok');fail=fn.append_basic_block('refuse');b.cbranch(c,ok,fail);b.position_at_end(fail);b.ret(pair(b,ft,n32(codes[reason]) if status is None else status));b.position_at_end(ok)
        def ev(e,scope):
            op=e['op'];t=e['type'];rt=ty(t)
            if op=='lit':return ir.Constant(rt,int(e['value']))
            if op=='var':return scope[e['name']]
            if op=='let':return ev(e['body'],{**scope,e['name']:ev(e['value'],scope)})
            if op=='if':
                c=ev(e['args'][0],scope);yes=fn.append_basic_block('yes');no=fn.append_basic_block('no');end=fn.append_basic_block('merge');b.cbranch(c,yes,no)
                b.position_at_end(yes);v=ev(e['args'][1],scope);p=b.block;b.branch(end)
                b.position_at_end(no);w=ev(e['args'][2],scope);q=b.block;b.branch(end)
                b.position_at_end(end);r=b.phi(rt);r.add_incoming(v,p);r.add_incoming(w,q);return r
            if op=='fold':
                v=ev(e['init'],scope);p=b.block;head=fn.append_basic_block('fold');body=fn.append_basic_block('step');end=fn.append_basic_block('done');b.branch(head);b.position_at_end(head);i=b.phi(I32);a=b.phi(rt);i.add_incoming(n32(0),p);a.add_incoming(v,p);b.cbranch(b.icmp_unsigned('<',i,n32(e['count'])),body,end);b.position_at_end(body);v=ev(e['step'],{**scope,e['index']:i,e['acc']:a});j=b.add(i,n32(1));p=b.block;b.branch(head);i.add_incoming(j,p);a.add_incoming(v,p);b.position_at_end(end);return a
            vs=[ev(a,scope) for a in e['args']];x=vs[0] if vs else None;y=vs[1] if len(vs)>1 else None
            if op=='call':
                r=b.call(fs[e['function']],vs);s=b.extract_value(r,0);guard(b.icmp_unsigned('==',s,n32(0)),status=s);return b.extract_value(r,1)
            if op=='vec':
                v=zero(rt)
                for i,a in enumerate(vs):v=b.insert_element(v,a,n32(i))
                return v
            if op in ('get','set'):
                guard(b.icmp_unsigned('<',y,n32(vector(e['args'][0]['type'])[1])),'INDEX_RANGE')
                return b.extract_element(x,y) if op=='get' else b.insert_element(x,vs[2],y)
            if op=='eq':
                c=b.icmp_unsigned('==',x,y);v=vector(e['args'][0]['type'])
                if not v:return c
                r=ir.Constant(ir.IntType(1),1)
                for j in range(v[1]):r=b.and_(r,b.extract_element(c,n32(j)))
                return r
            if op=='lt':return b.icmp_unsigned('<',x,y)
            if op in ('not','bnot'):return b.not_(x)
            if op=='cast':
                return x if x.type==rt else b.zext(x,rt) if x.type.width<rt.width else b.trunc(x,rt)
            if op in ('udiv','urem'):guard(b.icmp_unsigned('!=',y,zero(y.type)),'DIVISION_BY_ZERO')
            if op in ('shl','lshr'):
                guard(b.icmp_unsigned('<',y,n32(UINT[t])),'SHIFT_RANGE');y=b.trunc(y,rt) if rt!=I32 else y
            return {'add':b.add,'sub':b.sub,'mul':b.mul,'udiv':b.udiv,'urem':b.urem,'band':b.and_,'bor':b.or_,'bxor':b.xor,'shl':b.shl,'lshr':b.lshr,'and':b.and_,'or':b.or_}[op](x,y)
        guard(ev(f['requires'],env),'PRECONDITION_'+f['name']);v=ev(f['body'],env);guard(ev(f['ensures'],{**env,'result':v}),'POSTCONDITION_'+f['name']);b.ret(pair(b,ft,n32(0),v))
    # Exported word-buffer ABI. User functions are local, not bypass entry guards.
    for fn in fs.values():fn.linkage='internal'
    f=next(f for f in decls if f['name']==d['ir']['entry']);ni=sum(width(p['type']) for p in f['params']);no=width(f['returns']);fn=ir.Function(m,ir.FunctionType(I32,[I32.as_pointer(),I32,I32.as_pointer(),I32]),name='mcct_entry');b=ir.IRBuilder(fn.append_basic_block('entry'));inp,il,out,ol=fn.args
    def wrapper_guard(c,code):
        ok=fn.append_basic_block('ok');bad=fn.append_basic_block('refuse');b.cbranch(c,ok,bad);b.position_at_end(bad);b.ret(n32(codes[code]));b.position_at_end(ok)
    wrapper_guard(b.and_(b.icmp_unsigned('==',il,n32(ni)),b.icmp_unsigned('==',ol,n32(no))),'ABI_LENGTH')
    def scalar_at(t,i):
        v=b.load(b.gep(inp,[n32(i)]));rt=ty(t)
        if rt.width<32:wrapper_guard(b.icmp_unsigned('<',v,n32(1<<rt.width)),'INPUT_TYPE_OR_RANGE');return b.trunc(v,rt)
        return v
    vs=[];offset=0
    for p in f['params']:
        t=p['type'];v=vector(t)
        if v:
            r=zero(ty(t))
            for j in range(v[1]):r=b.insert_element(r,scalar_at(v[0],offset+j),n32(j))
        else:r=scalar_at(t,offset)
        vs.append(r);offset+=width(t)
    p=b.call(fs[f['name']],vs);s=b.extract_value(p,0);good=fn.append_basic_block('success');bad=fn.append_basic_block('failed');b.cbranch(b.icmp_unsigned('==',s,n32(0)),good,bad);b.position_at_end(bad);b.ret(s);b.position_at_end(good);r=b.extract_value(p,1);v=vector(f['returns']);rs=[b.extract_element(r,n32(j)) for j in range(v[1])] if v else [r]
    for j,x in enumerate(rs):b.store(x if x.type==I32 else b.zext(x,I32),b.gep(out,[n32(j)]))
    b.ret(n32(0));return str(m),{'schema':'mosaic.mcct.hlir2.word-buffer-abi.v1','ir_root':d['ir_root'],'input_words':ni,'output_words':no,'params':f['params'],'returns':f['returns'],'status_codes':codes,'symbol':'mcct_entry','caller_obligation':'VALID_ALIGNED_BUFFERS_WITH_DECLARED_LENGTHS','standing':'INFORMATION_ONLY','authority_effect':'NONE'}

def flatten(abi,values):
    check_inputs({'params':abi['params']},values);return [int(x) for p in abi['params'] for x in (values[p['name']] if vector(p['type']) else [values[p['name']]])]
def outcome(abi,status,words):
    if status:
        reasons={v:k for k,v in abi['status_codes'].items()};need(status in reasons,'UNKNOWN_NATIVE_STATUS');return {'status':'REFUSED','reason':reasons[status]}
    t=abi['returns'];v=vector(t);base=v[0] if v else t;need(len(words)==abi['output_words'] and all(type(x) is int and 0<=x<(2 if base=='bool' else 1<<UINT[base]) for x in words),'NATIVE_OUTPUT_TYPE');res=[bool(x) if base=='bool' else x for x in words];value=res if v else res[0];need(value_ok(t,value),'NATIVE_OUTPUT_TYPE');return {'status':'OK','value':value}
