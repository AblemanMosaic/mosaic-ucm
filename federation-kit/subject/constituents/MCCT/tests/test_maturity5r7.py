import unittest,struct
from mcct_portable8 import lower
from mcct_boot4r3 import model as objects
from mcct_boot4r4 import model as boot
from mcct_general2 import frontend as f
from mcct_portable5 import campaign as prior,model
from mcct_portable7 import actions
from mcct_portable6 import plan

class PortableLowering(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.im,cls.oracle=lower.make()
        cls.ss,cls.cfg,_=prior.specimen()
    def test_sources_and_entry(self):
        self.assertEqual(len(lower.sources()),5)
        self.assertEqual(self.im['config']['entry'],['pdriver','main'])
    def test_target_selection(self):
        a=lower.expected_request(self.ss,self.cfg,'aarch64');b=lower.expected_request(self.ss,self.cfg,'riscv64')
        self.assertEqual(a[:8],b'MCCTGEN1');self.assertEqual(b[:8],b'MCCTGEN2');self.assertEqual(a[8:],b[8:])
    def test_request_matches_existing_frame(self):
        oo=[objects.raw(objects.object_reference(s)) for s in self.ss];fr=objects.frame(oo,self.cfg['entry']);ln=objects.raw(objects.link_reference(fr));self.assertEqual(lower.request(ln,self.cfg,'aarch64'),boot.request(ln,self.cfg))
    def test_self_request_fits(self):
        req=lower.expected_request(lower.sources(),lower.CONFIG,'aarch64');self.assertLessEqual(len(req),524288)
    def test_both_runtime_resources(self):
        self.assertEqual(lower.CONFIG['limits']['call_depth'],128);self.assertEqual(lower.CONFIG['limits']['input_max'],524288)
    def test_fixed_roster(self):
        p=lower.programs();self.assertTrue({'object','link','backend','encoder','finalizer','portable_lowerer','whole_journal','reuse_observe','specimen'}<=set(p))
    def test_transport_controls(self):
        c=lower.controls();self.assertEqual(len(c['input-limit']),524289);self.assertEqual(c['unsupported-target'][:8],b'MCCTGEN3')
    def test_unknown_target(self):
        with self.assertRaises(KeyError):lower.expected_request(self.ss,self.cfg,'x86_64')
