import json,tempfile,unittest,os
from pathlib import Path
from mcct_substrate6r6 import model as m,fixture as fx,campaign as c

class TestMaturity6R6(unittest.TestCase):
    def setUp(self):
        self.b={'images':{m.BASELINE:{'direct':m.blob(b'a'),'reconstructed':m.blob(b'b')},m.CANDIDATE:{'direct':m.blob(b'c'),'reconstructed':m.blob(b'd')}},'workload':[{'id':'recorded-s4b','input':m.blob(b'abc'),'expected':m.reduced({'status':'COMPUTED','output_hex':'41'}),'trace':{'rows':[{},{}]}}]}
    def test_selector_rollback_exact(self):
        a,b=m.stage_plan('fixture-select',self.b);bb,aa=m.stage_plan('fixture-rollback',self.b);self.assertEqual((a,b),(aa,bb));self.assertEqual(fx.raw_selector(a),fx.raw_selector(aa));self.assertTrue(a['original_ucm_validator_retained'])
    def test_selector_scope(self):
        for p in (m.BASELINE,m.CANDIDATE):self.assertEqual(m.selector(p,self.b)['production_authority'],'NONE')
        with self.assertRaises(ValueError):m.selector('production',self.b)
    def test_grants(self):
        self.assertIsNone(m.grant_spec('deny-production',self.b));self.assertIsNone(m.grant_spec('deny-ungranted-switch',self.b));self.assertEqual(m.grant_spec('fixture-rollback',self.b)['effect_ceiling'],'EXTERNAL_REVERSIBLE');self.assertEqual(m.grant_spec('shadow',self.b)['effect_ceiling'],'PURE')
    def test_subject_binds_exact_images(self):
        r=m.subject('shadow',self.b);self.b['images'][m.CANDIDATE]['direct']=m.blob(b'e');self.assertNotEqual(r,m.subject('shadow',self.b));self.assertNotEqual(m.subject('shadow',self.b),m.subject('fixture-select',self.b))
    def test_observation_call_counts(self):
        x=fx.expected_results('shadow',self.b);self.assertEqual(x[m.BASELINE][0]['native_calls'],{'direct':4,'reconstructed':4});self.assertEqual(x[m.CANDIDATE][0]['native_calls'],{'direct':1,'reconstructed':1});self.assertIsNone(fx.expected_results('deny-production',self.b))
    def test_readback_same_meaning(self):
        self.assertEqual(fx.expected_results('selected-readback',self.b)[0]['outcomes'],fx.expected_results('rollback-readback',self.b)[0]['outcomes']);self.assertEqual(fx.expected_results('fixture-rollback',self.b),m.blob(fx.raw_selector(m.selector(m.BASELINE,self.b))))
    def test_raw_reduction_no_private_bytes(self):
        self.assertEqual(m.reduced({'status':'COMPUTED','output_hex':'616263'}),{'status':'COMPUTED',**m.blob(b'abc')});self.assertEqual(m.reduced({'status':'REFUSED','reason':'REQUIRE'}),{'status':'REFUSED','reason':'REQUIRE'})
    def test_abi_and_retained_holds(self):
        a=json.loads((m.ROOT/'spec/maturity6r6-abi.json').read_bytes());self.assertEqual(a['inputs'],list(c.ARG_NAMES));self.assertEqual(a['holds'],list(m.HOLDS));self.assertEqual(a['fixture_stages'],list(m.STAGES));self.assertEqual(a['live_activation'],'NOT_AUTHORIZED')
    def test_program_scope(self):
        p=c.programs();self.assertEqual(set(p),{m.BASELINE,m.CANDIDATE});self.assertEqual(p[m.CANDIDATE][1]['entry'],['journalapp','observe'])
    def test_archive_pin(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'wrong.zip';p.write_bytes(b'not the pinned archive')
            with self.assertRaisesRegex(ValueError,'ARCHIVE_PIN'):c.archive_check(p,m.PARENT_EVIDENCE)
