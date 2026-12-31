"""Finite typed directed simple relational rewriting. Pure host reference.
No global spatial coordinates, mutable policy operations or ambient effects.
"""
import hashlib
import json
from collections import Counter
from itertools import permutations, product

class Refusal(ValueError):
    pass

def need(condition, code):
    if not condition:
        raise Refusal(code)

def encode(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=True, allow_nan=False).encode('ascii')

def digest(value):
    return hashlib.sha256(encode(value)).hexdigest()

def graph(nodes, edges=()):
    return {'nodes': dict(nodes), 'edges': [list(e) for e in sorted(map(tuple, edges))]}

def name(x):
    return isinstance(x, str) and bool(x)

def keys(x, expected):
    return isinstance(x, dict) and set(x) == set(expected)

def tick(cost, key, n=1):
    if cost is not None:
        cost[key] += n

def validate_graph(s, c, cost=None, invariant=True):
    need(keys(s, ('nodes','edges')), 'GRAPH_SCHEMA')
    nodes, edges = s['nodes'], s['edges']
    need(isinstance(nodes, dict) and isinstance(edges,list), 'GRAPH_SCHEMA')
    for n,t in nodes.items():
        tick(cost,'validation_nodes')
        need(name(n) and name(t) and t in c['types'], 'NODE_TYPE')
    seen=set()
    for e in edges:
        tick(cost,'validation_edges')
        need(isinstance(e,list) and len(e)==3 and all(map(name,e)), 'EDGE_SCHEMA')
        a,l,b=e
        need(a in nodes and b in nodes, 'DANGLING_EDGE')
        need(l in c['relations'] and [nodes[a],nodes[b]] in c['relations'][l], 'RELATION_TYPE')
        need(tuple(e) not in seen, 'DUPLICATE_EDGE')
        seen.add(tuple(e))
    need(edges==sorted(edges), 'EDGE_ORDER')
    if invariant and c['profile']=='counter':
        counter_observe(s,c,cost)
    return True

def counter_observe(s,c,cost=None):
    nodes=s['nodes']; edges=s['edges']; by_type={}
    for n,t in nodes.items():
        tick(cost,'invariant_node_scans')
        by_type.setdefault(t,[]).append(n)
    pcs=[(t[3:],n) for t,ns in by_type.items() if t.startswith('pc:') for n in ns]
    need(len(pcs)==1 and pcs[0][0] in c['pc_labels'], 'COUNTER_PC')
    counts=[]; used=set()
    index={}
    for a,l,b in edges:
        tick(cost,'invariant_edge_scans')
        index.setdefault((a,l),[]).append(b)
    for k in ('A','B'):
        roots=by_type.get('root:'+k,[])
        need(len(roots)==1,'COUNTER_ROOT')
        root=roots[0]; cells=set(by_type.get('cell:'+k,[]))
        targets=index.get((root,'top'),[])
        need(len(targets)==1,'COUNTER_TOP')
        cur=targets[0]; visited=set(); used.add((root,'top',cur))
        while cur!=root:
            tick(cost,'invariant_chain_steps')
            need(cur in cells and cur not in visited,'COUNTER_CHAIN')
            visited.add(cur)
            nexts=index.get((cur,'prev'),[])
            need(len(nexts)==1,'COUNTER_PREV')
            nxt=nexts[0]; used.add((cur,'prev',nxt)); cur=nxt
        need(visited==cells,'COUNTER_ORPHAN')
        counts.append(len(visited))
    need(used==set(map(tuple,edges)), 'COUNTER_EXTRA_EDGE')
    need(len(nodes)==3+sum(counts), 'COUNTER_EXTRA_NODE')
    return (pcs[0][0],*counts)

