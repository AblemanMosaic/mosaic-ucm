# Generated from pinned CGRE optimized.py Reachability class.
# Only the fixed graph receiver is exposed; full CGRE is not migrated.
def need(ok, code):
    if not ok: raise ValueError(code)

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
