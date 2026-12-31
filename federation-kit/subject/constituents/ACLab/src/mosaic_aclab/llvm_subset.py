"""Strict LLVM text projections and byte-domain transformation candidate.
Not a general LLVM parser, verifier, or authority to replace arbitrary modules.
"""
import re, hashlib, itertools
from .core import need,validate,SCHEMA,root
NAME=r'[-A-Za-z$._0-9]+'
VALUE=r'(?:%'+NAME+r'|-?[0-9]+)'
MAX_TEXT=512*1024

def functions(text):
    need(type(text)is str and len(text)<=MAX_TEXT,'LLVM_TEXT_LIMIT')
    fs={}
    for m in re.finditer(r'^define ([^\n]+) \{\n(.*?)^\}',text,re.M|re.S):
        name=re.search(r'@('+NAME+r')\(',m[1]);need(name is not None and name[1] not in fs,'LLVM_FUNCTION')
        fs[name[1]]=(m[1],m[2],m.start(2),m.end(2))
    need(fs and len(fs)==len(re.findall(r'^define\b',text,re.M)),'LLVM_FUNCTION_ROSTER')
    return fs


def cfg(text,name):
    fs=functions(text);need(name in fs,'LLVM_FUNCTION');blocks={};label=None
    for raw in fs[name][1].splitlines():
        line=raw.split(';',1)[0].strip()
        if not line:continue
        m=re.fullmatch('('+NAME+'):',line)
        if m:
            label=m[1];need(label not in blocks,'CFG_DUPLICATE_BLOCK');blocks[label]=[]
        else:
            need(label is not None,'CFG_EXPLICIT_LABEL_REQUIRED');blocks[label].append(line)
    need(1<=len(blocks)<=512,'CFG_BLOCK_LIMIT');labels=list(blocks);edges=[]
    for label,body in blocks.items():
        need(body,'CFG_EMPTY_BLOCK');term=body[-1]
        # Restrict to one-line branch and return. No invoke/switch/indirectbr,
        # exceptional edges, callbr, multiline IR or assumed implicit edges.
        m=re.fullmatch(r'br label %('+NAME+')',term)
        b=re.fullmatch(r'br i1 (?:'+VALUE+r'|true|false), label %('+NAME+r'), label %('+NAME+r')',term)
        if m:targets=[m[1]]
        elif b:targets=[b[1],b[2]]
        elif re.fullmatch(r'ret (?:void|i[0-9]+ '+VALUE+r')',term) or term=='unreachable':targets=[]
        else:raise ValueError('CFG_UNSUPPORTED_TERMINATOR: '+term)
        need(all(t in blocks for t in targets),'CFG_TARGET')
        need(not any(re.match(r'(?:%\S+ = )?(?:invoke|callbr|indirectbr|switch|catchswitch|catchret|cleanupret|resume|br|ret|unreachable)\b',x) for x in body[:-1]),'CFG_UNSUPPORTED_CONTROL')
        edges.extend((label,t) for t in targets)
    return {'function':name,'blocks':labels,'edges':[list(e) for e in sorted(set(edges))],'llvm_sha256':hashlib.sha256(text.encode()).hexdigest(),'scope':'DECLARED_INTRAPROCEDURAL_BRANCH_GRAPH','authority_effect':'NONE'}


def project(payload):
    need(type(payload)is dict and set(payload)=={'id','function','modules'},'REQUEST_SCHEMA')
    modules=payload['modules'];need(type(modules)is list and 1<=len(modules)<=17,'REVISION_LIMIT')
    projections=[cfg(s,payload['function']) for s in modules];labels=projections[0]['blocks'];idx={v:i for i,v in enumerate(labels)}
    need(all(set(p['blocks'])==set(labels) for p in projections),'CFG_ROSTER_CHANGED')
    q=validate({'schema':SCHEMA,'id':payload['id'],'domain':'compiler-cfg','vertices':labels,'revisions':[[list(e) for e in sorted({(idx[a],idx[b]) for a,b in p['edges']})] for p in projections],'scope':'EXACT_DECLARED_FINITE_GRAPH'})
    return {'problem':q,'problem_root':root(q),'provenance':projections,'authority_effect':'NONE'}


