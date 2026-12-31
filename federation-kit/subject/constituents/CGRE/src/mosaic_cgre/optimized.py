"""Bounded, deterministic local optimization. No authority or evidence reuse grant."""
from bisect import bisect_left
from collections import defaultdict, OrderedDict
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from . import runtime as rt
from .model import canonical, need, shape, digest

class IndexedMatcher:
    """Prune by adjacency but charge the exact reference candidate-work units.
    Keep the original variable/node order, including cutoffs at skipped candidates."""
    def __init__(self): self.probes=0; self.index_lookups=0
    def __call__(self,g,ins,budget):
        by=defaultdict(list); out=defaultdict(set); inc=defaultdict(set); edges=set(map(tuple,g['edges']))
        for n,t in sorted(g['nodes'].items()):by[t].append(n)
        for a,l,b in edges:out[a,l].add(b);inc[l,b].add(a)
        vs=ins['variables']; incident=defaultdict(list)
        for x,l,y in ins['require_edges']:
            incident[x].append((x,l,y))
            if y!=x:incident[y].append((x,l,y))
        def go(i,a,used):
            if i==len(vs):yield dict(a);return
            v,t=vs[i];ns=by[t]; constraints=[]
            for x,l,y in incident[v]:
                if x==v and y in a:constraints.append(inc[l,a[y]]);self.index_lookups+=1
                elif y==v and x in a:constraints.append(out[a[x],l]);self.index_lookups+=1
            if constraints:
                possible=set(min(constraints,key=len))
                for c in constraints:possible.intersection_update(c)
                candidates=[]
                for n in possible:
                    j=bisect_left(ns,n)
                    if j<len(ns) and ns[j]==n:candidates.append((j,n))
                candidates.sort()
            else:candidates=enumerate(ns)
            cursor=0
            for j,n in candidates:
                charge(j-cursor+1);cursor=j+1;self.probes+=1
                if n in used:continue
                a[v]=n
                if all(x not in a or y not in a or (a[x],l,a[y]) in edges for x,l,y in incident[v]):yield from go(i+1,a,used|{n})
                del a[v]
            charge(len(ns)-cursor)
        def charge(n):
            if n>budget.limit-budget.used:
                budget.spend(budget.limit-budget.used);budget.spend(1)
            else:budget.spend(n)
        yield from go(0,{},set())

class MatchMemo:
    """Process-local exact input cache for completed match enumeration only.
    No cached result can authorize an action. Charge original logical budget."""
    def __init__(self,matcher=None):self.matcher=matcher or IndexedMatcher();self.cache=OrderedDict();self.hits=0
    def __call__(self,g,ins,budget):
        key=canonical([g,ins,budget.limit-budget.used]); start=budget.used
        if key in self.cache:
            self.hits+=1;rows,total=self.cache[key];self.cache.move_to_end(key)
            for a,offset in rows:budget.spend(start+offset-budget.used);yield deepcopy(a)
            budget.spend(start+total-budget.used);return
        rows=[];eligible=len(key)<=65536
        for a in self.matcher(g,ins,budget):
            if eligible:
                rows.append((deepcopy(a),budget.used-start))
                if len(rows)>256:eligible=False;rows=[]
            yield a
        if eligible and len(canonical(rows))<=65536:
            self.cache[key]=(rows,budget.used-start)
            if len(self.cache)>8:self.cache.popitem(last=False)

def plan(req):return rt.search(req,True,matcher=IndexedMatcher())
def topology(req):return rt.topology(req,matcher=IndexedMatcher())

class Reachability:
    """Fixed vertex roster, exact directed edge-set updates, reflexive closure.
    Recompute old ancestors of every changed source; all other rows unchanged."""
    def __init__(self,n,edges):
        need(type(n)is int and 0<=n<=512,'VERTEX_LIMIT');self.n=n;self.edges=self._validate(edges);self.rows=self._all(self.edges,range(n))
    def _validate(self,edges):
        result=set()
        for a,b in edges:
            need(type(a)is int and type(b)is int and 0<=a<self.n and 0<=b<self.n,'EDGE_VERTEX');result.add((a,b))
        return result
    def _all(self,edges,origins):
        adj=[set() for _ in range(self.n)]
        for a,b in edges:adj[a].add(b)
        result={}
        for a in origins:
            seen={a};todo=[a]
            while todo:
                for b in adj[todo.pop()]-seen:seen.add(b);todo.append(b)
            result[a]=seen
        return result
    def patch(self,edges):
        e=self._validate(edges);sources={a for a,b in self.edges^e};affected=[i for i in range(self.n) if self.rows[i]&sources]
        self.rows.update(self._all(e,affected));self.edges=e;return affected
    def opens(self):return [sorted(self.rows[i]) for i in range(self.n)]

def reachability_patch(q):
    shape('reachability-patch-request',q);n=q['vertices'];old=Reachability(n,q['before']);before=old.opens();affected=old.patch(q['after']);after=old.opens()
    return {'before_root':digest([n,sorted(old._validate(q['before']))]),'after_root':digest([n,sorted(old.edges)]),'before_open_sets':before,'after_open_sets':after,'recomputed':affected,'reused':[i for i in range(n) if i not in affected],'scope':'EXPLICIT_FIXED_VERTEX_GRAPH','authority_effect':'NONE'}

def preview_batch(q):
    shape('preview-batch-request',q);e,m=rt.bind(q);s=rt.initial(m);certs=rt.guard_records(e,m);need(sum(1+len(a['match']) for a in q['actions'])<=m['limits']['match_candidates'],'MATCH_BUDGET')
    def run(a):
        out,standing,reason,_=rt.step(e,m,s,a,certs)
        return {'action':a,'standing':'PREVIEW_ONLY' if standing=='APPLIED' else 'HELD','reason':reason,'candidate_root':digest(out)}
    # Threads evaluate alternatives against one immutable snapshot, not commits.
    with ThreadPoolExecutor(max_workers=q['workers']) as pool:rows=list(pool.map(run,q['actions']))
    return {'source_root':digest(s),'rows':rows,'scope':'INDEPENDENT_SNAPSHOT_PREVIEWS_NOT_COMMITS','authority_effect':'NONE'}
