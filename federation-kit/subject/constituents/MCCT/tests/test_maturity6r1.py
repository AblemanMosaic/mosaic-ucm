import hashlib,unittest
from mcct_substrate6 import model as m
from mosaic_mcct.substrate1.fixtures import row,MIN,MAX
from mosaic_mcct.substrate3.fixtures import cases
from mcct_general2 import reference as ir,source_oracle as oracle

class Turn6R001(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.im,cls.src=m.make()
    def obs(self,raw):
        exp=m.reference(raw);self.assertEqual(ir.evaluate(self.im,raw),exp);self.assertEqual(oracle.execute(self.src,raw),exp);return exp
    def test_roster_reference(self):
        cs=list(m.roster());self.assertEqual(len(cs),1217);self.assertTrue(all(m.reference(c['raw'])==c['expected'] for c in cs))
    def test_signed_overflow(self):
        for a,b,o,status,v in [(MAX,1,'ADD',6,0),(MIN,1,'SUB',6,0),(MIN,-1,'MUL',6,0),(MIN,1,'MUL',0,MIN),(MIN,-1,'MOD',6,0)]:
            with self.subTest(o=o,a=a,b=b):
                raw=m.pack_vm([], [row('PUSH',a),row('PUSH',b),row(o),row('HALT')],4);r=m.decode_vm(bytes.fromhex(self.obs(raw)['output_hex']));self.assertEqual(r,(status,v,0 if status else 4))
    def test_division_and_remainder(self):
        for op,n in [('DIV',-3),('MOD',-1)]:
            raw=m.pack_vm([], [row('PUSH',-7),row('PUSH',2),row(op),row('HALT')],4);self.assertEqual(m.decode_vm(bytes.fromhex(self.obs(raw)['output_hex'])),(0,n,4))
    def test_disagreement_retained(self):
        c=next(x for x in cases() if x['id']=='nonneutral_add');b=bytes.fromhex(self.obs(m.pack_co(c))['output_hex']);r=m.decode_co(m.pack_co(c),b);self.assertEqual((r['choice'],r['candidate'],r['checked_status']),(1,[0,41,2],[0,9]))
    def test_baseline_refusal_not_laundered(self):
        c=next(x for x in cases() if x['id']=='baseline_step_refusal');r=m.decode_co(m.pack_co(c),bytes.fromhex(self.obs(m.pack_co(c))['output_hex']));self.assertEqual((r['choice'],r['baseline'],r['candidate']),(0,[2,0,0],[0,42,2]))
    def test_compute_denied(self):
        c=next(x for x in cases() if x['id']=='compute_denied');raw=m.pack_co(c);r=m.decode_co(raw,bytes.fromhex(self.obs(raw)['output_hex']));self.assertEqual((r['choice'],r['fixture_stage'],r['baseline'],r['candidate']),(0,0,[10,0,0],[10,0,0]))
    def test_publish_denied(self):
        c=next(x for x in cases() if x['id']=='publication_denied');raw=m.pack_co(c);r=m.decode_co(raw,bytes.fromhex(self.obs(raw)['output_hex']));self.assertEqual((r['choice'],r['fixture_stage']),(2,0))
    def test_domain_commitment(self):
        raw=m.pack_co(next(cases()));b=m.co_reference(m.unpack_co(raw));self.assertEqual(hashlib.sha256(m.DOMAIN+raw+b[:96]).digest(),b[96:]);self.assertEqual(self.obs(raw),m.computed(b))
    def test_wire_refusal(self):
        for c in m.roster():
            if c['kind']=='wire':self.assertEqual(self.obs(c['raw']),m.refuse())
    def test_projection_sizes(self):
        for c in cases():
            raw=m.pack_co(c);r=m.decode_co(raw,m.co_reference(c))
            self.assertEqual(r['projection_bytes'],[m.projection_size(c,x,i) for i,x in enumerate(m.programs(c))] if c['compute'] else [0,0])
