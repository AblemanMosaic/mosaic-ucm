import unittest,tempfile,sys,platform
from pathlib import Path
from mosaic_mcct.selfhost3.api import seed,VARIANTS
from mosaic_mcct.selfhost3.diverse import emit
from mosaic_mcct.selfhost3.fixtures import sources,cases
from mosaic_mcct.selfhost3.proof import query,immediate_query
from mosaic_mcct.selfhost.model import evaluate
from mosaic_mcct.selfhost.campaign import native_run
from mosaic_mcct.selfhost2.trace import reference_trace
class Selfhost3(unittest.TestCase):
    def test_variant_seeds(self):
        for n in VARIANTS:
            a=seed(n);self.assertEqual(a['source'],VARIANTS[n].read_bytes());self.assertEqual(a['receipt']['execution_authority'],'NONE');self.assertTrue(a['elf'].startswith(b'\x7fELF'))
    def test_fresh_cases(self):
        ss={n:r for n,r,g in sources() if g=='sh3_fresh'}
        for n,c,b,st,v in cases():
            if n in ss:
                r=evaluate(ss[n],b);self.assertEqual((r['status'],r['output']),(st,v),c)
    def test_primitive_queries(self):
        self.assertIn('(_ BitVec 8)',query(48));self.assertIn('zero_extend',immediate_query());self.assertRaises(ValueError,query,49)
    def test_diverse_source(self):
        raw=VARIANTS['compact'].read_bytes();v=emit(raw);self.assertEqual(v,emit(raw));self.assertIn(b'static uint64_t f_main',v);self.assertIn(b'static void tick',v)
    @unittest.skipUnless(sys.platform=='linux' and platform.machine()=='x86_64','Linux x86-64 only')
    def test_compact_native_fixed_point(self):
        with tempfile.TemporaryDirectory() as t:
            d=Path(t);r=seed('compact');p=d/'seed';p.write_bytes(r['elf']);p.chmod(0o700);st,b=native_run(p,r['source']);self.assertEqual(st,0);g=d/'g2';g.write_bytes(b);g.chmod(0o700);self.assertEqual(native_run(g,r['source']),(0,b));self.assertEqual(native_run(g,b'(inspect '+r['source']+b')'),(0,reference_trace(r['source'])))
            x=seed('baseline');q=d/'baseline';q.write_bytes(x['elf']);q.chmod(0o700);st,base=native_run(q,x['source']);self.assertEqual(st,0);self.assertLess(len(b),len(base))
