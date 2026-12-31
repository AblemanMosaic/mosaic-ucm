"""Typed native request adapters. No execution, grants, or native canonical MCIR claim.
Upstream validators remain authoritative for the full source objects. Numeric
projections and their dictionaries are bound together by the caller.
"""
import struct
from mcct_common import ROOT,need,digest
from ..substrate1.fixtures import OPS
NAMES=('canonical','ucl_lower','rsc','graph')
MASK=(1<<64)-1
I64_MIN=-(1<<63);I64_MAX=(1<<63)-1
PROFILES={'UCL_SH':0,'UCL_OP':0,'CGRE':1,'SEMCRYS_LEGEND':0,'UGK_ORCHESTRATION':0}
POLICIES=('EXACT_DEFAULTS','LEXICOGRAPHIC_CONFIGURATION_ROOT','OBJECTIVE_PRIORITY')
PREDICATES=('EQUALS','NOT_EQUALS','IN','RANGE','REQUIRES','FORBIDS_COMBINATION')

def source(name):
    need(name in NAMES,'SS2_COMPONENT');return (ROOT/'fixtures/substrate2'/f'{name}.hlir').read_bytes()

def words(xs):
    xs=list(xs);need(all(type(x) is int and 0<=x<=MASK for x in xs),'SS2_WORD_RANGE');return struct.pack('<'+'Q'*len(xs),*xs)

