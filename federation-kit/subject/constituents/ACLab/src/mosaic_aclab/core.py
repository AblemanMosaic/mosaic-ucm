"""Exact labeled graph projection, complete observations, and independent query witnesses."""
import hashlib, json, re
from collections import deque

SCHEMA='mosaic.aclab.graph-revisions.v1'
DOMAINS=('compiler-cfg','system-dependencies')

def need(ok, code):
    if not ok: raise ValueError(code)

def canonical(x):
    return json.dumps(x, sort_keys=True, separators=(',', ':'), ensure_ascii=True, allow_nan=False).encode('ascii')

def root(x): return hashlib.sha256(canonical(x)).hexdigest()

def sha(path):
    from pathlib import Path
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def strict_json(s):
    def pairs(p):
        d={}
        for k,v in p:
            need(k not in d,'DUPLICATE_KEY');d[k]=v
        return d
    def bad(_): raise ValueError('NONFINITE_JSON')
    return json.loads(s,object_pairs_hook=pairs,parse_constant=bad)

def validate(q):
    need(type(q) is dict and set(q)=={'schema','id','domain','vertices','revisions','scope'},'GRAPH_SCHEMA')
    need(q['schema']==SCHEMA and q['domain'] in DOMAINS and q['scope']=='EXACT_DECLARED_FINITE_GRAPH','GRAPH_PROFILE')
    valid=lambda s:type(s) is str and re.fullmatch(r'[A-Za-z0-9_.-]{1,64}',s) is not None
    need(valid(q['id']),'ID')
    v=q['vertices'];need(type(v) is list and 1<=len(v)<=512 and all(valid(x) for x in v) and len(set(v))==len(v),'VERTEX_ROSTER')
    r=q['revisions'];need(type(r) is list and 1<=len(r)<=17,'REVISION_LIMIT')
    for edges in r:
        need(type(edges) is list and len(edges)<=16384,'EDGE_LIMIT')
        for e in edges:
            need(type(e) is list and len(e)==2 and all(type(i) is int and 0<=i<len(v) for i in e),'EDGE')
        need(edges==[list(e) for e in sorted(set(map(tuple,edges)))],'CANONICAL_EDGE_SET')
    return q

def adjacency(n,edges):
    a=[[] for _ in range(n)]
    for i,j in edges:a[i].append(j)
    return a

def bfs(adj,s):
    parents={s:None};pending=deque([s])
    while pending:
        u=pending.popleft()
        for v in adj[u]:
            if v not in parents:parents[v]=u;pending.append(v)
    return parents

def affected(old_rows,before,after):
    changed={a for a,b in set(map(tuple,before))^set(map(tuple,after))}
    return [i for i,row in enumerate(old_rows) if changed.intersection(row)]

def observation(q,frames):
    return {'schema':'mosaic.aclab.observation.v1','problem_root':root(q),'frames':frames,'authority_effect':'NONE'}

def independent(q):
    validate(q);frames=[];n=len(q['vertices'])
    for i,e in enumerate(q['revisions']):
        a=adjacency(n,e);rows=[sorted(bfs(a,s)) for s in range(n)]
        af=[] if i==0 else affected(frames[-1]['rows'],q['revisions'][i-1],e)
        frames.append({'rows':rows,'affected':af})
    return observation(q,frames)

def check(q,obs,expected_problem_root):
    need(root(validate(q))==expected_problem_root,'PROBLEM_PIN_MISMATCH')
    need(obs==independent(q),'OBSERVATION_MISMATCH')
    return {'standing':'EXACT_FINITE_CORRESPONDENCE','problem_root':expected_problem_root,'observation_root':root(obs),'authority_effect':'NONE'}

def features(q):
    validate(q);sources=[]
    for a,b in zip(q['revisions'],q['revisions'][1:]):sources.append(len({x for x,y in set(map(tuple,a))^set(map(tuple,b))}))
    n=len(q['vertices']);h=len(sources);m=max(sources,default=0)
    return {'roster_band':'64-128' if 64<=n<=128 else 'other','revision_band':'4-8' if 4<=h<=8 else 'other','edit_band':'local' if m<=2 else 'broad','vertices':n,'updates':h,'max_changed_sources':m}

def feature_key(q):
    f=features(q);return '/'.join(f[k] for k in ('roster_band','revision_band','edit_band'))

def query(q,revision,source,target):
    validate(q);n=len(q['vertices']);need(type(revision)is int and 0<=revision<len(q['revisions']),'REVISION')
    need(all(type(i)is int and 0<=i<n for i in (source,target)),'QUERY_VERTEX')
    parents=bfs(adjacency(n,q['revisions'][revision]),source)
    if target in parents:
        path=[];p=target
        while p is not None:path.append(p);p=parents[p]
        kind='PATH';witness=path[::-1]
    else:kind='CLOSED_CUT';witness=sorted(parents)
    r={'schema':'mosaic.aclab.query-witness.v1','problem_root':root(q),'revision':revision,'source':source,'target':target,'kind':kind,'witness':witness,'authority_effect':'NONE'}
    return r

def verify_query(q,r,expected_problem_root,expected_witness_root):
    validate(q);need(root(q)==expected_problem_root and root(r)==expected_witness_root,'QUERY_PIN')
    need(type(r)is dict and set(r)=={'schema','problem_root','revision','source','target','kind','witness','authority_effect'} and r['schema']=='mosaic.aclab.query-witness.v1' and r['problem_root']==expected_problem_root and r['authority_effect']=='NONE','QUERY_SCHEMA')
    rev,s,t,w=r['revision'],r['source'],r['target'],r['witness'];n=len(q['vertices']);need(type(rev)is int and 0<=rev<len(q['revisions']),'REVISION')
    need(all(type(i)is int and 0<=i<n for i in (s,t)) and type(w)is list and 1<=len(w)<=n and all(type(i)is int and 0<=i<n for i in w) and len(set(w))==len(w),'WITNESS_ROSTER')
    edges=set(map(tuple,q['revisions'][rev]));kind=r['kind']
    if kind=='PATH':need(w[0]==s and w[-1]==t and all(e in edges for e in zip(w,w[1:])),'PATH_INVALID')
    elif kind=='CLOSED_CUT':
        z=set(w);need(s in z and t not in z and all(a not in z or b in z for a,b in edges),'CUT_INVALID')
    else:raise ValueError('WITNESS_KIND')
    return {'standing':'CHECKED_PATH' if kind=='PATH' else 'CHECKED_NONREACHABILITY_IN_DECLARED_GRAPH','witness_root':expected_witness_root,'authority_effect':'NONE'}
