import struct,sys,platform,unittest
from pathlib import Path
from mcct_risc5 import emit,model,inspect,campaign as c,target
from mcct_lift5 import lift
from mcct_general2 import source_oracle as oracle
class RiscKernelTests(unittest.TestCase):
    def test_structures_all(self):
        for n in c.names():
            src,a,_=c.subject(n)
            for t,(_,m,_) in emit.TARGETS.items():
                art,meta=emit.lower(src,lift.config(a),('lifted','fkernel'),a,t)
                self.assertEqual(inspect.function(art['kernel.o'],m,1)[0],art['kernel.text']);self.assertEqual(meta['code_bytes'],len(art['kernel.text']));self.assertTrue(model.decode(t,art['kernel.text']))
    def run_case(self,n,args,count=None,nulls=0):
        src,a,_=c.subject(n);case={'args':args,'count':a if count is None else count,'nulls':nulls};out=[]
        for t in emit.TARGETS:
            art,m=emit.lower(src,lift.config(a),('lifted','fkernel'),a,t);r=model.run(t,art['kernel.text'],m['stack_bytes'],case);out.append((r['status'],r['output'],r['output_writes']))
        self.assertEqual(out[0],out[1]);return out[0]
    def test_shift(self):self.assertEqual(self.run_case('left',[1,64]),(1,model.SENTINEL,0))
    def test_shift63(self):self.assertEqual(self.run_case('left',[1,63]),(0,1<<63,1))
    def test_guarded(self):self.assertEqual(self.run_case('guarded',[1,64]),(0,0,1))
    def test_arity_precedence(self):self.assertEqual(self.run_case('left',[1,64],2+(1<<32),3),(2,model.SENTINEL,0))
    def test_null_out(self):self.assertEqual(self.run_case('left',[1,64],nulls=2),(3,model.SENTINEL,0))
    def test_null_in(self):self.assertEqual(self.run_case('left',[1,64],nulls=1),(3,model.SENTINEL,0))
    def test_zero_arity(self):self.assertEqual(self.run_case('constant',[],nulls=1)[0],0)
    def test_multimodule(self):self.assertEqual(self.run_case(c.EXTRA,[3,5]),(0,18364758544493064816,1))
    def test_require(self):self.assertEqual(self.run_case(c.EXTRA,[0,7]),(4,model.SENTINEL,0))
    def test_determinism(self):
        raw=(c.C_FIX/'helpers.c').read_bytes()
        for t in emit.TARGETS:self.assertEqual(emit.build(raw,t),emit.build(raw,t))
    def test_wrong_arity(self):
        src,a,_=c.subject('left')
        with self.assertRaises(ValueError):emit.lower(src,lift.config(1),('lifted','fkernel'),1,'aarch64')
    def test_outside_c_profile(self):
        with self.assertRaises(lift.Outside):emit.build(b'unsigned long long kernel(unsigned long long *x){return *x;}','riscv64')
    def test_effect_not_lowered(self):
        h,a=lift.lift((c.C_FIX/'left.c').read_bytes());h=h.replace(b'(shl p0 p1)',b'(input_len)')
        with self.assertRaises(ValueError):emit.lower([h],lift.config(a),('lifted','fkernel'),a,'aarch64')
    def test_host_gate(self):
        for t in emit.TARGETS:
            if platform.machine() not in (t,'arm64' if t=='aarch64' else t):
                with self.assertRaises(ValueError):target.execution_route(t,'native')
if __name__=='__main__':unittest.main()
