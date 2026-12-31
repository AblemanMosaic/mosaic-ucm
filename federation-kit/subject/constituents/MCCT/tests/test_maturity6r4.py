import unittest,json
from mcct_substrate6r4 import model as m
from mcct_substrate6r2 import model as s
from mcct_substrate6r3 import model as o

class Turn6R004(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        parent=json.loads((m.ROOT/'contracts/amcas-contract.json').read_bytes())
        # Source-only fixtures for the tests. Full donor-validated roster is exercised by qualify.
        cls.source={x['id']:x['raw'] for x in s.roster() if x['id'] in ('chain/add_0','chain/nonneutral_add','chain/wrong_expectation','control/root-mismatch')}
        cls.images={'direct':m.blob(b'a'),'reconstructed':m.blob(b'b')}
        cls.obligation=o.reference('obligation',o.pack_obligation(parent))
    def case(self,key='chain/add_0',cg='allow',pg='allow'):
        raw=self.source[key];return {'id':'fixture','lane':'source','raw_hex':raw.hex(),'expected':s.reference(raw),'compute_grant':cg,'publish_grant':pg}
    def test_candidate_eligible(self):self.assertTrue(m.eligible('source',self.case()['expected']))
    def test_retained_baseline_eligible(self):self.assertTrue(m.eligible('source',self.case('chain/nonneutral_add')['expected']))
    def test_no_selection_not_eligible(self):self.assertFalse(m.eligible('source',self.case('chain/wrong_expectation')['expected']))
    def test_source_refusal_not_eligible(self):self.assertFalse(m.eligible('source',self.case('control/root-mismatch')['expected']))
    def test_constraint_frozen_axis(self):
        c={'axes':[{'id':'X','value_type':'INTEGER','mutability':'FROZEN'}],'constraints':[]};v=o.reference('constraint',o.pack_constraint(c,{'X':0},{'X':1}));self.assertFalse(m.eligible('constraint',v));self.assertTrue(m.eligible('constraint',o.reference('constraint',o.pack_constraint(c,{'X':0},{'X':0}))))
    def test_obligation_publication_is_information_only(self):self.assertTrue(m.eligible('obligation',self.obligation));self.assertEqual(m.BOUND['obligations_discharged'],0)
    def test_scoped_grant_subject(self):
        c=self.case();a=m.grant_spec(c,'compute',self.images);b=m.grant_spec(c,'publish',self.images);self.assertNotEqual(a['subject_commitment'],b['subject_commitment']);self.assertEqual(a['effect_ceiling'],'PURE');self.assertEqual(b['effect_ceiling'],'EXTERNAL_REVERSIBLE');self.assertEqual(b['allowed_ops'],(m.OP,));self.assertNotEqual(m.subject(c,'publish',self.images),m.subject(c,'publish',{'direct':m.blob(b'c'),'reconstructed':self.images['reconstructed']}))
    def test_missing_expired_and_ceiling(self):
        self.assertIsNone(m.grant_spec(self.case(pg='missing'),'publish',self.images));self.assertLess(m.grant_spec(self.case(pg='expired'),'publish',self.images)['expires_epoch'],m.EPOCH);self.assertEqual(m.grant_spec(self.case(pg='ceiling'),'publish',self.images)['effect_ceiling'],'PURE')
    def test_binding_to_antecedent(self):
        class P:root='r';qualifying_grant_roots=('g',)
        a=m.params(self.case(),'publish',self.images,P(),m.blob(b'x'),'compute-root');self.assertEqual(a['antecedent_receipt'],'compute-root');self.assertEqual(a['authority_effect'],'NONE')
    def test_abi_and_scope(self):
        a=json.loads((m.ROOT/'spec/maturity6r4-abi.json').read_bytes());self.assertEqual(a['native_lanes'],list(m.LANES));self.assertEqual(a['scope']['operation'],m.OP);self.assertTrue(a['fixture_only']);self.assertNotIn('IN_DOUBT_HELD',a['output_register']['consumable'])