def validate_constitution(c):
    need(keys(c,('version','profile','types','relations','pc_labels','halt_labels','rules','allowed')), 'CONSTITUTION_SCHEMA')
    need(c['version']=='CRC-R0-B1' and c['profile'] in ('graph','counter'), 'CONSTITUTION_PROFILE')
    for k in ('types','pc_labels','halt_labels','allowed'):
        v=c[k]; need(isinstance(v,list) and all(map(name,v)) and v==sorted(set(v)), 'CONSTITUTION_LIST:'+k)
    need(isinstance(c['relations'],dict),'CONSTITUTION_RELATIONS')
    for l,pairs in c['relations'].items():
        need(name(l) and isinstance(pairs,list) and all(isinstance(p,list) and len(p)==2 and all(name(t) and t in c['types'] for t in p) for p in pairs),'CONSTITUTION_RELATIONS')
        need(pairs==[list(p) for p in sorted(set(map(tuple,pairs)))],'CONSTITUTION_RELATION_ORDER')
    need(set(c['halt_labels'])<=set(c['pc_labels']),'HALT_LABELS')
    if c['profile']=='counter':
        need(set(c['types'])=={'root:A','root:B','cell:A','cell:B'}|{'pc:'+p for p in c['pc_labels']} and c['relations']==counter_signature(),'COUNTER_SIGNATURE')
    else:
        need(not c['pc_labels'] and not c['halt_labels'],'GRAPH_CONTROL_LABELS')
    need(isinstance(c['rules'],dict) and set(c['allowed'])<=set(c['rules']),'RULE_AUTHORITY')
    for r,rule in c['rules'].items():
        need(name(r) and keys(rule,('lhs','rhs')),'RULE_SCHEMA')
        for g in (rule['lhs'],rule['rhs']): validate_graph(g,c,invariant=False)
        a,b=rule['lhs']['nodes'],rule['rhs']['nodes']
        need(all(a[v]==b[v] for v in a.keys()&b.keys()),'INTERFACE_TYPE')
    return True

def counter_signature():
    return {'top':sorted([['root:'+k,t+':'+k] for k in ('A','B') for t in ('root','cell')]), 'prev':sorted([['cell:'+k,t+':'+k] for k in ('A','B') for t in ('root','cell')])}

def constitution(types,relations,rules,allowed=None,profile='graph',pc_labels=(),halt_labels=()):
    c={'version':'CRC-R0-B1','profile':profile,'types':sorted(set(types)), 'relations':{k:[list(p) for p in sorted(set(map(tuple,v)))] for k,v in relations.items()},'rules':rules,'allowed':sorted(rules if allowed is None else allowed),'pc_labels':sorted(pc_labels),'halt_labels':sorted(halt_labels)}
    validate_constitution(c); return c

def matches(s,rule,cost=None):
    """Exhaustive injective typed positive pattern matching; prune bound edges."""
    lhs=rule['lhs']; nodes=s['nodes']; es=set(map(tuple,s['edges'])); variables=sorted(lhs['nodes']); idx={}
    tick(cost,'match_index_edges',len(es))
    for n,t in sorted(nodes.items()):
        tick(cost,'match_index_nodes'); idx.setdefault(t,[]).append(n)
    def visit(i,m,used):
        if i==len(variables):
            tick(cost,'matches_found'); yield dict(m); return
        v=variables[i]
        for n in idx.get(lhs['nodes'][v],[]):
            tick(cost,'match_candidates')
            if n in used: continue
            m[v]=n; valid=True
            for a,l,b in lhs['edges']:
                if a in m and b in m:
                    tick(cost,'match_edge_checks')
                    if (m[a],l,m[b]) not in es: valid=False; break
            if valid: yield from visit(i+1,m,used|{n})
            del m[v]
    yield from visit(0,{},set())

