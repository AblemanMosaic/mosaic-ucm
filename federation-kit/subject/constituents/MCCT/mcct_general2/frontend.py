"""Typed, separately compilable general-HLIR local profile (candidate v2)."""
import json, re, hashlib
from pathlib import Path

PROFILE='mcct.hlir.general.region.v2'
OBJ='mcct.general.object.v2'
IMAGE='mcct.general.linked.v2'
TYPES={'u64','bool','ref'}
EFFECTS={'none','input','input_output'}
EFFECT_RANK={'none':0,'input':1,'input_output':2}
FIELD_TYPES={'u':'u64','b':'bool','r':'ref'}
def fields(t):
    return [FIELD_TYPES[c] for c in t[4:]] if isinstance(t,str) and re.fullmatch(r'rec_[ubr]{1,8}',t) else None
MAX_U64=(1<<64)-1
BOUNDARY={'standing':'INFORMATION_ONLY','authority_effect':'NONE'}
LIMITS={'fuel':(1,100_000_000),'heap_cells':(0,262144),'allocations':(0,4096),'call_depth':(1,128),'loop_limit':(0,131072),'input_max':(0,131072)}
JOURNAL_ENVELOPE='mcct.general.resources.journal.v1'
JOURNAL_LIMITS={'fuel':(1,1_000_000_000),'heap_cells':(0,5_000_000),'allocations':(0,131072),'call_depth':(1,128),'loop_limit':(0,524288),'input_max':(0,524288)}
class SourceError(ValueError): pass

def require(ok, reason):
    if not ok: raise SourceError(reason)

def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def root(domain,x):return hashlib.sha256(domain.encode('ascii')+b'\0'+canonical(x)).hexdigest()
def name(x):
    require(type(x) is str and re.fullmatch('[a-z][a-z0-9_]{0,31}',x) is not None,'IDENTIFIER');return x
def typ(x):
    require(type(x) is str and (x in TYPES or fields(x) is not None),'TYPE');return x
def effect(x):
    require(type(x) is str and x in EFFECTS,'EFFECT');return x
def form(x,tag,n=None):
    require(type(x) is list and x and x[0]==tag and (n is None or len(x)==n+1),'FORM_'+tag);return x[1:]
def natural(s):
    require(type(s) is str and re.fullmatch('0|[1-9][0-9]{0,19}',s) is not None,'NATURAL');v=int(s);require(v<=MAX_U64,'U64_RANGE');return v

def parse(raw):
    require(type(raw) is bytes and 0<len(raw)<=65536,'SOURCE_LIMIT')
    try:s=raw.decode('ascii')
    except UnicodeDecodeError as e:raise SourceError('ASCII') from e
    require(all(c in '\t\n\r' or 32<=ord(c)<=126 for c in s),'SOURCE_CHARACTER')
    s=re.sub(r';[^\n]*','',s);tokens=re.findall(r'\(|\)|[^\s()]+',s);require(0<len(tokens)<=16000,'TOKEN_LIMIT')
    stack=[];top=None
    for tok in tokens:
        if tok=='(':
            require(len(stack)<48,'NESTING_LIMIT');a=[]
            if stack:stack[-1].append(a)
            else:require(top is None,'TOP_LEVEL');top=a
            stack.append(a)
        elif tok==')':require(bool(stack),'PAREN');stack.pop()
        else:require(bool(stack),'TOP_LEVEL');stack[-1].append(tok)
    require(not stack and top is not None,'PAREN');return top

