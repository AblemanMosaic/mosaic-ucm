import hashlib, tempfile, unittest, platform, sys
from pathlib import Path
from mcct_general3 import direct,campaign
from mcct_general2 import frontend as f
from mcct_general2.campaign import programs,source_program
class GeneralDirect(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.images,cls.oracles=campaign.make()
    def test_fragments_deterministic(self):
        im=self.images['receipt'];b,frags,r=direct.build(im);self.assertEqual((b,frags,r),direct.build(im));self.assertEqual(len(frags),7);self.assertTrue(b.startswith(b'\x7fELF'));self.assertGreater(r['relocations'],0);self.assertFalse(r['external_tools_on_emission']);self.assertEqual(r['elf_sha256'],hashlib.sha256(b).hexdigest())
    def test_link_permutation(self):
        im=self.images['json'];rev=f.link(list(reversed(im['objects'])),im['config']);self.assertEqual(direct.build(im),direct.build(rev))
    def test_runtime_named_module(self):
        raw=b'(module runtime (effects none) (imports) (exports main) (fn main (params) (returns u64) (body (u64 3))))';cfg=programs()['control'][1]|{'entry':['runtime','main']};im=f.link([f.compile_module(raw)],cfg);_,frags,r=direct.build(im);self.assertEqual([x['name'] for x in frags],['runtime','module-runtime']);self.assertEqual(len(r['fragment_roots']),2)
    @unittest.skipUnless(sys.platform=='linux' and platform.machine()=='x86_64','native Linux x86-64 only')
    def test_direct_fixed_ordinary_roster(self):
        with tempfile.TemporaryDirectory() as td:
            p={n:direct.write(im,Path(td)/n) for n,im in self.images.items()}
            rows,_=campaign.roster(None)
            for c in rows:
                with self.subTest(id=c['id']):self.assertEqual(direct.run(p[c['program']],c['raw'],direct.returns(self.images[c['program']])),c['expected'])
    @unittest.skipUnless(sys.platform=='linux' and platform.machine()=='x86_64','native Linux x86-64 only')
    def test_first_refusal_order_and_fuel(self):
        cfg=programs()['control'][1];src=source_program('(while n (u64 0) false (u64 1))')
        with tempfile.TemporaryDirectory() as td:
            for fuel,expected in [(2,{'status':'RESOURCE_HELD','reason':'FUEL'}),(3,{'status':'COMPUTED','value':0})]:
                c={**cfg,'limits':{**cfg['limits'],'fuel':fuel}};im=f.link([f.compile_module(src)],c);p=direct.write(im,Path(td)/str(fuel));self.assertEqual(direct.run(p,b'','u64'),expected)
