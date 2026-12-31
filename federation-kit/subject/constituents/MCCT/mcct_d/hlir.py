"""Human-legible exact authoring profile for the unchanged Batch B DAG."""
import hashlib,re
from mcct.model import SCHEMA,OPS,Refused,validate,root,canonical,ident,need,BOUNDARY,evaluate
PROFILE='mcct.hlir.u32.pure.v1'
NAME=r'[a-z][a-z0-9_]{0,31}'
MAX_BYTES=16384; MAX_NODES=24; MAX_INPUTS=2

def check_profile(name,g):
    validate(g);need(ident(name),'COMPUTATION_ID');need(g['width']==32 and len(g['inputs'])<=MAX_INPUTS and len(g['nodes'])<=MAX_NODES,'HLIR_PROFILE_BUDGET')
    need([n for n in g['nodes'] if n['op']=='input']==[{'id':i,'op':'input','name':i} for i in g['inputs']],'HLIR_INPUT_BINDINGS')
    need(g['nodes'][:len(g['inputs'])]==[{'id':i,'op':'input','name':i} for i in g['inputs']],'HLIR_INPUT_ORDER')

def render(name,g):
    check_profile(name,g)
    lines=[f'computation {name}',f'profile {PROFILE}', 'effects NONE']
    for n in g['nodes']:
        if n['op']=='input':lines.append(f"input {n['name']}: u32")
        else:
            args=str(n['value']) if n['op']=='const' else ', '.join(n['args'])
            lines.append(f"let {n['id']}: u32 = {n['op']}({args})")
    lines.append('return '+g['output'])
    return '\n'.join(lines)+'\n'

def parse(raw):
    need(type(raw) is bytes and 0<len(raw)<=MAX_BYTES,'SOURCE_BUDGET')
    try:s=raw.decode('ascii')
    except UnicodeDecodeError as e:raise Refused('ASCII_PROFILE') from e
    need(all(c=='\n' or c=='\r' or c=='\t' or 32<=ord(c)<=126 for c in s),'SOURCE_CHARACTER')
    need('\r' not in s.replace('\r\n',''),'LINE_ENDING')
    lines=[l.strip() for l in s.splitlines() if l.strip() and not l.lstrip().startswith('#')]
    need(4<=len(lines)<=MAX_NODES+4,'LINE_BUDGET')
    m=re.fullmatch(r'computation ('+NAME+')',lines[0]);need(m is not None,'COMPUTATION_HEADER');name=m[1]
    need(lines[1:3]==['profile '+PROFILE,'effects NONE'],'PROFILE_OR_EFFECT')
    inputs=[];nodes=[];lets=False
    for line in lines[3:-1]:
        m=re.fullmatch(r'input ('+NAME+r'): u32',line)
        if m:
            need(not lets,'INPUT_AFTER_LET');inputs.append(m[1]);nodes.append({'id':m[1],'op':'input','name':m[1]});continue
        lets=True;m=re.fullmatch(r'let ('+NAME+r'): u32 = ('+NAME+r')\(([^()]*)\)',line);need(m is not None,'LET_SYNTAX')
        i,op,arg=m.groups();need(op in OPS and op!='input','OP_UNSUPPORTED');n={'id':i,'op':op}
        if op=='const':
            need(re.fullmatch(r'0|[1-9][0-9]{0,9}',arg) is not None,'LITERAL_SYNTAX');n['value']=int(arg)
        else:
            a=[t.strip() for t in arg.split(',')];need(len(a)==OPS[op] and all(ident(t) for t in a),'OPERAND_SYNTAX');n['args']=a
        nodes.append(n)
    m=re.fullmatch(r'return ('+NAME+')',lines[-1]);need(m is not None,'RETURN_SYNTAX')
    g={'schema':SCHEMA,'width':32,'inputs':inputs,'nodes':nodes,'output':m[1],'effects':[]};check_profile(name,g)
    text=render(name,g);body={'schema':'mosaic.mcct.hlir-declaration.v1','profile':PROFILE,'computation':name,'graph':g,'graph_root':root(g),'canonical_hlir':text,'canonical_text_sha256':hashlib.sha256(text.encode('ascii')).hexdigest(),**BOUNDARY}
    return {**body,'declaration_root':root(body),'source_sha256':hashlib.sha256(raw).hexdigest(),'status':'PARSED_LOCAL_CANDIDATE','nonclaims':['NOT_MCIR_ADMISSION','NOT_SEMANTIC_EQUIVALENCE','NOT_EFFECT_AUTHORITY']}

def decode_outcome(x):
    need(type(x) is int,'OUTCOME_TYPE')
    if x in (-1,-2):return {'status':'UNDEFINED','reason':{-1:'SHIFT_RANGE',-2:'DIVISION_BY_ZERO'}[x]}
    if x==-3:return {'status':'REFUSED','reason':'INPUT_RANGE'}
    need(0<=x<2**32,'OUTCOME_RANGE');return {'status':'DEFINED','value':x}