def compile_module(raw):
    a=form(parse(raw),'module');require(len(a)>=5,'MODULE_FIELDS');mod=name(a[0]);eff=effect(form(a[1],'effects',1)[0]);imports={};funcs={}
    for i in form(a[2],'imports'):
        m,f,p,r,e=form(i,'import',5);key=(name(m),name(f));require(key[0]!=mod and key not in imports,'IMPORT_DUPLICATE_OR_SELF');ie=effect(form(e,'effects',1)[0]);require(EFFECT_RANK[eff]>=EFFECT_RANK[ie],'EFFECT_IMPORT');imports[key]={'params':[typ(t) for t in form(p,'params')],'returns':typ(form(r,'returns',1)[0]),'effects':ie}
    exports=[name(x) for x in form(a[3],'exports')];require(len(set(exports))==len(exports),'DUPLICATE_EXPORT')
    for f in a[4:]:
        fn,p,r,b=form(f,'fn',4);fn=name(fn);require(fn not in funcs,'DUPLICATE_FUNCTION');params=[];seen=set()
        for pair in form(p,'params'):
            require(type(pair) is list and len(pair)==2,'PARAM');n,t=name(pair[0]),typ(pair[1]);require(n not in seen,'DUPLICATE_PARAM');seen.add(n);params.append([n,t])
        require(len(params)<=16,'PARAM_LIMIT');ret=typ(form(r,'returns',1)[0]);body=form(b,'body',1)[0];funcs[fn]={'params':params,'returns':ret,'syntax':body}
    require(1<=len(funcs)<=128 and len(imports)<=128 and set(exports)<=set(funcs),'MODULE_LIMIT_OR_EXPORT')
    def signature(m,f):
        if m==mod:
            require(f in funcs,'UNRESOLVED_LOCAL');v=funcs[f];return {'params':[t for n,t in v['params']],'returns':v['returns'],'effects':eff}
        require((m,f) in imports,'UNDECLARED_IMPORT');return imports[m,f]
    def check(x,env):
        def rec(y):return check(y,env)
        def typed(y,t):v=rec(y);require(v['type']==t,'EXPRESSION_TYPE');return v
        def ir(op,t,**kw):return {'op':op,'type':t,**kw}
        if type(x) is str:
            if x in ('true','false'):return ir('const','bool',value=int(x=='true'))
            require(x in env,'UNBOUND_NAME');return ir('var',env[x],name=x)
        require(type(x) is list and x and type(x[0]) is str,'EXPRESSION');op=x[0];args=x[1:]
        def arity(n):require(len(args)==n,'ARITY_'+op)
        if op=='u64':arity(1);return ir('const','u64',value=natural(args[0]))
        if op=='let':
            arity(3);n=name(args[0]);require(n not in env and n not in ('true','false'),'BINDING_COLLISION');v=rec(args[1]);b=check(args[2],{**env,n:v['type']});return ir(op,b['type'],name=n,value=v,body=b)
        if op=='if':
            arity(3);c=typed(args[0],'bool');a,b=rec(args[1]),rec(args[2]);require(a['type']==b['type'],'BRANCH_TYPE');return ir(op,a['type'],condition=c,yes=a,no=b)
        if op=='fold':
            arity(5);i,a=map(name,args[:2]);require(i!=a and not {i,a}&(set(env)|{'true','false'}),'BINDING_COLLISION');n=typed(args[2],'u64');v=rec(args[3]);b=check(args[4],{**env,i:'u64',a:v['type']});require(v['type']==b['type'],'FOLD_TYPE');return ir(op,v['type'],index=i,acc=a,count=n,initial=v,body=b)
        if op=='while':
            arity(4);n=name(args[0]);require(n not in env and n not in ('true','false'),'BINDING_COLLISION');v=rec(args[1]);scope={**env,n:v['type']};c=check(args[2],scope);b=check(args[3],scope);require(c['type']=='bool' and b['type']==v['type'],'WHILE_TYPE');return ir(op,v['type'],name=n,initial=v,condition=c,body=b)
        if op=='record':
            require(len(args)>=1,'RECORD_FORM');t=typ(args[0]);fs=fields(t);require(fs is not None and len(args)==len(fs)+1,'RECORD_ARITY');return ir(op,t,args=[typed(y,f) for y,f in zip(args[1:],fs)])
        if op=='field':
            arity(2);i=natural(args[0]);v=rec(args[1]);fs=fields(v['type']);require(fs is not None and i<len(fs),'FIELD_INDEX');return ir(op,fs[i],index=i,args=[v])
        if op=='call':
            require(len(args)>=2,'CALL_FORM');m,f=map(name,args[:2]);s=signature(m,f);require(len(args)-2==len(s['params']),'CALL_ARITY');return ir(op,s['returns'],module=m,function=f,args=[typed(y,t) for y,t in zip(args[2:],s['params'])])
        if op=='require':arity(2);c=typed(args[0],'bool');v=rec(args[1]);return ir(op,v['type'],condition=c,body=v)
        if op in ('and','or'):arity(2);return ir(op,'bool',args=[typed(y,'bool') for y in args])
        if op=='not':arity(1);return ir(op,'bool',args=[typed(args[0],'bool')])
        if op in ('add','sub','mul','band','bor','bxor','shl','lshr','lt'):
            arity(2);return ir(op,'bool' if op=='lt' else 'u64',args=[typed(y,'u64') for y in args])
        if op=='eq':
            arity(2);a,b=map(rec,args);require(a['type']==b['type'] and fields(a['type']) is None,'EQ_TYPE');return ir(op,'bool',args=[a,b])
        if op=='alloc':arity(1);return ir(op,'ref',args=[typed(args[0],'u64')])
        if op=='length':arity(1);return ir(op,'u64',args=[typed(args[0],'ref')])
        if op=='load':arity(2);return ir(op,'u64',args=[typed(args[0],'ref'),typed(args[1],'u64')])
        if op=='store':arity(3);return ir(op,'u64',args=[typed(args[0],'ref'),typed(args[1],'u64'),typed(args[2],'u64')])
        if op in ('input_len','input_byte'):
            require(EFFECT_RANK[eff]>=1,'EFFECT_INPUT');arity(0 if op=='input_len' else 1);return ir(op,'u64',args=[typed(y,'u64') for y in args])
        raise SourceError('UNKNOWN_EXPRESSION:'+op)
    for fn,v in funcs.items():
        require(not {n for n,t in v['params']}&{'true','false'},'PARAM_RESERVED');v['body']=check(v.pop('syntax'),dict(v['params']));require(v['body']['type']==v['returns'],'RETURN_TYPE')
    payload={'schema':OBJ,'profile':PROFILE,'module':mod,'effects':eff,'source':raw.decode('ascii'),'source_sha256':hashlib.sha256(raw).hexdigest(),'imports':[{'module':m,'function':f,**sig} for (m,f),sig in sorted(imports.items())],'exports':sorted(exports),'functions':funcs,**BOUNDARY}
    return {**payload,'object_root':root('MCCT.GENERAL.OBJECT.V2',payload)}

