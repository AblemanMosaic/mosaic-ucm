import hashlib,platform,sys,tempfile,unittest,subprocess
from pathlib import Path
from mcct_common import ROOT,digest,read
from mosaic_mcct.substrate3.pipeline import chain_reference,validate_case,DOMAIN,event_digest,COMPONENTS
from mosaic_mcct.substrate3.fixtures import cases
from mosaic_mcct.substrate3.campaign import source,chain_cases
from mosaic_mcct.substrate3.handoff import inventory,receiver_plan,host_preflight
from mosaic_mcct.selfhost3.api import seed
from mosaic_mcct.selfhost2.campaign import putexe
from mosaic_mcct.selfhost.campaign import native_run
from mosaic_mcct.selfhost.model import parse
class Substrate3(unittest.TestCase):
    def test_source_bindings(self):
        self.assertEqual(set(inventory()['components']),set(COMPONENTS))
        for n in COMPONENTS:self.assertEqual(digest(source(n)),inventory()['components'][n]['source_sha256'])
        self.assertEqual(parse(source('receipt_fold'))['source_sha256'],digest(source('receipt_fold')))
    def test_renderer(self):
        q=subprocess.run([sys.executable,'-B',str(ROOT/'tools/render-substrate3.py'),'--check'],capture_output=True);self.assertEqual(q.returncode,0,q.stderr)
    def test_reference_chain(self):
        a=b'a'*32;b=b'b'*32;h=hashlib.sha256(DOMAIN+bytes(32)+a).digest();j=hashlib.sha256(DOMAIN+h+b).digest();self.assertEqual(chain_reference([a,b]),h+j);self.assertEqual(chain_reference([]),b'')
    def test_fixtures(self):
        cs=list(cases());self.assertEqual(len(cs),43);self.assertEqual(len({c['id'] for c in cs}),43)
        for c in cs:self.assertEqual(validate_case(c),c)
        self.assertEqual(sum(not c['compute'] for c in cs),2)
        for d in ({**cs[0],'max_steps':0},{**cs[0],'expected':True},{**cs[0],'op':'JMP'}):
            with self.assertRaises(ValueError):validate_case(d)
    def test_handoff_no_authority(self):
        p=receiver_plan();self.assertEqual(p['authority_effect'],'NONE');self.assertEqual(p['receiver_modes']['ACTIVE_SYSTEM']['standing'],'HELD');self.assertEqual(host_preflight()['installations'],0)
    @unittest.skipUnless(sys.platform=='linux' and platform.machine()=='x86_64','Linux x86-64 only')
    def test_actual_native_fold(self):
        with tempfile.TemporaryDirectory() as t:
            d=Path(t);s=seed('compact');p=putexe(d/'seed',s['elf']);st,b=native_run(p,s['source']);self.assertEqual(st,0);c=putexe(d/'compiler',b);st,b=native_run(c,source('receipt_fold'));self.assertEqual(st,0);q=putexe(d/'fold',b)
            for n,raw,valid in chain_cases():
                st,out=native_run(q,raw)
                if valid:self.assertEqual((st,out),(0,chain_reference([raw[i:i+32] for i in range(0,len(raw),32)])),n)
                else:self.assertNotEqual(st,0,n);self.assertEqual(out,b'')