def unwords(raw):
    need(type(raw) is bytes and len(raw)%8==0,'SS2_RESULT_WORDS');return list(struct.unpack('<'+'Q'*(len(raw)//8),raw))

def signed(v):
    need(type(v) is int and I64_MIN<=v<=I64_MAX,'SS2_I64');return v&MASK

def order(v):return signed(v)^(1<<63)

def pack_canonical(value,profile):
    need(profile in PROFILES,'SS2_CANONICAL_PROFILE');rows=[]
    def emit(v,depth):
        need(depth<=63 and len(rows)<4096,'SS2_TREE_LIMIT')
        if v is None:tag=0;arg=0;b=b''
        elif type(v) is bool:tag=2 if v else 1;arg=0;b=b''
        elif type(v) is int:tag=3;arg=signed(v);b=b''
        elif type(v) is str:tag=4;b=v.encode('utf-8','strict');arg=len(b)
        elif type(v) in (list,dict):tag=5 if type(v) is list else 6;arg=len(v);b=b'';need(arg<=128,'SS2_CONTAINER_LIMIT')
        else:raise ValueError('SS2_VALUE_TYPE')
        rows.append(bytes([tag])+words([arg])+b)
        if tag==5:
            for x in v:emit(x,depth+1)
        if tag==6:
            for k,x in v.items():
                need(type(k) is str and k!='','SS2_MAP_KEY');emit(k,depth+1);emit(x,depth+1)
    emit(value,0);wire=bytes([PROFILES[profile]])+words([len(rows)])+b''.join(rows);need(len(wire)<=131072,'SS2_WIRE_LIMIT');return wire

def pack_ucl(program):
    """Pack only from an upstream validated source; expected value is not in UCLN."""
    from ucm.native_core import validate_native_program
    p=validate_native_program(program);idb=p['program_id'].encode('ascii');rs=p['registers'];ins=p['instructions'];b=words([len(idb),len(rs),len(ins),p['max_steps'],signed(p['expected_result_i64'])])+idb+words(signed(v) for v in rs)+b''.join(bytes([OPS.index(r['op'])])+words([signed(r.get('arg',0))]) for r in ins);need(len(b)<=131072,'SS2_WIRE_LIMIT');return b

def pack_rsc(contract,candidates):
    """The original contract validator and JSON root computation remain external.
    Evaluate domains/constraints, ranking and frozen-axis changes natively, not
    by projecting an upstream selected result. Rows retain exact source order.
    """
    from ucm.realization import validate_contract
    from uclop.canonical import root
    c=validate_contract(contract);axes=c['axes'];rules=c['constraints'];policy=c['selection']['default_policy'];objectives=sorted(c.get('objectives',[]),key=lambda a:(-a['priority'],a['metric_id'])) if policy=='OBJECTIVE_PRIORITY' else []
    need(1<=len(axes)<=32 and len(rules)<=64 and 1<=len(candidates)<=64 and len(objectives)<=8,'SS2_RSC_LIMIT')
    ids={a['id']:i for i,a in enumerate(axes)};need(all(a['value_type'] in ('BOOLEAN','INTEGER','ENUM') for a in axes),'SS2_RSC_AXIS_UNSUPPORTED')
    def value(a,v):
        axis=axes[ids[a]];k=axis['value_type'];d=axis['domain']
        if k=='BOOLEAN':need(type(v) is bool,'SS2_RSC_BOOL');return int(v)
        if k=='INTEGER':return order(v)
        need(type(v) is str and v in d['values'],'SS2_RSC_ENUM');return d['values'].index(v)
    seed=c['selection'].get('seed',0);need(0<=seed<=I64_MAX,'SS2_SEED');seedmode=(1 if 'seed' in c['selection'] else 2) if c['selection']['seed_required_for_non_unique'] else 0
    b=[len(axes),len(rules),len(candidates),len(objectives),POLICIES.index(policy),seedmode,seed]
    for a in axes:
        k=a['value_type'];d=a['domain'];flags=0;step=0
        if k=='INTEGER':lo=order(d['minimum']);hi=order(d['maximum']);step=d.get('step',0);flags=int(d.get('exclusive_minimum',False))+2*int(d.get('exclusive_maximum',False))
        else:lo=0;hi=1 if k=='BOOLEAN' else len(d['values'])-1
        b.extend([lo,hi,step,flags,value(a['id'],a['default']),int(a['mutability']=='FROZEN')])
    for rule in rules:
        op=rule['operator'];t=rule['terms']
        if op in ('EQUALS','NOT_EQUALS'):pairs=[(t['axis'],t['value'])]
        elif op=='IN':pairs=[(t['axis'],v) for v in t['values']]
        elif op=='RANGE':pairs=[(t['axis'],t['minimum']),(t['axis'],t['maximum'])]
        elif op=='REQUIRES':pairs=[(t[x]['axis'],t[x]['equals']) for x in ('if','then')]
        else:pairs=list(t['assignments'].items())
        need(1<=len(pairs)<=32,'SS2_RSC_TERM_LIMIT');b.extend([PREDICATES.index(op),int(rule['severity']=='HARD'),len(pairs)])
        for a,v in pairs:b.extend([ids[a],value(a,v)])
    b.extend(int(a['direction']=='MAXIMIZE') for a in objectives)
    rows=[]
    for cand in candidates:
        x,m=(cand['configuration'],cand['metrics']) if type(cand) is dict and set(cand)=={'configuration','metrics'} else (cand,{})
        need(type(x) is dict and set(x)==set(ids) and type(m) is dict and set(m)=={a['metric_id'] for a in objectives},'SS2_RSC_ROW_SHAPE')
        rows.append((root(x),root(m),x,m))
    keys=[(x,y) for x,y,_,_ in rows];need(len(set(keys))==len(keys),'SS2_RSC_DUPLICATE');rank={v:i for i,v in enumerate(sorted(keys))}
    for x,y,config,met in rows:b.extend([rank[x,y],*[value(a['id'],config[a['id']]) for a in axes],*[order(met[a['metric_id']]) for a in objectives]])
    wire=words(b);need(len(wire)<=131072,'SS2_WIRE_LIMIT');return wire

def decode_rsc(raw,contract,candidates):
    """Typed result; never creates a UCM selection receipt or grants standing."""
    v=unwords(raw);need(len(v)==2+4*len(candidates),'SS2_RSC_RESULT_SHAPE');axes=contract['axes'];rules=contract['constraints'];winner,hard=v[:2];need(winner<len(candidates) or winner in (64,65),'SS2_RSC_SELECTION_INDEX');need(hard>>len(rules)==0,'SS2_RSC_HARD_MASK')
    rows=[]
    for i in range(len(candidates)):
        ok,mask,ch,fr=v[2+4*i:6+4*i];need(ok in (0,1) and mask>>len(rules)==0 and ch>>len(axes)==0 and fr>>len(axes)==0 and not(fr&~ch),'SS2_RSC_RESULT_MASK')
        rows.append({'status':'PASS_ADMISSIBLE' if ok else 'REFUSED_INADMISSIBLE','checks':[bool(mask>>j&1) for j in range(len(rules))],'changed_axes':sorted(a['id'] for j,a in enumerate(axes) if ch>>j&1),'frozen_axis_violations':sorted(a['id'] for j,a in enumerate(axes) if fr>>j&1),'preservation':'PASS_PRESERVED' if ok and not fr else 'REFUSED_NOT_PRESERVED'})
    return {'selected_index':winner if winner<len(candidates) else None,'selection_disposition':'PASS_SELECTED' if winner<len(candidates) else 'RSC_SELECTION_SEED_REQUIRED' if winner==65 else 'RSC_EXACT_DEFAULTS_UNAVAILABLE' if contract['selection']['default_policy']=='EXACT_DEFAULTS' and any(r['status']=='PASS_ADMISSIBLE' for r in rows) else 'RSC_SELECTION_EMPTY','rows':rows,'hard_constraint_indices':[j for j in range(len(rules)) if hard>>j&1],'authority_effect':'NONE'}

GRAPH_CODES={2:'MATCH_TYPE',3:'MATCH_DOMAIN',4:'MATCH_EDGE',5:'DELETE_DANGLING'}

def pack_graph(g,ins,match):
    # Exact namespace mapping from CGRE native_rel. No inference of semantic type.
    vs,alloc=ins['variables'],ins['allocate'];need(set(match)=={v for v,t in vs},'MATCH_DOMAIN');need(len(g['nodes'])<=128 and len(g['edges'])<=512 and len(vs)<=64 and len(alloc)<=64 and len(ins['require_edges'])<=512 and len(ins['add_edges'])<=512,'SS2_GRAPH_LIMIT')
    names={};other=0x80000000
    for n in sorted(set(g['nodes'])|set(match.values())):
        if n.startswith('n') and n[1:].isascii() and n[1:].isdigit() and len(n)<=5 and int(n[1:])<8192 and n=='n'+str(int(n[1:])):names[n]=int(n[1:])
        else:names[n]=other;other+=1
    typ={t:i+1 for i,t in enumerate(sorted(set(g['nodes'].values())|{t for v,t in vs+alloc}))};lab={t:i+1 for i,t in enumerate(sorted({l for _,l,_ in g['edges']+ins['require_edges']+ins['add_edges']}))};vm={v:i for i,(v,t) in enumerate(vs+alloc)};need(len(vm)==len(vs)+len(alloc),'SS2_GRAPH_VAR_DUPLICATE')
    b=[len(g['nodes']),len(g['edges']),len(vs),len(alloc),len(ins['require_edges']),len(ins['delete']),len(ins['add_edges'])]
    for n,t in sorted(g['nodes'].items()):b.extend([names[n],typ[t]])
    for x,l,y in g['edges']:b.extend([names[x],lab[l],names[y]])
    for v,t in vs:b.extend([names[match[v]],typ[t]])
    b.extend(typ[t] for v,t in alloc);b.extend(vm[v] for v in ins['delete'])
    for x,l,y in ins['require_edges']+ins['add_edges']:b.extend([vm[x],lab[l],vm[y]])
    # Reverse map only actual graph nodes; a missing match is refused before allocation.
    binding={'names':{str(names[n]):n for n in g['nodes']},'types':{str(v):k for k,v in typ.items()},'labels':{str(v):k for k,v in lab.items()},'allocated':[v for v,t in alloc]}
    return words(b),binding

def decode_graph(raw,binding):
    v=unwords(raw);need(v,'SS2_GRAPH_EMPTY');code=v[0]
    if code:need(code in GRAPH_CODES and len(v)==1,'SS2_GRAPH_REFUSAL');return {'status':'REFUSED','reason':GRAPH_CODES[code]}
    i=1;nn=v[i];i+=1;need(nn<=256 and len(v)>=i+2*nn+1,'SS2_GRAPH_NODES');nodes={}
    def name(x):return binding['names'].get(str(x),'n'+str(x))
    for _ in range(nn):
        n=name(v[i]);need(n not in nodes,'SS2_GRAPH_DUP_NODE');nodes[n]=binding['types'][str(v[i+1])];i+=2
    ne=v[i];i+=1;need(ne<=1024 and len(v)>=i+3*ne+1,'SS2_GRAPH_EDGES');es=[]
    for _ in range(ne):
        a,l,b=v[i:i+3];i+=3;need(name(a) in nodes and name(b) in nodes,'SS2_GRAPH_ENDPOINT');es.append([name(a),binding['labels'][str(l)],name(b)])
    need(len(set(map(tuple,es)))==len(es),'SS2_GRAPH_DUP_EDGE');nf=v[i];i+=1;need(nf==len(binding['allocated']) and len(v)==i+nf,'SS2_GRAPH_FRESH');fresh={k:name(x) for k,x in zip(binding['allocated'],v[i:])};need(len(set(fresh.values()))==nf and set(fresh.values())<=set(nodes) and not (set(fresh.values())&set(binding['names'].values())),'SS2_GRAPH_FRESH_ID');return {'status':'APPLIED','graph':{'nodes':nodes,'edges':sorted(es)},'fresh':fresh}

def pack_request(kind,request):
    """Exact request envelope; UCM source must be bound before UCL/RSC packing.
    Graph inputs must come from a validated upstream matched occurrence.
    """
    need(type(request) is dict,'SS2_REQUEST');binding={}
    if kind=='canonical':
        need(set(request)=={'profile','value'},'SS2_REQUEST_FIELDS');wire=pack_canonical(request['value'],request['profile']);binding={'profile':request['profile']}
    elif kind=='ucl_lower':
        need(set(request)=={'program'},'SS2_REQUEST_FIELDS');wire=pack_ucl(request['program']);binding={'program_root':request['program']['program_root'],'expected_result_i64':request['program']['expected_result_i64']}
    elif kind=='rsc':
        need(set(request)=={'contract','candidates'},'SS2_REQUEST_FIELDS');wire=pack_rsc(request['contract'],request['candidates']);binding={'contract':request['contract'],'candidates':request['candidates']}
    elif kind=='graph':
        need(set(request)=={'graph','instructions','match'},'SS2_REQUEST_FIELDS');wire,binding=pack_graph(request['graph'],request['instructions'],request['match'])
    else:raise ValueError('SS2_COMPONENT')
    return wire,binding

def load_request(raw):
    import json
    need(len(raw)<=4*1024*1024,'SS2_JSON_REQUEST_LIMIT')
    def pairs(xs):
        d={}
        for k,v in xs:need(k not in d,'SS2_DUPLICATE_JSON_KEY');d[k]=v
        return d
    def bad(x):raise ValueError('SS2_UNSUPPORTED_JSON_NUMBER')
    return json.loads(raw.decode('utf-8','strict'),object_pairs_hook=pairs,parse_float=bad,parse_constant=bad)