def parse_byte(header,body):
    m=re.fullmatch(r'dso_local zeroext i8 @('+NAME+r')\(([^)]*)\)(?: #[0-9]+)?',header)
    need(m is not None,'BYTE_SIGNATURE');args=[]
    for a in m[2].split(', '):
        am=re.fullmatch(r'i8 noundef zeroext (%'+NAME+')',a);need(am is not None,'BYTE_ARGUMENT');args.append(am[1])
    need(1<=len(args)<=2 and len(set(args))==len(args),'BYTE_ARITY')
    widths=dict.fromkeys(args,8);slots=set();init=set();ops=[];lines=[s.strip() for s in body.splitlines() if s.strip()]
    need(lines and lines[0]=='entry:' and len(lines)<=128,'BYTE_BLOCK')
    def val(s,w):
        if s.startswith('%'):need(widths.get(s)==w,'BYTE_OPERAND')
        else:need(-(1<<(w-1))<=int(s)<(1<<w),'BYTE_CONSTANT')
        return s
    def define(d,w):need(d not in widths and d not in slots,'BYTE_SSA');widths[d]=w
    for i,l in enumerate(lines[1:]):
        d=r'(%'+NAME+')'
        a=re.fullmatch(d+r' = alloca i8, align 1',l)
        s=re.fullmatch(r'store i8 ('+VALUE+r'), ptr '+d+r', align 1',l)
        ld=re.fullmatch(d+r' = load i8, ptr '+d+r', align 1',l)
        z=re.fullmatch(d+r' = zext i8 ('+VALUE+r') to i32',l)
        t=re.fullmatch(d+r' = trunc i32 ('+VALUE+r') to i8',l)
        b=re.fullmatch(d+r' = (add|sub|mul|xor|and|or)((?: (?:nsw|nuw))*) i(8|32) ('+VALUE+r'), ('+VALUE+r')',l)
        r=re.fullmatch(r'ret i8 ('+VALUE+r')',l)
        if a:
            need(a[1] not in slots and a[1] not in widths,'BYTE_SLOT');slots.add(a[1]);ops.append(('alloca',a[1]))
        elif s:
            need(s[2] in slots,'BYTE_STORE');ops.append(('store',val(s[1],8),s[2]));init.add(s[2])
        elif ld:
            need(ld[2] in init,'BYTE_LOAD');define(ld[1],8);ops.append(('load',ld[1],ld[2]))
        elif z:
            v=val(z[2],8);define(z[1],32);ops.append(('cast',z[1],v,32))
        elif t:
            v=val(t[2],32);define(t[1],8);ops.append(('cast',t[1],v,8))
        elif b:
            w=int(b[4]);flags=tuple(b[3].split());need(len(set(flags))==len(flags) and (not flags or b[2] in ('add','sub','mul')),'BYTE_FLAGS');v=val(b[5],w);u=val(b[6],w);define(b[1],w);ops.append(('bin',b[1],b[2],w,flags,v,u))
        elif r:
            need(i==len(lines)-2,'BYTE_RETURN_POSITION');ops.append(('ret',val(r[1],8)))
        else:raise ValueError('BYTE_UNSUPPORTED: '+l)
    need(ops and ops[-1][0]=='ret','BYTE_RETURN');return args,ops


def byte_functions(text):
    fs=functions(text);need(len(fs)<=16,'BYTE_FUNCTION_LIMIT')
    return {name:parse_byte(h,b) for name,(h,b,_,__) in fs.items()}


def simplify(op,a,b):
    # Algebra is in Z/256Z, not in signed C arithmetic. Low bits of zext/trunc,
    # bitwise ops, add/sub/mul commute. Poison is checked separately.
    if op=='xor':
        if a==b:return 0
        if b==0:return a
        if a==0:return b
        if isinstance(a,tuple) and len(a)==3 and a[0]=='xor' and a[2]==b:return a[1]
    if op=='add' and b==0 or op=='sub' and b==0 or op=='or' and b==0 or op=='and' and b==255 or op=='mul' and b==1:return a
    if op=='sub' and a==b:return 0
    if op=='sub' and isinstance(a,tuple) and len(a)==3 and a[0]=='add' and a[2]==b:return a[1]
    if op=='mul' and (a==0 or b==0) or op=='and' and (a==0 or b==0):return 0
    return (op,a,b)


