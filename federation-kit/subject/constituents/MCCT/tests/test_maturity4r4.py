import unittest,struct
from mcct_boot4r4 import model as m, reference as r, campaign as c
from mcct_boot4r3 import model as old
from mcct_general2 import frontend as f

class NativeBackendContract(unittest.TestCase):
    def test_stage_roster(self):
        self.assertEqual(set(m.STAGES),{'object','link','backend'})
        self.assertEqual(len(m.sources()),5)
        self.assertEqual(len(m.programs()),31)
    def test_request_layout(self):
        ss,cfg=m.programs()['scalar_ops']
        objects=[old.raw(old.object_reference(s)) for s in ss]
        linked=old.raw(old.link_reference(old.frame(objects,cfg['entry'])))
        req=m.request(linked,cfg)
        self.assertEqual(req[:8],b'MCCTGEN1')
        self.assertEqual(struct.unpack('<6Q',req[8:56]),tuple(cfg['limits'][k] for k in m.LIMIT_KEYS))
        self.assertEqual(req[56:],linked)
    def test_bad_request(self):
        with self.assertRaises(ValueError):m.request(b'',m.programs()['scalar_ops'][1])
    def test_deterministic_reference(self):
        im=m.image('scalar_ops')
        a,meta=r.build(im);b,other=r.build(im)
        self.assertEqual((a,meta),(b,other));self.assertEqual(a[:4],b'\x7fELF')
    def test_roster_no_private(self):
        rows=m.roster(None)
        self.assertEqual(len(rows),185);self.assertFalse(any(x['private'] for x in rows))
        self.assertEqual(len({x['id'] for x in rows}),len(rows))
