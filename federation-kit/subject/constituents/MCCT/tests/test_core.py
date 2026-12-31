import unittest, tempfile
from pathlib import Path
from mcct_common import ROOT
from mcct_d.hlir import parse,render
from mcct.model import evaluate,root,Refused
from mcct.atlas import graph
from mcct_h.lower import lower,VARIANTS
from mcct_g.lower import PROFILES
from mcct_g.machine import execute
from mosaic_mcct.api import compile_hlir,LoweringCache,emit,discover
from mosaic_mcct.workloads import rows,new_proposals
from mosaic_mcct.effect_profile import count_lines
from mcct_i.lift import lift

class Core(unittest.TestCase):
    def setUp(self):self.raw=(ROOT/'fixtures/hlir/carry_add_original.hlir').read_bytes();self.g=parse(self.raw)['graph']
    def test_roundtrip(self):
        fs=list((ROOT/'fixtures/hlir').glob('*.hlir'));self.assertEqual(len(fs),37)
        for f in fs:
            d=parse(f.read_bytes());self.assertEqual(parse(d['canonical_hlir'].encode())['graph'],d['graph'])
    def test_direct(self):
        for p in PROFILES:
            for v in VARIANTS:
                o=compile_hlir(self.raw,p,v,{'x':0xffffffff,'y':1});self.assertEqual(o['receipt']['witness']['outcome'],{'status':'DEFINED','value':0})
    def test_cache_identity(self):
        cache=LoweringCache(2)
        for p in PROFILES:
            a=compile_hlir(self.raw,p,'COMPACT');b=compile_hlir(self.raw,p,'COMPACT',cache=cache);c=compile_hlir(self.raw,p,'COMPACT',cache=cache);self.assertEqual(a,b);self.assertEqual(b,c)
        self.assertEqual(cache.stats()['hits'],4);self.assertEqual(cache.stats()['evictions'],2)
    def test_cache_metadata_independence(self):
        cache=LoweringCache();code,plan,alloc=cache.lower(self.g,'rv32i_ilp32','COMPACT');plan.clear();alloc.clear();self.assertEqual(cache.lower(self.g,'rv32i_ilp32','COMPACT'),lower(self.g,'rv32i_ilp32','COMPACT'))
    def test_cache_key(self):
        c=LoweringCache();a=c.lower(self.g,'rv32i_ilp32','BASELINE');b=c.lower(self.g,'rv32i_ilp32','COMPACT');self.assertEqual(c.stats()['misses'],2)
        alt=graph(32,['x','y'],('add','x','y'));self.assertNotEqual(c.lower(alt,'rv32i_ilp32','BASELINE')[0],a[0]);self.assertEqual(c.stats()['misses'],3)
    def test_projections(self):self.assertIn('define i64',emit(self.raw,'llvm'));self.assertIn('__GIMPLE',emit(self.raw,'gimple'))
    def test_lift(self):
        code=compile_hlir(self.raw,'rv32i_ilp32','COMPACT')['code'];self.assertEqual(lift(code,'rv32i_ilp32',2)['status'],'LIFTED_ACYCLIC')
    def test_workloads(self):
        self.assertEqual(len(rows()),10);self.assertEqual(sum(len(new_proposals(r['declaration']['graph'])) for r in rows()),3)
        for r in rows():self.assertEqual(r['declaration']['graph_root'],root(r['declaration']['graph']))
    def test_effect_oracle(self):
        self.assertEqual(count_lines(b'',10),{'status':'OK','lines':0});self.assertEqual(count_lines(b'a\nb\n',4),{'status':'OK','lines':2});self.assertEqual(count_lines(b'\r\na',3),{'status':'OK','lines':2});self.assertEqual(count_lines(b'a',0),{'status':'REFUSED_BUDGET'})
    def test_held_effect(self):
        with self.assertRaises(Refused):parse(self.raw.replace(b'effects NONE',b'effects FILE_READ'))
    def test_discovery(self):self.assertEqual(discover()['authority_effect'],'NONE')
if __name__=='__main__':unittest.main()
