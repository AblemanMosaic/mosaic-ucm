import unittest,struct
from pathlib import Path
from mcct_lift5 import lift,validate,campaign,portable
from mcct_general2 import source_oracle as oracle

class LegacyLiftTests(unittest.TestCase):
    def raw(self,n):return (campaign.FIX/(n+'.c')).read_bytes()
    def eval(self,n,*args):
        raw,a=lift.lift(self.raw(n));return oracle.execute(oracle.check_sources([raw],lift.config(a)),struct.pack('<'+'Q'*a,*args))
    def test_all_fixture_lifts_typecheck(self):
        for n in campaign.load(campaign.FIX/'roster.json'):
            h,a=lift.lift(self.raw(n));oracle.check_sources([h],lift.config(a))
    def test_source_refusals(self):self.assertEqual(len(campaign.source_refusals()),12)
    def test_modular_unsigned(self):self.assertEqual(self.eval('constant'),{'status':'COMPUTED','value':0})
    def test_shift_refusal(self):self.assertEqual(self.eval('left',1,64),{'status':'REFUSED','reason':'SHIFT_RANGE'})
    def test_guarded_shift(self):self.assertEqual(self.eval('guarded',1,64),{'status':'COMPUTED','value':0})
    def test_short_circuit_and(self):self.assertEqual(self.eval('short_and',0,64),{'status':'COMPUTED','value':0})
    def test_short_circuit_or(self):self.assertEqual(self.eval('short_or',1,64),{'status':'COMPUTED','value':1})
    def test_unused_initializer_definedness(self):self.assertEqual(self.eval('unused_init',1,64),{'status':'REFUSED','reason':'SHIFT_RANGE'})
    def test_helpers_dependency(self):
        d=lift.decompose(self.raw('helpers'));self.assertEqual(d['functions'][1]['direct_dependencies'],['mix']);self.assertEqual(d['functions'][0]['direct_dependencies'],[])
    def test_literal_range(self):
        with self.assertRaises(lift.Outside):lift.lift(b'unsigned long long kernel(void) { return 18446744073709551616ULL; }')
    def test_token_maximal_munch(self):
        with self.assertRaises(lift.Outside):lift.lift(b'unsigned long long kernel(unsigned long long x) { return x--1ULL; }')
    def test_source_line_splicing_excluded(self):
        with self.assertRaises(lift.Outside):lift.lift(b'unsigned long long kernel(void) { // comment\\\nreturn 1ULL;\n }')
    def test_concrete_shift_definedness(self):
        A=validate.Concrete();x=validate.literal(A,1);y=validate.literal(A,64);r=validate.strict(A,'<<',x,y);self.assertFalse(r.d)
        b=validate.branch(A,validate.literal(A,0),r,validate.literal(A,7));self.assertEqual((b.v,b.d),(7,True))
    def test_transport_short_and_long(self):
        raw,a=lift.lift(self.raw('left'));p=oracle.check_sources([raw],lift.config(a));self.assertEqual(oracle.execute(p,b'\0'*15),{'status':'REFUSED','reason':'REQUIRE'});self.assertEqual(oracle.execute(p,b'\0'*17),{'status':'INPUT_REFUSED','reason':'INPUT_LIMIT'})
    def test_portability_nonclaim(self):
        s=portable.summary({'one':{}});self.assertEqual(s['target_executions'],0);self.assertEqual(s['mcct_native_portable_targets'],'NOT_ESTABLISHED')
