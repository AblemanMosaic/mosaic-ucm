import struct,sys,unittest
from pathlib import Path
from mcct_win5 import emit,inspect,campaign as c,windows
from mcct_lift5 import lift
ROOT=Path(__file__).resolve().parents[1];FIX=ROOT/'fixtures/maturity5r1'
class PortableWindowsTests(unittest.TestCase):
    def build(self,n):return emit.build((FIX/(n+'.c')).read_bytes())
    def test_all_direct_structures(self):
        for p in FIX.glob('*.c'):
            with self.subTest(p=p.name):
                a,m=emit.build(p.read_bytes());x=inspect.read_pe(a['kernel.dll']);o=inspect.read_coff(a['kernel.obj']);self.assertEqual(x[:2],o[:2]);self.assertEqual(x[:2],(a['kernel.text'],a['kernel.unwind']));self.assertEqual(x[2]['stack_bytes'],m['stack_bytes'])
    def test_deterministic(self):self.assertEqual(self.build('helpers'),self.build('helpers'))
    def test_pe_fixed_base_explicit(self):
        a,_=self.build('guarded');d=inspect.read_pe(a['kernel.dll'])[2];self.assertTrue(d['relocs_stripped']);self.assertFalse(d['dynamic_base']);self.assertEqual(d['preferred_base'],0x180000000);self.assertEqual(d['imports'],0);self.assertEqual(d['entry'],0)
    def test_coff_unwind_relocs(self):
        a,_=self.build('helpers');self.assertEqual(inspect.read_coff(a['kernel.obj'])[2]['relocations'],3)
    def test_frame_bounds(self):
        for p in FIX.glob('*.c'):
            _,m=emit.build(p.read_bytes());self.assertLessEqual(m['stack_bytes'],4088);self.assertEqual(m['stack_bytes']%16,8);self.assertGreaterEqual(m['stack_bytes'],m['stack_slots']*8)
    def test_zero_argument(self):
        a,m=self.build('constant');self.assertEqual(m['arity'],0);self.assertEqual(inspect.read_pe(a['kernel.dll'])[2]['code_bytes'],len(a['kernel.text']))
    def test_four_arguments(self):self.assertEqual(self.build('four')[1]['arity'],4)
    def test_outside_source(self):
        with self.assertRaises(lift.Outside):emit.build(b'unsigned long long kernel(unsigned long long *x){return *x;}')
    def test_lower_rejects_wrong_arity(self):
        h,_=lift.lift((FIX/'guarded.c').read_bytes())
        with self.assertRaises(ValueError):emit.lower(h,1)
    def test_lower_rejects_input_effect_in_kernel(self):
        h,_=lift.lift((FIX/'left.c').read_bytes());h=h.replace(b'(shl p0 p1)',b'(input_len)')
        with self.assertRaises(ValueError):emit.lower(h,2)
    def test_hold_is_not_shift(self):
        with self.assertRaises(ValueError):c.abi_expected({'status':'RESOURCE_HELD','reason':'FUEL'})
    def test_undefined_refusal(self):self.assertEqual(c.abi_expected({'status':'REFUSED','reason':'SHIFT_RANGE'}),c.result(1,c.SENTINEL))
    def test_windows_host_gate(self):
        if sys.platform!='win32':
            with self.assertRaises(ValueError):windows.host()
if __name__=='__main__':unittest.main()
