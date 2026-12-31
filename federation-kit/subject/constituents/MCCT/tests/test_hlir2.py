import unittest
from copy import deepcopy
from mcct_common import ROOT
from mcct.model import Refused
from mosaic_mcct.hlir2.model import parse,evaluate,execute,composition
from mosaic_mcct.hlir2.fixtures import cases,oracle

class Structured(unittest.TestCase):
    def raw(self,n):return (ROOT/'fixtures/hlir2'/f'{n}.hlir').read_bytes()
    def test_roundtrips(self):
        for p in (ROOT/'fixtures/hlir2').glob('*.hlir'):
            d=parse(p.read_bytes());n=parse(d['normalized_hlir'].encode());self.assertEqual(d['ir'],n['ir']);self.assertEqual(d['ir_root'],n['ir_root'])
    def test_all_fixture_oracles(self):
        for p in (ROOT/'fixtures/hlir2').glob('*.hlir'):
            for v in cases(p.stem):self.assertEqual(evaluate(p.read_bytes(),v),oracle(p.stem,v))
    def test_value_copy(self):
        v={'data':[1,2,3,4],'index':2,'replacement':9};before=deepcopy(v);r=evaluate(self.raw('lookup'),v);self.assertEqual(r['value'],[1,2,9,4]);r['value'][0]=22;self.assertEqual(v,before)
    def test_nested_contracts_and_lazy_if(self):
        s=self.raw('division_contract');v={'x':1000,'y':0,'enabled':False};self.assertEqual(evaluate(s,v),{'status':'OK','value':0});v['enabled']=True;self.assertEqual(evaluate(s,v)['reason'],'PRECONDITION_quotient');v['y']=1;self.assertEqual(evaluate(s,v)['reason'],'POSTCONDITION_quotient')
    def test_ordered_refusal(self):
        s=self.raw('ordered_refusal');self.assertEqual(evaluate(s,{'x':5,'divisor':0,'index':9})['reason'],'DIVISION_BY_ZERO')
    def test_zero_iteration(self):self.assertEqual(evaluate(self.raw('zero_fold'),{'x':65535}),{'status':'OK','value':65535})
    def test_input_contract(self):
        with self.assertRaises(Refused):evaluate(self.raw('line_count'),{'buf':[0]*7,'size':7})
    def test_scope_and_type_check(self):
        s=b'(module x (entry main) (effects none) (fn main ((x u32)) u32 (requires true) (ensures true) (body (add x (u8 1)))))'
        with self.assertRaises(Refused):parse(s)
    def test_composition_edges(self):
        c=composition(self.raw('line_count'));self.assertEqual(len(c['functions']),2);self.assertEqual(c['calls'][0]['callee'],'count_newlines');self.assertFalse(c['discharged']);self.assertTrue(c['dynamic_guards'])
    def test_llvmlite_projection(self):
        try:from llvmlite import binding
        except ImportError:self.skipTest('optional llvmlite absent')
        from mosaic_mcct.hlir2.llvm import emit
        for p in (ROOT/'fixtures/hlir2').glob('*.hlir'):
            ir,abi=emit(p.read_bytes());binding.parse_assembly(ir).verify();self.assertEqual(abi['ir_root'],parse(p.read_bytes())['ir_root'])
if __name__=='__main__':unittest.main()
