"""Ordinary scheduling contract tests. No native dispatch in unit suite."""
import unittest
import scheduler as s
import native_federation as nf
import bootstrap as b

class SchedulerTests(unittest.TestCase):
    def test_waves(self):
        n=[{'id':'d','depends_on':['b','c']},{'id':'b','depends_on':['a']},{'id':'a','depends_on':[]},{'id':'c','depends_on':[]}]
        _,_,r=s.order(n,s.reference);self.assertEqual([x['id'] for x in r],['a','c','b','d'])
    def test_empty(self):self.assertEqual(s.decoded(s.reference(s.MAGIC+s.words(0,0))),())
    def test_64_nodes(self):
        self.assertEqual(s.decoded(s.reference(s.MAGIC+s.words(0,64,*([0]*64)))),tuple(range(64)))
    def test_cycle(self):self.assertEqual(s.reference(s.MAGIC+s.words(0,2,2,1))['status'],'REFUSED')
    def test_outside_mask(self):self.assertEqual(s.reference(s.MAGIC+s.words(0,1,2))['status'],'REFUSED')
    def test_duplicate_ids(self):
        with self.assertRaises(ValueError):s.order_request([{'id':'x','depends_on':[]}]*2)
    def test_unknown_dep(self):
        with self.assertRaises(ValueError):s.order_request([{'id':'x','depends_on':['y']}])
    def test_hold_precedence(self):
        n={'effect':'EXTERNAL_AUTHORITY','depends_on':['a','b']};self.assertEqual(s.gate(n,{'a':{'status':'MATCHED'},'b':{'status':'HELD'}},s.reference)[2:],(4,['b']))
    def test_external_never_dispatched(self):
        for e in ('EXTERNAL_AUTHORITY','EXTERNAL_EFFECT','DELEGATED_DISPOSABLE_UGK_FIXTURE','UNKNOWN'):
            self.assertNotEqual(s.gate({'effect':e,'depends_on':[]},{},s.reference)[2],1)
    def test_dependency_states(self):
        for state in s.STATES:
            g=s.gate({'effect':'READ_ONLY','depends_on':['a']},{'a':{'status':state}},s.reference)
            self.assertEqual(g[2],1 if state=='MATCHED' else 4)
    def test_gate_64_bit(self):
        self.assertEqual(s.decoded(s.reference(s.MAGIC+s.words(1,64,0,*([1]*63),5))),(4,1<<63))
    def test_scope(self):self.assertEqual(nf.BOUND['authority_effect'],'NONE');self.assertEqual(len(b.HOLDS),14)
    def test_composition_refusal(self):
        nodes=[b.make_node('a','test',{},0),b.make_node('b','test',{},0,('a',)),b.make_node('c','test',{},0,effect='EXTERNAL_AUTHORITY'),b.make_node('d','test',{},0,('c',))]
        p={'plan_root':'test','nodes':nodes};start={**nf.w.start_record(p),'scheduler':'HOSTED_HLIR'};seen=[]
        def dispatch(n,*args):seen.append(n['id']);return {**nf.base(n),'status':'DISAGREED'}
        rows,trace=nf.compose(p,start,s.reference,dispatch,None,quiet=True);self.assertEqual(seen,['a']);self.assertEqual([r['status'] for r in rows],['DISAGREED','HELD','DEPENDENCY_HELD','DEPENDENCY_HELD']);self.assertEqual(sum(t.get('provider_dispatched',False) for t in trace),1)
    def test_kernel_refusal_stops_before_dispatch(self):
        p={'plan_root':'test','nodes':[b.make_node('a','test',{},0)]};start={**nf.w.start_record(p),'scheduler':'HOSTED_HLIR'};seen=[]
        with self.assertRaises(ValueError):nf.compose(p,start,lambda _: {'status':'REFUSED','reason':'REQUIRE'},lambda *a:seen.append(a),None,quiet=True)
        self.assertEqual(seen,[])
