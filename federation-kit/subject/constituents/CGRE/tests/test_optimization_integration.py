import unittest, os
from mosaic_cgre import optimization as o

class Integration(unittest.TestCase):
    def test_discovery_and_stages(self):
        self.assertEqual(o.invoke('discover')['execution_species'],['CEIR','PhysEIR'])
        if not os.environ.get("CGRE_STAGE_DIR"):
            with self.assertRaises(FileNotFoundError): o.delegate("m1", ["discover"])
            return
        for i in range(1,7):
            a=o.delegate(f'm{i}',['discover']);self.assertEqual(a['exit_code'],0);self.assertEqual(a['response']['standing'],'PASS')
    def test_ceir_direct_correspondence(self):
        for mode in ('all_distinct','cull_distinct','cull_alias','cull_alias_cache'):
            for frame in range(5):
                q=dict(domain='render',mode=mode,frame=frame,target='CPU_REFERENCE');p=o.make_plan(q);a=o.lower(p);self.assertEqual(a,o.direct(q));self.assertEqual(len(a['artifact']['obligations']),12);self.assertEqual(a['artifact']['execution_species'],'CEIR')
                if os.environ.get('CGRE_STAGE_DIR'):
                    self.assertEqual(o.execute(a['artifact'])['runtime_conformance'],'BOUNDED_CPU_PIXEL_CORRESPONDENCE')
                else:
                    with self.assertRaises(FileNotFoundError): o.execute(a['artifact'])
    def test_target_held(self):
        q=dict(domain='render',mode='cull_alias',frame=0,target='MOSAIC_NATIVE_GPU');p=o.make_plan(q);a=o.lower(p);self.assertEqual(a,o.direct(q));self.assertIsNone(a['artifact']);self.assertEqual(a['gap'],['observation'])