def rewrite(s,rule,match,cost=None):
    """Shared raw rewriting kernel. Structural checks, but no policy or global invariant."""
    lhs,rhs=rule['lhs'],rule['rhs']; ln,rn=lhs['nodes'],rhs['nodes']
    need(isinstance(match,dict) and set(match)==set(ln) and all(map(name,match.values())) and len(set(match.values()))==len(match),'MATCH_DOMAIN')
    nodes=dict(s['nodes']); es=set(map(tuple,s['edges']))
    tick(cost,'copy_nodes',len(nodes)); tick(cost,'copy_edges',len(es))
    for v,n in match.items():
        tick(cost,'explicit_match_nodes'); need(nodes.get(n)==ln[v],'MATCH_TYPE')
    before={(match[a],l,match[b]) for a,l,b in lhs['edges']}
    tick(cost,'explicit_match_edges',len(before)); need(before<=es,'MATCH_EDGE')
    deleted={match[v] for v in ln.keys()-rn.keys()}
    # Remove matched LHS edges; RHS re-adds preserved edges. Reject residual dangling edges.
    rest=es-before
    for a,l,b in rest:
        tick(cost,'dangling_checks'); need(a not in deleted and b not in deleted,'DELETE_DANGLING')
    full=dict(match); fresh={}; occupied=set(nodes); serial=0
    for v in sorted(rn.keys()-ln.keys()):
        while True:
            n='n'+str(serial); serial+=1; tick(cost,'allocation_probes')
            if n not in occupied: break
        fresh[v]=n; full[v]=n; occupied.add(n); tick(cost,'allocations')
    for n in deleted: del nodes[n]; tick(cost,'deletions')
    for v,t in rn.items(): nodes[full[v]]=t
    after={(full[a],l,full[b]) for a,l,b in rhs['edges']}
    return graph(nodes,rest|after),fresh

GENESIS='0'*64
class Engine:
    """Policy pinned at construction; receipts attest transitions, not external authority."""
    def __init__(self,c):
        validate_constitution(c); self._constitution=encode(c); self.constitution_hash=hashlib.sha256(self._constitution).hexdigest()
    @property
    def constitution(self): return json.loads(self._constitution)
    def choices(self,s,cost=None,governed=True):
        c=self.constitution
        if governed: validate_graph(s,c,cost)
        for r in c['allowed'] if governed else sorted(c['rules']):
            tick(cost,'rule_scans')
            for m in matches(s,c['rules'][r],cost): yield r,m
    def step(self,s,r,m,seq=0,prev=GENESIS,cost=None):
        c=self.constitution; validate_graph(s,c,cost)
        need(r in c['allowed'],'RULE_NOT_AUTHORIZED')
        need(type(seq) is int and seq>=0 and isinstance(prev,str) and len(prev)==64 and all(ch in '0123456789abcdef' for ch in prev),'RECEIPT_LINK')
        out,fresh=rewrite(s,c['rules'][r],m,cost); validate_graph(out,c,cost)
        b1,b2=encode(s),encode(out); tick(cost,'state_hash_bytes',len(b1)+len(b2))
        body={'seq':seq,'prev':prev,'constitution':self.constitution_hash,'rule':r,'match':dict(m),'fresh':fresh,'before':hashlib.sha256(b1).hexdigest(),'after':hashlib.sha256(b2).hexdigest()}
        b=encode(body); tick(cost,'receipt_hash_bytes',len(b))
        return out,dict(body,receipt=hashlib.sha256(b).hexdigest())

def equivalent(a,b):
    """Exact type-preserving graph isomorphism; factorial worst-case (small research graphs)."""
    if Counter(a['nodes'].values())!=Counter(b['nodes'].values()) or len(a['edges'])!=len(b['edges']): return False
    types=sorted(set(a['nodes'].values())); groups=[[n for n,t in a['nodes'].items() if t==k] for k in types]; targets=[[n for n,t in b['nodes'].items() if t==k] for k in types]
    ae=a['edges']; be=set(map(tuple,b['edges']))
    for ps in product(*(permutations(g) for g in targets)):
        m={x:y for group,p in zip(groups,ps) for x,y in zip(group,p)}
        if {(m[x],l,m[y]) for x,l,y in ae}==be: return True
    return False
