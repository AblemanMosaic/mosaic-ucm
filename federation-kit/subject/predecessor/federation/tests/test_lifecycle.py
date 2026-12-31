import unittest
import lifecycle as l
import orchestrate as o
class LifecycleTests(unittest.TestCase):
    def test_donor_root_no_newline(self):self.assertEqual(l.dr({'a':1}),l.u.digest(b'{"a":1}'))
    def test_roster(self):self.assertEqual(len(l.STAGES),7);self.assertEqual(l.STATES.count('REFUSED'),2)
    def test_scope(self):self.assertEqual(l.BOUND['authority_effect'],'NONE');self.assertEqual(l.BOUND['obligations_discharged'],0)
    def test_no_live_dispatch(self):
        class C:
            def execute(self,*a):raise AssertionError('external dispatch')
        nodes=[{'id':'authority/current-use','attempt_id':'a','depends_on':[],'effect':'EXTERNAL_AUTHORITY'},{'id':'activation/live','attempt_id':'b','depends_on':['authority/current-use'],'effect':'EXTERNAL_EFFECT'}]
        self.assertEqual([r['status'] for r in l.schedule(C(),{'nodes':nodes},None)],["HELD","DEPENDENCY_HELD"])
    def test_negative_blocks_fixture(self):
        class C:
            def execute(self,n,*a):
                if n['id']!='model/constraints':raise AssertionError('blocked')
                return {'id':n['id'],'status':'DISAGREED'}
        nodes=[{'id':'model/constraints','attempt_id':'a','depends_on':[],'effect':'PURE_LOCAL_FIXTURE'},{'id':'lifecycle/rehearsal','attempt_id':'b','depends_on':['model/constraints'],'effect':'DELEGATED_DISPOSABLE_UGK_FIXTURE'}]
        self.assertEqual([r['status'] for r in l.schedule(C(),{'nodes':nodes},None)],["DISAGREED","DEPENDENCY_HELD"])
    def test_only_exact_fixture_dispatch(self):
        class C:
            def execute(self,*a):raise AssertionError('wrong operation')
        n={'id':'other','attempt_id':'a','depends_on':[],'effect':'DELEGATED_DISPOSABLE_UGK_FIXTURE'}
        self.assertEqual(l.schedule(C(),{'nodes':[n]},None)[0]['status'],'HELD')
if __name__=='__main__':unittest.main()
