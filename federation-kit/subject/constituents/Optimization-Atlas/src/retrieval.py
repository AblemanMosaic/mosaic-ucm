"""Bounded metadata retrieval: same documents, explicit ranking and screen budgets."""
import math,re,struct,statistics
from core import canonical,need,now,read,ROOT
METHODS=('OVERLAP','BM25_BINARY','HYBRID')
def terms(q):return set(re.findall(r'[a-z0-9]+',q.lower()))
class Index:
    def __init__(self,directory):
        self.rows=sorted((r for r in directory if r['kind']=='MOTIF'),key=lambda r:r['key']);need(0<len(self.rows)<=64,'BITSET_PROFILE_LIMIT')
        self.keys=[r['key'] for r in self.rows];self.docs=[set(r['terms']) for r in self.rows];self.avg=sum(map(len,self.docs))/len(self.docs);self.masks={}
        for i,d in enumerate(self.docs):
            for t in d:self.masks[t]=self.masks.get(t,0)|(1<<i)
        self.idf={t:math.log1p((len(self.rows)-m.bit_count()+.5)/(m.bit_count()+.5)) for t,m in self.masks.items()}
        self.norm=[2.2/(1+1.2*(.25+.75*len(d)/self.avg)) for d in self.docs]
        self.postings=self.lists()
    def packed(self):return b''.join(struct.pack('<H',len(t.encode()))+t.encode()+struct.pack('<Q',m) for t,m in sorted(self.masks.items()))
    def lists(self):return {t:[i for i in range(len(self.keys)) if m>>i&1] for t,m in sorted(self.masks.items())}
    def rank(self,q,method):
        scores={}
        for t in sorted(terms(q)):
            m=self.masks.get(t,0)
            while m:
                bit=m&-m;i=bit.bit_length()-1;m^=bit;scores[i]=scores.get(i,0)+(1 if method=='OVERLAP' else self.idf[t]*self.norm[i])
        return [self.keys[i] for i in sorted(scores,key=lambda i:(-scores[i],self.keys[i]))]
    def reference(self,q,method):
        scores={}; qterms=terms(q)
        for i,d in enumerate(self.docs):
            hits=sorted(qterms&d)
            if hits:scores[self.keys[i]]=sum(1 if method=='OVERLAP' else self.idf[t]*self.norm[i] for t in hits)
        return sorted(scores,key=lambda k:(-scores[k],k))
    def list_rank(self,q,method):
        scores={}
        for t in sorted(terms(q)):
            for i in self.postings.get(t,()):
                scores[i]=scores.get(i,0)+(1 if method=='OVERLAP' else self.idf[t]*self.norm[i])
        return [self.keys[i] for i in sorted(scores,key=lambda i:(-scores[i],self.keys[i]))]
    def verify(self):
        p=self.packed();i=0;rows={}
        while i<len(p):
            n=struct.unpack_from('<H',p,i)[0];i+=2;t=p[i:i+n].decode();i+=n;rows[t]=struct.unpack_from('<Q',p,i)[0];i+=8
        need(rows==self.masks,'PACKED_INVERSE');need(all([i for i,d in enumerate(self.docs) if k in d]==v for k,v in self.lists().items()),'POSTINGS_ORACLE')

def navigation(graph):
    nodes=graph['nodes'];idx={(r['kind'],r['key']):i for i,r in enumerate(nodes)};adj=[[] for _ in nodes]
    for a,b in graph['navigation_edges']:adj[a].append(b)
    out={}
    for (kind,k),i in idx.items():
        if kind!='MOTIF':continue
        visited={i};front={i}
        for _ in range(2):front={v for u in front for v in adj[u]}-visited;visited|=front
        out[k]=sorted(nodes[v]['key'] for v in visited if nodes[v]['kind']=='MOTIF' and v!=i)
    return out

