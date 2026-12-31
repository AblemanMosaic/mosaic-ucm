import struct
import unittest
from mcct_boot4r5 import seed, campaign as c, runtime_audit as a
from mcct_boot4r4 import model as m, reference as r
from mcct_boot4r3 import model as old

class TrustRootContract(unittest.TestCase):
    def test_exact_stage_inventory(self):
        self.assertEqual(tuple(seed.STAGES), ('object','link','backend'))
        self.assertEqual(sum(len(v[0]) for v in seed.STAGES.values()), 10)
        for name in seed.STAGES:
            self.assertEqual(seed.source_set(name), m.programs()[name])

    def test_source_lowering_is_deterministic(self):
        s,cfg=m.programs()['scalar_ops']
        text=seed.emit(s,cfg)
        self.assertEqual(text,seed.emit(s,cfg))
        self.assertIn('static word hl_',text)
        self.assertIn('unsigned char stage[8]',text)

    def test_separate_heap_runtime(self):
        s,cfg=seed.source_set('object')
        text=seed.emit(s,cfg)
        self.assertIn('calloc(n ?',text)
        self.assertIn('word *cells',text)
        self.assertIn('fwrite(p,1,n,stdout)',text)

    def test_transport(self):
        s,cfg=m.programs()['scalar_ops']
        objects=[old.raw(old.object_reference(x)) for x in s]
        framed=c.frame(objects,cfg['entry'])
        self.assertEqual(framed,old.frame(objects,cfg['entry']))
        linked=old.raw(old.link_reference(framed))
        self.assertEqual(c.request(linked,cfg),m.request(linked,cfg))

    def test_scalar_runtime_patch(self):
        im=m.image('scalar_ops'); b,_=r.build(im)
        row=a.inspect_elf(b,im['config']['limits'],'scalar')
        self.assertEqual(row['runtime_bytes'],848)
        self.assertEqual(row['load_flags'],'RX')
        self.assertFalse(row['pt_interp'])

    def test_record_runtime_patch(self):
        im=m.image('scanner'); b,_=r.build(im)
        row=a.inspect_elf(b,im['config']['limits'],'record')
        self.assertEqual(row['runtime_bytes'],944)
        self.assertEqual(row['stack_flags'],'RW')

    def test_external_gate_stays_held(self):
        spec=c.spec()
        self.assertEqual(spec['gates']['turn5_admission'],'HELD_EXTERNAL_DISPOSITION')
        self.assertEqual(spec['gates']['organizationally_independent_trusted_parent'],'HELD')
        self.assertEqual(spec['authority_effect'],'NONE')
        self.assertEqual(len(spec['expected_fixed_points']),3)
