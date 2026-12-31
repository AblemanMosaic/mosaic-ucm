import io
import json
import unittest
from zipfile import ZipFile
from pathlib import Path
import ucm02 as u

class ContractTests(unittest.TestCase):
    def test_projection_roster(self):
        c=u.spec('jurisdictions.json')
        self.assertEqual(len(c['projections']),13)
        self.assertEqual(len({r['key'] for r in c['projections']}),13)
        self.assertEqual(len({r['address'] for r in c['projections']}),13)
    def test_governance_boundary(self):
        self.assertEqual(u.spec('abi.json')['authority_effect'],'NONE')
        self.assertEqual(u.spec('jurisdictions.json')['standing'],'PROPOSED_CROSSWALK')
    def test_lock(self):
        l=u.spec('source-lock.json')
        self.assertEqual(len(l['inputs']),9)
        self.assertEqual(len(l['revisions']),6)
        self.assertEqual(l['mcct_commit'],l['revisions']['T6R006'])
    def test_pointer(self):
        self.assertEqual(u.ptr({'a/b':{'x~y':[0,None,False]}},'/a~1b/x~0y/0'),0)
        self.assertIsNone(u.ptr({'a/b':{'x~y':[0,None,False]}},'/a~1b/x~0y/1'))
        self.assertIs(u.ptr({'a/b':{'x~y':[0,None,False]}},'/a~1b/x~0y/2'),False)
    def test_manifest(self):
        files={'value.json':b'{}\n'}
        files['SHA256SUMS']=(u.digest(files['value.json'])+'  value.json\n').encode()
        self.assertEqual(u.verify_manifest(files),1)
    def test_zip_readback(self):
        b=io.BytesIO()
        with ZipFile(b,'w') as z:z.writestr('root/item.json','{"value":0}')
        x=u.unzip(b.getvalue(),'root/')
        ob=u.bind({'a':x},'a','item.json','/value')
        self.assertEqual(ob['value'],0)
        self.assertEqual(ob['member_sha256'],u.digest(x['item.json']))
    def test_canonical(self):
        self.assertEqual(u.canonical({'b':False,'a':0}),b'{"a":0,"b":false}\n')
    def test_identity(self):
        self.assertEqual(u.identity(b'abc'),{'bytes':3,'sha256':'ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad'})

if __name__=='__main__':unittest.main()