def rewrite(text):
    fs=functions(text);parsed=byte_functions(text);patches=[];summary=[]
    for name,(args,ops) in parsed.items():
        env={a:a for a in args};memory={};out=[];cache={}
        def v(x):return env[x] if x.startswith('%') else int(x)&255
        def emit(e):
            if not isinstance(e,tuple):return str(e)
            if e in cache:return cache[e]
            op,a,b=e;a=emit(a);b=emit(b);d='%aclab.'+str(len(out));need(d not in args,'BYTE_GENERATED_NAME');out.append(f'  {d} = {op} i8 {a}, {b}');cache[e]=d;return d
        # Bound symbolic expansion: intern as DAG and restrict expression depth.
        def depth(e):
            if not isinstance(e,tuple):return 0
            return 1+max(depth(e[1]),depth(e[2]))
        for x in ops:
            k=x[0]
            if k=='store':memory[x[2]]=v(x[1])
            elif k=='load':env[x[1]]=memory[x[2]]
            elif k=='cast':env[x[1]]=v(x[2])
            elif k=='bin':
                a,b=v(x[5]),v(x[6]);need(depth(a)<9 and depth(b)<9,'BYTE_EXPRESSION_DEPTH');env[x[1]]=simplify(x[2],a,b)
            elif k=='ret':r=emit(v(x[1]));out.append('  ret i8 '+r)
        h,body,start,end=fs[name];patches.append((start,end,'entry:\n'+'\n'.join(out)+'\n'));summary.append({'function':name,'input_instructions':len(ops),'output_instructions':len(out)})
    result=text
    for a,b,c in sorted(patches,reverse=True):result=result[:a]+c+result[b:]
    return {'schema':'mosaic.aclab.llvm-rewrite-candidate.v1','source_sha256':hashlib.sha256(text.encode()).hexdigest(),'candidate_sha256':hashlib.sha256(result.encode()).hexdigest(),'candidate':result,'functions':summary,'standing':'UNVERIFIED_CANDIDATE','authority_effect':'NONE'}


def execute_byte(parsed,inputs):
    # Independent concrete interpreter, preserving i8/i32 wrap and poison flags.
    args,ops=parsed;values=dict(zip(args,inputs));slots={}
    def v(s,w):return values[s] if s.startswith('%') else int(s)&((1<<w)-1)
    def signed(x,w):return x-(1<<w) if x>>(w-1) else x
    for x in ops:
        k=x[0]
        if k=='store':slots[x[2]]=v(x[1],8)
        elif k=='load':values[x[1]]=slots[x[2]]
        elif k=='cast':values[x[1]]=v(x[2],8 if x[3]==32 else 32)&((1<<x[3])-1)
        elif k=='bin':
            _,d,op,w,flags,sa,sb=x;a,b=v(sa,w),v(sb,w);mask=(1<<w)-1
            if op=='add':r=a+b;sr=signed(a,w)+signed(b,w)
            elif op=='sub':r=a-b;sr=signed(a,w)-signed(b,w)
            elif op=='mul':r=a*b;sr=signed(a,w)*signed(b,w)
            elif op=='xor':r=a^b;sr=0
            elif op=='and':r=a&b;sr=0
            else:r=a|b;sr=0
            need('nsw' not in flags or -(1<<(w-1))<=sr<(1<<(w-1)),'BYTE_POISON_NSW')
            need('nuw' not in flags or 0<=r<=mask,'BYTE_POISON_NUW');values[d]=r&mask
        elif k=='ret':return v(x[1],8)
    raise ValueError('BYTE_NO_RETURN')


def verify_translation(source,candidate):
    p=byte_functions(source);q=byte_functions(candidate);need(p.keys()==q.keys(),'BYTE_FUNCTION_SET')
    # Require literally unchanged module context and function headers, excluding bodies.
    def shell(s):
        for _,_,a,b in sorted(functions(s).values(),key=lambda f:f[2],reverse=True):s=s[:a]+'<BODY>\n'+s[b:]
        return s
    need(shell(source)==shell(candidate),'BYTE_MODULE_CONTEXT_CHANGED');records=[]
    for name,a in p.items():
        b=q[name];need(a[0]==b[0],'BYTE_ARGUMENT_SET');out=bytearray();n=0
        for inputs in itertools.product(range(256),repeat=len(a[0])):
            x=execute_byte(a,inputs);y=execute_byte(b,inputs);need(x==y,'BYTE_TRANSLATION_MISMATCH '+name+' '+str(inputs));out.append(x);n+=1
        records.append({'function':name,'input_tuples':n,'truth_table_sha256':hashlib.sha256(out).hexdigest()})
    return {'schema':'mosaic.aclab.llvm-translation-check.v1','source_sha256':hashlib.sha256(source.encode()).hexdigest(),'candidate_sha256':hashlib.sha256(candidate.encode()).hexdigest(),'functions':records,'standing':'EXHAUSTIVE_DEFINED_BYTE_FUNCTION_CORRESPONDENCE','authority_effect':'NONE'}
