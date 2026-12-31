import unittest
from mcct_common import ROOT,digest
from mcct.model import Refused,root
from mosaic_mcct.hlir2.native.lower import compile_hlir2,PROFILES,abi_for
from mosaic_mcct.hlir2.native.machine import Machine,flatten,outcome,SENTINEL
from mosaic_mcct.hlir2.native.executable import build_fixture,execute_fixture,load_fixture
from mosaic_mcct.hlir2.native.effects import request_plan,live_effect_plan
from mosaic_mcct.hlir2.fixtures import cases,oracle

class NativeStructured(unittest.TestCase):
    def raw(self,n):return (ROOT/'fixtures/hlir2'/f'{n}.hlir').read_bytes()
    def check(self,n,v,t):
        q=compile_hlir2(self.raw(n),t);a=q['abi'];self.assertEqual(q['receipt']['execution_ir_root'],root(q['execution_ir']));m=Machine(q['code'],t,stack_bytes=q['receipt']['stack_bytes']);self.assertEqual(m.rows,q['receipt']['instruction_plan']);w=m.run(flatten(a,v),a['input_words'],a['output_words']);self.assertEqual(outcome(a,w['status_code'],w['words']),oracle(n,v));self.assertTrue(w['preserved_registers']);return q,w
    def test_all_modules_all_profiles(self):
        for p in sorted((ROOT/'fixtures/hlir2').glob('*.hlir')):
            for t in PROFILES:
                v=cases(p.stem)
                for i in (0,len(v)-1):self.check(p.stem,v[i],t)
    def test_vector_copy(self):
        v={'data':[1,2,3,4],'index':2,'replacement':9}
        for t in PROFILES:self.assertEqual(self.check('lookup',v,t)[1]['words'],[1,2,9,4])
        self.assertEqual(v['data'],[1,2,3,4])
    def test_refused_no_publish(self):
        for t in PROFILES:
            q,w=self.check('division_contract',{'x':1000,'y':1,'enabled':True},t);self.assertEqual(w['words'],[SENTINEL]);self.assertEqual(w['output_writes'],0)
    def test_lazy_branch(self):
        for t in PROFILES:self.assertEqual(self.check('division_contract',{'x':1000,'y':0,'enabled':False},t)[1]['words'],[0])
    def test_invalid_length_before_input(self):
        q=compile_hlir2(self.raw('line_count'),'rv32i_ilp32');a=q['abi'];m=Machine(q['code'],'rv32i_ilp32',stack_bytes=q['receipt']['stack_bytes']);r=m.run([0]*a['input_words'],a['input_words'],a['output_words'],input_length=0);self.assertEqual(r['status_code'],5);self.assertEqual(r['memory_reads'],0);self.assertEqual(r['output_writes'],0)
    def test_abi_parity(self):
        try:from mosaic_mcct.hlir2.llvm import emit
        except ImportError:self.skipTest('optional LLVM unavailable')
        for p in (ROOT/'fixtures/hlir2').glob('*.hlir'):self.assertEqual(abi_for(p.read_bytes()),emit(p.read_bytes())[1])
    def test_fixture_executable(self):
        for t,(x,*_) in PROFILES.items():
            v={'buf':[65,10,65,10,65,65,65,65],'size':8};q=build_fixture(self.raw('line_count'),t,v);self.assertEqual(digest(load_fixture(q['elf'],x)),q['receipt']['code_sha256']);self.assertEqual(execute_fixture(q)['outcome'],oracle('line_count',v));self.assertEqual(execute_fixture(q)['events'][0]['effect'],'SIMULATED_WRITE_STDOUT')
    def test_effect_plan_not_grant(self):
        p=request_plan(b'a',8,64,['read','write']);self.assertEqual(p['authority_effect'],'NONE');self.assertEqual(live_effect_plan()['status'],'HELD_NO_EXTERNAL_DEPLOYMENT_GRANT')
if __name__=='__main__':unittest.main()
