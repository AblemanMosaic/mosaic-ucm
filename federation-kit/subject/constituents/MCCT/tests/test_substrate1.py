import hashlib,sys,platform,tempfile,unittest,subprocess
from pathlib import Path
from mosaic_mcct.substrate1.api import source,pack_projection,decode_result,STATUS
from mosaic_mcct.substrate1.fixtures import calc,MIN,MAX,vm_cases
from mosaic_mcct.selfhost.model import parse
from mosaic_mcct.selfhost3.api import seed
from mosaic_mcct.selfhost.campaign import native_run
from mosaic_mcct.selfhost2.campaign import putexe
from mcct_common import ROOT,digest

class Substrate1(unittest.TestCase):
    def test_sources_parse(self):
        for n in ('sha256','ucl_native_i64'):self.assertEqual(parse(source(n))['source_sha256'],digest(source(n)))
    def test_fixture_denominator(self):
        r=list(vm_cases());self.assertEqual(len(r),1163);self.assertEqual(len({x['name'] for x in r}),len(r));self.assertEqual(calc('DIV',-7,3),(-2,None));self.assertEqual(calc('MOD',-7,3),(-1,None));self.assertEqual(calc('MUL',MIN,-1),(None,'NATIVE_I64_OVERFLOW'))
    def test_abi_commitment(self):
        p=b'UCLN';h=digest(p);self.assertEqual(pack_projection(p,h),bytes.fromhex(h)+p)
        with self.assertRaises(ValueError):pack_projection(p,'0'*64)
        r=b'\x00'+(-1).to_bytes(8,'little',signed=True)+(4).to_bytes(8,'little')+bytes.fromhex(h);self.assertEqual(decode_result(r,h,-1)['result_i64'],-1)
        with self.assertRaises(ValueError):decode_result(r,h,1)
        with self.assertRaises(ValueError):decode_result(r,'0'*64)
        for k,v in STATUS.items():self.assertEqual(decode_result(bytes([k]),h)['reason'],v)
    @unittest.skipUnless(sys.platform=='linux' and platform.machine()=='x86_64','Linux x86-64 only')
    def test_actual_native_digest(self):
        with tempfile.TemporaryDirectory() as t:
            d=Path(t);b=seed('compact');p=putexe(d/'seed',b['elf']);s,elf=native_run(p,b['source']);self.assertEqual(s,0);q=putexe(d/'compiler',elf);s,elf=native_run(q,source('sha256'));self.assertEqual(s,0);h=putexe(d/'hash',elf)
            for raw in (b'',b'abc',bytes(range(256)),b'a'*56):self.assertEqual(native_run(h,raw),(0,hashlib.sha256(raw).digest()))
    def test_renderer(self):
        q=subprocess.run([sys.executable,'-B',str(ROOT/'tools/render-substrate1.py'),'--check'],capture_output=True);self.assertEqual(q.returncode,0,q.stderr)