def rank(ix,nav,q,method,k):
    need(method in METHODS and type(k) is int and 1<=k<=54,'SEARCH_PROFILE')
    base=ix.rank(q,'OVERLAP' if method=='OVERLAP' else 'BM25_BINARY')
    if method!='HYBRID' or not base:return base[:k]
    prefix=base[:max(1,k//2)];positions={v:i for i,v in enumerate(base)};n=sorted({v for u in prefix[:2] for v in nav.get(u,[])}-set(prefix),key=lambda v:(positions.get(v,len(base)),v))
    return list(dict.fromkeys(prefix+n[:min(2,k-len(prefix))]+base+n))[:k]

def qualify(s,store):
    start=now();ix=Index(store.directory);index_ns=now()-start;ix.verify()
    start=now();g,_,_=s.d.projection(store);nav=navigation(g);graph_ns=now()-start
    specs=read(ROOT/'data/queries.json');rows=[];checks=0
    for spec in specs:
        ctx=s.d.context(spec['id'],spec['domain']);q=spec['query'];rel=set(spec['relevant']);need(rel<=set(ix.keys),'RELEVANCE_ROSTER')
        for method in METHODS[:2]:need(ix.rank(q,method)==ix.reference(q,method)==ix.list_rank(q,method),'RANK_ORACLE');checks+=1
        for k in (4,8):
            trialmap={m:[] for m in METHODS};results={}
            for t in range(5):
                for method in METHODS[t%3:]+METHODS[:t%3]:
                    a=now();order=rank(ix,nav,q,method,k);rank_ns=now()-a;checked=[];fetch=screen=0
                    for key in order:
                        a=now();r=store.by_id('MOTIF',key);fetch+=now()-a;a=now();v=s.screen(store,key,ctx,record=r);screen+=now()-a
                        checked.append({'key':key,'record_root':r['root'],'screen_root':v['root'],'truth':v['truth'],'open_obligations':len(v['S_obligations'])})
                    result={'order':order,'hits':len(set(order)&rel),'screens':len(order),'checked':checked};need(method not in results or results[method]==result,'NONDETERMINISTIC');results[method]=result;trialmap[method].append({'ranking_ns':rank_ns,'fetch_ns':fetch,'screen_ns':screen,'total_ns':rank_ns+fetch+screen})
            for m in METHODS:rows.append({'id':spec['id'],'split':spec['split'],'budget':k,'method':m,'relevant_count':len(rel),'relevant':sorted(rel),'result':results[m],'trials':trialmap[m],'median_total_ns':int(statistics.median([x['total_ns'] for x in trialmap[m]]))})
    matched=[]
    for spec in specs:
        for k in (4,8):
            vv=[x for x in rows if x['id']==spec['id'] and x['budget']==k];n=min(x['result']['screens'] for x in vv);matched.append({'id':spec['id'],'budget':k,'matched_screens':n,'hits':{x['method']:len(set(x['result']['order'][:n])&set(spec['relevant'])) for x in vv}})
    # Fair ranking-only comparison with the same query sequence and result identity.
    micro=[]
    for mode,lookup in [('scan',ix.reference),('list_posting',ix.list_rank),('bitset_posting',ix.rank)]:
        times=[]
        for _ in range(5):
            start=now()
            for j in range(40):
                for spec in specs:
                    lookup(spec['query'],'BM25_BINARY')
            times.append(now()-start)
        micro.append({'mode':mode,'queries_per_trial':40*len(specs),'trials_ns':times,'median_ns':int(statistics.median(times))})
    return {'legend_root':store.meta['root'],'fixtures':specs,'rows':rows,'matched_prefix':matched,'rank_micro':micro,'index':{'terms':len(ix.masks),'rank_oracle_checks':checks,'packed_bytes':len(ix.packed()),'json_list_bytes':len(canonical(ix.lists())),'index_setup_ns':index_ns,'graph_setup_ns':graph_ns,'native_graph_nodes':len(g['nodes']),'scope':'motif-only derived index; not full delivered metadata; setup includes list and bitset representations'},'standing':'AUTHORED_NOT_BLIND'}
