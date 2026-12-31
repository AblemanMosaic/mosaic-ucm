import hashlib,json,struct,unittest
from mcct_semantics.receipt_shadow import PROFILES,reference_bytes,project,padded,linkage_wire,objects,dependency_graph,compare_commitment,IV,stream_hash
from mcct_semantics.evidence import compare

class ReceiptShadowTests(unittest.TestCase):
    def test_reference_profiles(self):
        v={'z':-9223372036854775808,'a':[True,None,'café 😀\u0000\n"\\']}
        b=json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()
        self.assertEqual(reference_bytes(v,PROFILES[0]),b);self.assertEqual(reference_bytes(v,PROFILES[1]),b+b'\n')
        self.assertNotEqual(project(v,PROFILES[0]),project(v,PROFILES[1]))
    def test_restricted_document_domain(self):
        for v in ({'x':1.5},{'':1},2**63,'\ud800'):
            with self.assertRaises(ValueError):reference_bytes(v,PROFILES[1])
    def test_padding_boundaries(self):
        for n in (0,1,55,56,63,64,65536,281270):
            r=bytes(n);p=padded(r);self.assertEqual(len(p)%64,0);self.assertEqual(p[:n],r);self.assertEqual(p[n],128);self.assertEqual(struct.unpack('>Q',p[-8:])[0],n*8)
    def test_stream_chunk_contract(self):
        calls=[]
        def callback(n,b):
            self.assertEqual(n,'sha_blocks');self.assertEqual(b[:32],IV if not calls else bytes(32));self.assertEqual((len(b)-32)%64,0);calls.append(b);return bytes(32)
        self.assertEqual(stream_hash(bytes(130),callback,64),bytes(32));self.assertEqual(len(calls),3)
        self.assertEqual(b''.join(b[32:] for b in calls),padded(bytes(130)))
        with self.assertRaises(ValueError):stream_hash(b'',callback,63)
    def test_linkage_wire(self):
        d=hashlib.sha256(b'x').digest();e={'sequence':1,'event_root':d.hex(),'predecessor':'0'*64}
        self.assertEqual(linkage_wire([e],[d]),struct.pack('<QQ',1,1)+d+d+bytes(32))
        with self.assertRaises(ValueError):linkage_wire([e],[])
    def test_dependency_graph(self):
        ev=[{'event_root':'a','predecessor':'0','payload':{'operation_id':'x'}},{'event_root':'b','predecessor':'a','payload':{'operation_id':'y'}},{'event_root':'c','predecessor':'b','payload':{'operation_id':'x'}}]
        g=dependency_graph(ev);self.assertEqual(g['revisions'],[[[0,1],[0,2],[1,2]]]);self.assertNotIn('operation_id',str(g))
    def test_disagreement_never_eligible(self):
        a={'status':'COMPUTED','root':'a'};b={'status':'COMPUTED','root':'b'};r=compare(a,[{'id':'fused','state':'OBSERVED','outcome':b}]);self.assertEqual(r['disposition'],'WITNESS_DISAGREEMENT');self.assertFalse(r['selection_eligible'])