def validate_object(obj):
    require(type(obj) is dict and type(obj.get('source')) is str,'OBJECT_SHAPE')
    try:rebuilt=compile_module(obj['source'].encode('ascii'))
    except UnicodeEncodeError as e:raise SourceError('ASCII') from e
    require(canonical(obj)==canonical(rebuilt),'OBJECT_REBUILD_MISMATCH');return rebuilt

def validate_config(config):
    require(type(config) is dict and set(config) in ({'entry','limits'},{'entry','limits','resource_envelope'}),'CONFIG_FIELDS');e=config['entry'];l=config['limits'];require(type(e) is list and len(e)==2,'ENTRY');list(map(name,e));require(type(l) is dict and set(l)==set(LIMITS),'LIMIT_FIELDS')
    caps=LIMITS
    if 'resource_envelope' in config:
        require(config['resource_envelope']==JOURNAL_ENVELOPE,'RESOURCE_ENVELOPE');caps=JOURNAL_LIMITS
    for k,(lo,hi) in caps.items():require(type(l[k]) is int and lo<=l[k]<=hi,'LIMIT_'+k)
    return config

def link(objects,config):
    config=validate_config(config);require(type(objects) is list and 1<=len(objects)<=32,'MODULE_COUNT');mods={}
    for o in objects:
        o=validate_object(o);n=o['module'];require(n not in mods,'DUPLICATE_MODULE');mods[n]=o
    require(sum(len(o['functions']) for o in mods.values())<=512,'FUNCTION_LIMIT')
    for o in mods.values():
        for imp in o['imports']:
            m,f=imp['module'],imp['function'];require(m in mods and f in mods[m]['exports'],'UNRESOLVED_IMPORT');target=mods[m];v=target['functions'][f];require(imp['params']==[t for n,t in v['params']] and imp['returns']==v['returns'] and imp['effects']==target['effects'],'IMPORT_SIGNATURE')
    m,f=config['entry'];require(m in mods and f in mods[m]['exports'],'ENTRY_EXPORT');v=mods[m]['functions'][f];require(not v['params'] and (v['returns']=='u64' or (v['returns']=='rec_ru' and mods[m]['effects']=='input_output')),'ENTRY_SIGNATURE')
    payload={'schema':IMAGE,'profile':PROFILE,'config':config,'objects':[mods[n] for n in sorted(mods)],**BOUNDARY}
    return {**payload,'image_root':root('MCCT.GENERAL.LINKED.V2',payload)}

def validate_image(image):
    require(type(image) is dict and 'objects' in image and 'config' in image,'IMAGE_SHAPE');v=link(image['objects'],image['config']);require(canonical(v)==canonical(image),'IMAGE_REBUILD_MISMATCH');return v

def read_json(path):
    def pairs(items):
        d={}
        for k,v in items:require(k not in d,'DUPLICATE_JSON_KEY');d[k]=v
        return d
    return json.loads(Path(path).read_bytes(),object_pairs_hook=pairs,parse_constant=lambda x: (_ for _ in ()).throw(SourceError('JSON_CONSTANT')))
