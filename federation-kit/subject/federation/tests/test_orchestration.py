import unittest
import orchestrate as o

class OrchestrationTests(unittest.TestCase):
    def test_routes(self):
        r=o.registry();self.assertEqual(len(r['providers']),12);self.assertEqual(set(r['goorrt']),{'B-GOML','B-GSOL','B-MCIR','B-CAR'})
        self.assertEqual(r['authority_effect'],'NONE')
        self.assertTrue(all(v['adapter']=='held' for v in r['providers'].values() if v['effect']=='EXTERNAL_REVERSIBLE'))
    def test_order(self):
        ns=[{'id':'c','depends_on':['b']},{'id':'a','depends_on':[]},{'id':'b','depends_on':['a']}]
        self.assertEqual([n['id'] for n in o.topological(ns)],['a','b','c'])
        self.assertEqual(o.topological(ns),o.topological(list(reversed(ns))))
    def test_cycle(self):
        with self.assertRaisesRegex(ValueError,'CYCLE'):o.topological([{'id':'a','depends_on':['b']},{'id':'b','depends_on':['a']}])
    def test_missing_dependency(self):
        with self.assertRaisesRegex(ValueError,'BAD_DEPENDENCY'):o.topological([{'id':'a','depends_on':['b']}])
    def test_duplicate_node(self):
        with self.assertRaisesRegex(ValueError,'DUPLICATE_NODE'):o.topological([{'id':'a','depends_on':[]},{'id':'a','depends_on':[]}])
    def test_types(self):
        self.assertFalse(o.exact(True,1));self.assertFalse(o.exact(False,0));self.assertFalse(o.exact(None,{}));self.assertTrue(o.exact({'a':0,'b':None},{'b':None,'a':0}))
    def test_expectation(self):
        self.assertEqual(o.expectation({'status':'REFUSED','reason':'REQUIRE'}),{'status':'REFUSED','reason':'REQUIRE'})
        self.assertEqual(o.expectation({'status':'COMPUTED','output_hex':'00'}),o.describe(b'\0'))
    def test_authority_gate(self):
        class C:
            def execute(self,*args):raise AssertionError('effect route must not execute')
        n=lambda id,deps,effect:{'id':id,'attempt_id':id,'depends_on':deps,'effect':effect,'provider':{'adapter':'held' if id=='a' else 'archive'},'obligation':{'missing_premise':'no grant'}}
        rows=o.schedule(C(),{'nodes':[n('a',[],'EXTERNAL_REVERSIBLE'),n('b',['a'],'READ_ONLY')]})
        self.assertEqual([x['status'] for x in rows],['HELD','DEPENDENCY_HELD']);self.assertTrue(all(x['authorization']=='NOT_ESTABLISHED' and x['observations']==[] for x in rows))
    def test_unknown_effect(self):
        class C:
            def execute(self,*args):raise AssertionError('unknown effect dispatched')
        n={'id':'a','attempt_id':'a','depends_on':[],'effect':'OTHER','provider':{'adapter':'archive'},'obligation':{}}
        self.assertEqual(o.schedule(C(),{'nodes':[n]})[0]['status'],'HELD')
    def test_disagreement_blocks_dependent(self):
        class C:
            def execute(self,n,recorded):return {'id':n['id'],'status':'DISAGREED','observations':[]}
        n=lambda id,d:{'id':id,'attempt_id':id,'depends_on':d,'effect':'READ_ONLY','provider':{'adapter':'archive'},'obligation':{}}
        self.assertEqual([r['status'] for r in o.schedule(C(),{'nodes':[n('a',[]),n('b',['a'])]})],['DISAGREED','DEPENDENCY_HELD'])
    def test_native_status_decode(self):
        c=object.__new__(o.Context);c.stops={7:('REFUSED','REQUIRE'),2:('RESOURCE_HELD','FUEL')}
        self.assertEqual(c.native_decode({'exit_code':7,'stdout_hex':'','stderr_hex':''}),{'status':'REFUSED','reason':'REQUIRE'})
        self.assertEqual(c.native_decode({'exit_code':2,'stdout_hex':'','stderr_hex':''}),{'status':'RESOURCE_HELD','reason':'FUEL'})
        self.assertEqual(c.native_decode({'exit_code':7,'stdout_hex':'ab','stderr_hex':''})['status'],'ENVIRONMENT_FAILURE')
        self.assertEqual(c.native_decode({'exit_code':0,'stdout_hex':'ab','stderr_hex':''}),o.describe(b'\xab'))
    def test_recipe(self):
        self.assertEqual(len(o.recipe()['cases']),7);self.assertEqual(o.recipe()['projection_mode'],'ALL_13')

if __name__=='__main__':unittest.main()
