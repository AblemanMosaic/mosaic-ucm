import hashlib,unittest
from mcct_substrate6r2 import model as m
from mosaic_mcct.substrate1.fixtures import row,MIN,MAX
from mcct_general2 import reference as ir,source_oracle as oracle

class Turn6R002(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.im,cls.src=m.make()
    def observe(self,raw):
        e=m.reference(raw);self.assertEqual(ir.evaluate(self.im,raw),e);self.assertEqual(oracle.execute(self.src,raw),e);return e
    def result(self,raw):return m.unpack_output(bytes.fromhex(self.observe(raw)['output_hex']))
    def sample(self):return m.program('_sample.1:-',[42,0],[row('LOAD',0),row('PUSH',0),row('ADD'),row('HALT')],4,42)
    def test_roster(self):
        r=list(m.roster());self.assertEqual(len(r),1237);self.assertEqual(len({c['id'] for c in r}),1237);self.assertEqual(sum(c['kind']=='control' for c in r),17)
    def test_source_root(self):
        p=self.sample();self.assertEqual(self.result(m.pack(p))['source_root'],p['program_root']);self.assertEqual(self.observe(m.pack({**p,'program_root':'0'*64})),m.vm.refuse())
    def test_full_projection(self):
        p=self.sample();v=self.result(m.pack(p));self.assertEqual(v['baseline_projection'],m.projection(p));self.assertEqual(v['candidate_projection'],b'');self.assertEqual(v['choice'],1)
        b=v['baseline_projection'];body,end=b.rsplit(b'END\t',1);self.assertEqual(end.split(b'\t')[1].strip(),hashlib.sha256(body).hexdigest().encode())
    def test_neutral_rewrite(self):
        p=self.sample()
        for policy in (0,1):
            r=self.result(m.pack(p,1,2,policy));self.assertEqual((r['choice'],r['baseline'],r['candidate']),(2,(0,42,4),(0,42,2)));self.assertEqual(r['candidate_projection'],m.projection(m.candidate(p,1,2)))
    def test_non_equivalent_rewrite(self):
        p=m.program('nonneutral',[41],[row('LOAD',0),row('PUSH',1),row('ADD'),row('HALT')],4,42);r=self.result(m.pack(p,1,2));self.assertEqual((r['choice'],r['candidate_checked']),(1,9))
    def test_failed_baseline(self):
        p=m.program('short',[42],[row('LOAD',0),row('PUSH',0),row('ADD'),row('HALT')],2,42);r=self.result(m.pack(p,1,2));self.assertEqual((r['choice'],r['baseline_checked'],r['candidate_checked']),(0,2,0))
    def test_signed_projection(self):
        p=m.program('extreme',[MIN,MAX],[row('LOAD',0),row('HALT')],2,MIN);r=self.result(m.pack(p));self.assertIn(str(MIN).encode(),r['baseline_projection']);self.assertIn(str(MAX).encode(),r['baseline_projection']);self.assertEqual(r['baseline'],(0,MIN,2))
    def test_refusal_controls(self):
        for c in m.roster():
            if c['kind']=='control':self.assertEqual(m.reference(c['raw']),m.vm.refuse())
            if c['kind']=='control' and c['interpret']:self.assertEqual(self.observe(c['raw']),m.vm.refuse())
    def test_multiple_deletion_lengths(self):
        r=[c for c in m.roster() if c['id'].startswith('chain/extended')];self.assertEqual(len(r),14);self.assertTrue(all(m.reference(c['raw'])['status']=='COMPUTED' for c in r))
    def test_abi_pin(self):
        import json
        a=json.loads((m.ROOT/'spec/maturity6r2-abi.json').read_bytes());self.assertEqual(a['profile_root'],m.PROFILE);self.assertEqual(a['resource_envelope'],m.CONFIG['limits']);self.assertEqual(a['authority_effect'],'NONE')
