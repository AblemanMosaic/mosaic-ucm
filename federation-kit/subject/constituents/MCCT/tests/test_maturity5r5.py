"""Ordinary R005 plan and relocation controls; no target execution."""
import struct,unittest
from mcct_portable6 import plan
from mcct_portable5 import campaign as prior,emit,model
from mcct_general2 import reference as ir,source_oracle as oracle

class PortableFinalizationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.im,cls.src=plan.make();cls.controls=plan.controls()
    def compare(self,raw):
        ex=plan.reference(raw);self.assertEqual(oracle.execute(self.src,raw),ex);self.assertEqual(ir.evaluate(self.im,raw),ex);return ex
    def test_plan_header(self):
        image=prior.specimen()[2]
        for t in prior.TARGETS:
            raw=plan.lower(image,t);self.assertEqual(raw[:8],plan.MAGIC);machine,n,count,data=struct.unpack_from('<4I',raw,8);self.assertEqual(len(raw),24+4*n+8*count);self.assertEqual(machine,emit.TARGETS[t][1]);self.assertGreater(data,0)
    def test_arm_forward_and_backward(self):
        v=self.compare(self.controls['arm-forward-back']);words=struct.unpack('<3I',bytes.fromhex(v['output_hex'])[65536:]);self.assertEqual(words,(0x14000002,0xd503201f,0x97fffffe))
    def test_rv_forward_and_backward(self):self.assertEqual(self.compare(self.controls['rv-forward-back'])['status'],'COMPUTED')
    def test_rv_carry(self):
        v=self.compare(self.controls['rv-carry']);words=struct.unpack('<516I',bytes.fromhex(v['output_hex'])[65536:]);self.assertEqual(words[0],0x1f97);self.assertEqual(words[1],0x800f8067);self.assertEqual(words[512],0xf97);self.assertEqual(words[513],0x800f80e7)
    def test_no_relocation(self):self.assertEqual(self.compare(self.controls['no-relocations'])['status'],'COMPUTED')
    def test_framing_controls(self):
        for n in ('empty','short','bad-magic','trailing-byte','unsupported-machine','zero-data'):self.assertEqual(self.compare(self.controls[n]),plan.REFUSED)
    def test_relocation_controls(self):
        for n in ('target-range','wrong-template','duplicate-source','rv-short-pair','rv-second-word','rv-overlap'):self.assertEqual(self.compare(self.controls[n]),plan.REFUSED)
    def test_input_limit(self):self.assertEqual(self.compare(self.controls['input-limit']),{'status':'INPUT_REFUSED','reason':'INPUT_LIMIT'})
    def test_real_elf(self):
        image=prior.specimen()[2]
        for t in prior.TARGETS:
            raw=plan.lower(image,t);out=self.compare(raw);elf=bytes.fromhex(out['output_hex']);self.assertEqual(elf,emit.build(image,t)[0]['entry.elf']);self.assertEqual(model.ProcessModel(t,elf).run(b'','u64')['outcome'],{'status':'COMPUTED','value':42})
    def test_all_inherited_plans(self):
        for n,(im,_) in prior.images().items():
            for t in prior.TARGETS:
                with self.subTest(program=n,target=t):self.assertEqual(bytes.fromhex(plan.reference(plan.lower(im,t))['output_hex']),emit.build(im,t)[0]['entry.elf'])
    def test_finalizer_images(self):
        for t in prior.TARGETS:self.assertEqual(bytes.fromhex(plan.reference(plan.lower(self.im,t))['output_hex']),emit.build(self.im,t)[0]['entry.elf'])
