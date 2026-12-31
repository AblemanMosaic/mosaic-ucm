import unittest,copy,tempfile,sys,platform
from pathlib import Path
from mcct_general4 import journal as j
from mcct_general2 import frontend as f,source_oracle as o,reference as r
from mcct_general3 import direct

class WholeJournal(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.image,cls.oracle=j.make()
    def test_resource_envelope_explicit(self):
        c=copy.deepcopy(j.CONFIG);c.pop('resource_envelope')
        with self.assertRaises(ValueError):f.validate_config(c)
        with self.assertRaises(ValueError):o.check_sources(j.sources(),c)
        c=copy.deepcopy(j.CONFIG);c['resource_envelope']='unknown'
        with self.assertRaises(ValueError):f.validate_config(c)
        with self.assertRaises(ValueError):o.check_sources(j.sources(),c)
    def test_resource_envelope_caps(self):
        c=copy.deepcopy(j.CONFIG);c['limits']['input_max']+=1
        with self.assertRaises(ValueError):f.validate_config(c)
        with self.assertRaises(ValueError):o.check_sources(j.sources(),c)
        self.assertEqual(f.validate_config(j.CONFIG),j.CONFIG)
    def test_source_and_ir_fixture(self):
        raw=j.chain([{'name':'abc','v':[True,None,-5]}]);expected=j.reference(raw)
        self.assertEqual(o.execute(self.oracle,raw),expected);self.assertEqual(r.evaluate(self.image,raw),expected)
    def test_empty_and_output_contract(self):
        x=bytes.fromhex(j.reference(b'')['output_hex']);self.assertEqual(x,bytes(8)+j.sha(b'')+bytes(32));self.assertEqual(o.execute(self.oracle,b''),j.reference(b''))
    def test_frame_refusal(self):
        raw=j.chain([None])[:-1];self.assertEqual(o.execute(self.oracle,raw),j.refuse());self.assertEqual(r.evaluate(self.image,raw),j.refuse())
    def test_linkage_refusal(self):
        raw=next(c['raw'] for c in j.roster() if c['id']=='wrong_predecessor');self.assertEqual(o.execute(self.oracle,raw),j.refuse());self.assertEqual(r.evaluate(self.image,raw),j.refuse())
    @unittest.skipUnless(sys.platform=='linux' and platform.machine()=='x86_64','native Linux x86-64')
    def test_direct_fresh_ordinary(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=direct.write(self.image,Path(tmp)/'whole');raw=j.chain([1,2]);self.assertEqual(direct.run(p,raw,'rec_ru'),j.reference(raw));self.assertEqual(direct.run(p,raw[:-1],'rec_ru'),j.refuse());self.assertEqual(p.read_bytes(),direct.build(self.image)[0])
