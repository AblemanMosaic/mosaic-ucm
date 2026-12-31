"""Ordinary action encoding controls. No target-native execution is implied."""
import struct,unittest
from mcct_portable7 import actions as a
from mcct_portable6 import plan
from mcct_portable5 import campaign as p,emit,model
from mcct_general2 import source_oracle as oracle,reference as ir

class NativePortableEncodingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.im,cls.src=a.make();cls.controls=a.controls()
    def compare(self,raw):
        ex=a.reference(raw);self.assertEqual(oracle.execute(self.src,raw),ex);self.assertEqual(ir.evaluate(self.im,raw),ex);return ex
    def test_action_wire(self):
        for t in p.TARGETS:
            raw=a.lower(p.specimen()[2],t);self.assertEqual(raw[:8],a.MAGIC);m,n,data,z=struct.unpack_from('<4I',raw,8);self.assertEqual((m,len(raw),z),(emit.TARGETS[t][1],24+12*n,0));self.assertGreater(data,0)
    def test_constants_and_branches(self):
        for n in ('arm-constant-branch','rv-constant-branch'):self.assertEqual(self.compare(self.controls[n])['status'],'COMPUTED')
    def test_binary_ops(self):
        for n in ('arm-bins','rv-bins'):self.assertEqual(self.compare(self.controls[n])['status'],'COMPUTED')
    def test_large_slots_and_stack(self):
        for n in ('arm-large-slots','rv-large-slots'):self.assertEqual(self.compare(self.controls[n])['status'],'COMPUTED')
    def test_framing(self):
        for n in ('empty','short','bad-magic','trailing'):self.assertEqual(self.compare(self.controls[n]),a.REFUSED)
    def test_action_controls(self):
        for n in ('bad-op','reg-range','reserved','branch-range','imm-range','bad-stack','bad-slot','bad-syscall'):self.assertEqual(self.compare(self.controls[n]),a.REFUSED)
    def test_input_limit(self):self.assertEqual(self.compare(self.controls['input-limit']),{'status':'INPUT_REFUSED','reason':'INPUT_LIMIT'})
    def test_inherited_action_plans(self):
        for n,(im,_) in p.images().items():
            for t in p.TARGETS:
                with self.subTest(program=n,target=t):self.assertEqual(bytes.fromhex(a.reference(a.lower(im,t))['output_hex']),plan.lower(im,t))
    def test_specimen_pipeline(self):
        for t in p.TARGETS:
            im=p.specimen()[2];raw=a.lower(im,t);ex=self.compare(raw);self.assertEqual(bytes.fromhex(ex['output_hex']),plan.lower(im,t));elf=bytes.fromhex(plan.reference(bytes.fromhex(ex['output_hex']))['output_hex']);self.assertEqual(elf,emit.build(im,t)[0]['entry.elf']);self.assertEqual(model.ProcessModel(t,elf).run(b'','u64')['outcome'],{'status':'COMPUTED','value':42})
    def test_encoder_self_image_plan(self):
        for t in p.TARGETS:self.assertEqual(bytes.fromhex(a.reference(a.lower(self.im,t))['output_hex']),plan.lower(self.im,t))
