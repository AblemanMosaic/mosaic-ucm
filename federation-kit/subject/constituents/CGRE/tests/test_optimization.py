import unittest,random,json,itertools
from mosaic_cgre import runtime as rt, optimized as opt
from mosaic_cgre.model import Refusal,shape
from test_runtime import subject,model,guards
from test_contracts import cli

def enumerate_matches(matcher,g,ins,limit):
    b=rt.Budget(limit);rows=[];held=False
    try:
        for a in matcher(g,ins,b):rows.append(a)
    except rt.Held:held=True
    return rows,b.used,held

def random_case(r):
    ns={f'n{i}':r.choice(['A','B']) for i in range(r.randrange(1,9))};edges=[[x,l,y] for x in ns for y in ns for l in ['e','f'] if r.random()<.2];vs=[[f'v{i}',r.choice(['A','B'])] for i in range(r.randrange(0,5))];req=[[x,l,y] for x,_ in vs for y,_ in vs for l in ['e','f'] if r.random()<.18];return {'nodes':ns,'edges':sorted(edges)},{'variables':vs,'require_edges':req}
class Optimization(unittest.TestCase):
    def test_d01_match_order_budget(self):
        r=random.Random(437);count=0
        for i in range(160):
            g,ins=random_case(r)
            for limit in (0,1,2,5,12,50,1000):
                self.assertEqual(enumerate_matches(rt.matchings,g,ins,limit),enumerate_matches(opt.IndexedMatcher(),g,ins,limit));count+=1
        self.assertEqual(count,1120)
    def test_d02_plan(self):
        for m,t in [(model(),'C'),(model('counter'),'pc:halt')]:
            q=dict(subject(m),goal_type=t);self.assertEqual(rt.search(q,True),opt.plan(q))
    def test_d03_guard_topology(self):
        for b in (8,128):
            q=dict(subject(guards=guards(8,b)),goal_type='C');self.assertEqual(rt.topology(q),opt.topology(q))
    def test_d04_cutoffs(self):
        for key,limits in [('steps',(0,1,2)),('states',(1,2,3)),('match_candidates',(1,2,3,4,5))]:
            for v in limits:
                m=model();m['limits'][key]=v;q=dict(subject(m),goal_type='C');self.assertEqual(rt.topology(q),opt.topology(q))
    def test_d05_memo_exact(self):
        g={'nodes':{'a':'A','b':'B'},'edges':[['a','e','b']]};i={'variables':[['x','A'],['y','B']],'require_edges':[['x','e','y']]};memo=opt.MatchMemo();a=enumerate_matches(memo,g,i,100);a[0][0]['x']='bad';self.assertEqual(enumerate_matches(memo,g,i,100),enumerate_matches(rt.matchings,g,i,100));self.assertEqual(memo.hits,1);self.assertEqual(enumerate_matches(memo,g,i,1),enumerate_matches(rt.matchings,g,i,1));self.assertEqual(memo.hits,1)
    def test_d06_memo_change(self):
        g={'nodes':{'a':'A','b':'B'},'edges':[['a','e','b']]};i={'variables':[['x','A'],['y','B']],'require_edges':[['x','e','y']]};memo=opt.MatchMemo();enumerate_matches(memo,g,i,100);g['edges']=[];self.assertEqual(enumerate_matches(memo,g,i,100),enumerate_matches(rt.matchings,g,i,100));self.assertEqual(memo.hits,0)
    def test_d07_all_small_graph_patches(self):
        # All 64 loop-free directed graphs on 3 vertices, all ordered pairs.
        es=[(a,b) for a in range(3) for b in range(3) if a!=b];graphs=[{e for i,e in enumerate(es) if mask>>i&1} for mask in range(64)]
        oracles=[opt.Reachability(3,g).opens() for g in graphs]
        for g in graphs:
            r=opt.Reachability(3,g)
            for j,h in enumerate(graphs):
                r.patch(h);self.assertEqual(r.opens(),oracles[j]);r.patch(g)
    def test_d08_random_graph_patches(self):
        r=random.Random(991);n=24;e=set();x=opt.Reachability(n,e)
        for k in range(300):
            for j in range(4):e^={(r.randrange(n),r.randrange(n))}
            x.patch(e);self.assertEqual(x.opens(),opt.Reachability(n,e).opens())
    def test_d09_local_invalidation(self):
        r=opt.Reachability(6,[(0,1),(1,2),(3,4)]);self.assertEqual(r.patch([(0,1),(1,2),(3,4),(4,5)]),[3,4]);self.assertEqual(r.opens()[3],[3,4,5]);self.assertEqual(r.patch(r.edges),[])
    def test_d10_invalid_vertex(self):
        with self.assertRaisesRegex(Refusal,'EDGE_VERTEX'):opt.Reachability(3,[(0,3)])
    def test_d11_parallel_preview(self):
        q=dict(subject(),actions=[{'rule':'adapt','match':{'x':'start'}},{'rule':'finish','match':{'x':'start'}},{'rule':'adapt','match':{'x':'missing'}}],workers=1);a=opt.preview_batch(q);q['workers']=4;self.assertEqual(a,opt.preview_batch(q));self.assertEqual([r['reason'] for r in a['rows']],['OK','INACTIVE_RULE','MATCH_TYPE']);self.assertEqual(rt.inspect(subject())['state_root'],a['source_root'])
    def test_d12_cli(self):
        q=dict(subject(),goal_type='C');c,r=cli('opt-plan','--input','-',input=json.dumps(q));self.assertEqual(c,0);self.assertEqual(r['result'],rt.search(q,True));c,r=cli('opt-topology','--input','-',input=json.dumps(q));self.assertEqual(c,0);self.assertEqual(r['result'],rt.topology(q));c,r=cli('reachability-patch','--input','-',input=json.dumps({'vertices':3,'before':[[0,1]],'after':[[0,1],[1,2]]}));self.assertEqual(c,0);self.assertEqual(r['result']['recomputed'],[0,1]);c,r=cli('preview-batch','--input','-',input=json.dumps(dict(subject(),actions=[{'rule':'adapt','match':{'x':'start'}}],workers=2)));self.assertEqual(c,0);self.assertEqual(r['result']['rows'][0]['standing'],'PREVIEW_ONLY')
    def test_d13_preview_budget(self):
        m=model();m['limits']['match_candidates']=1;q=dict(subject(m),actions=[{'rule':'adapt','match':{'x':'start'}}],workers=1)
        with self.assertRaisesRegex(Refusal,'MATCH_BUDGET'):opt.preview_batch(q)
