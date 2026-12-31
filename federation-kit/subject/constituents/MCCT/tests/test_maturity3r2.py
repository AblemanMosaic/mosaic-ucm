import unittest
from mcct_general2 import frontend as f,source_oracle as oracle,reference as ref
from mcct_general2.campaign import make_programs,cases,source_refusals,independent_json,v1_source_rows,source_program,programs
class GeneralV2(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.src,cls.im,cls.p=make_programs()
    def test_ordinary_outcomes(self):
        for c in cases():
            with self.subTest(id=c['id']):
                self.assertEqual(oracle.execute(self.p[c['program']],c['raw']),c['expected'])
                self.assertEqual(ref.evaluate(self.im[c['program']],c['raw']),c['expected'])
                if c['codec']:self.assertEqual(independent_json(c['raw']),c['expected'])
    def test_source_refusals(self):self.assertTrue(all(r['pass'] for r in source_refusals()))
    def test_v1_independent_source(self):self.assertTrue(all(r['pass'] for r in v1_source_rows(None)))
    def test_link_permutation(self):
        src,cfg=self.src['json'];self.assertEqual(f.link([f.compile_module(x) for x in reversed(src)],cfg),self.im['json'])
        self.assertEqual(oracle.execute(oracle.check_sources(list(reversed(src)),cfg),b'\0{"b":0,"a":1}'),oracle.execute(self.p['json'],b'\0{"b":0,"a":1}'))
    def test_import_contract(self):
        src,cfg=self.src['json']
        with self.assertRaises(oracle.Rejected):oracle.check_sources(src[1:],cfg)
        with self.assertRaises(f.SourceError):f.link([f.compile_module(x) for x in src[1:]],cfg)
    def test_while_fuel_and_final_condition(self):
        cfg=programs()['control'][1];raw=source_program('(while n (u64 0) false (u64 1))')
        for fuel,result in [(2,{'status':'RESOURCE_HELD','reason':'FUEL'}),(3,{'status':'COMPUTED','value':0})]:
            c={'entry':cfg['entry'],'limits':{**cfg['limits'],'fuel':fuel}}
            self.assertEqual(oracle.execute(oracle.check_sources([raw],c),b''),result);self.assertEqual(ref.evaluate(f.link([f.compile_module(raw)],c),b''),result)
