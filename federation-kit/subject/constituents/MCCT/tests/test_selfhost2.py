import unittest,platform,sys,tempfile,subprocess
from pathlib import Path
from mcct_common import env
from mosaic_mcct.selfhost.model import parse,SH2_PROFILE
from mosaic_mcct.selfhost.native import build
from mosaic_mcct.selfhost2.api import seed
from mosaic_mcct.selfhost2.fixtures import COMPILER,arith_source,expected_arith,invalid_sources
from mosaic_mcct.selfhost2.trace import reference_trace,decode_trace
import struct
class Selfhost2(unittest.TestCase):
    def test_extended_profile(self):
        a=parse(COMPILER.read_bytes());self.assertEqual(a['ir']['schema'],SH2_PROFILE);self.assertGreater(len(a['ir']['functions']),48)
        raw=arith_source('u32','add');self.assertEqual(parse(raw)['ir']['schema'],'mcct.hlir.selfhost.arena.v1');self.assertRaises(ValueError,parse,raw.replace(b'(input 16)',b'(input 65537)'))
    def test_seed_determinism(self):
        a=seed();b=seed();self.assertEqual(a,b);self.assertEqual(a['source'],COMPILER.read_bytes());self.assertGreater(len(a['elf']),4096)
    def test_reference_projection(self):
        raw=arith_source('u64','udiv');t=reference_trace(raw);self.assertEqual(t,reference_trace(b'; comment\n'+raw));self.assertGreater(len(decode_trace(t)),0)
    @unittest.skipUnless(sys.platform=='linux' and platform.machine()=='x86_64','Linux x86-64 only')
    def test_actual_native_bootstrap(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);a=seed();src=a['source'];x=p/'stage1';x.write_bytes(a['elf']);x.chmod(0o700)
            def invoke(exe,data):
                r=subprocess.run([str(exe)],input=data,capture_output=True,env={**env(),'PATH':'/nonexistent'},timeout=10);self.assertEqual(r.stderr,b'');return r.returncode,r.stdout
            st,b=invoke(x,src);self.assertEqual(st,0);self.assertNotEqual(a['elf'],b);y=p/'stage2';y.write_bytes(b);y.chmod(0o700);st,c=invoke(y,src);self.assertEqual((st,c),(0,b));z=p/'stage3';z.write_bytes(c);z.chmod(0o700);self.assertEqual(invoke(z,src),(0,c))
            self.assertEqual(invoke(z,b'(inspect '+src+b')'),(0,reference_trace(src)))
            raw=arith_source('u64','mul');st,e=invoke(z,raw);self.assertEqual(st,0);self.assertEqual(invoke(y,b'; annotation\n'+raw),(0,e));app=p/'app';app.write_bytes(e);app.chmod(0o700);inp=(2**64-1,7);self.assertEqual(invoke(app,struct.pack('<QQ',*inp)),expected_arith('u64','mul',*inp))
            for n,r in invalid_sources():self.assertEqual(invoke(z,r),(10,b''),n)
            self.assertEqual(invoke(z,b' '*65537),(2,b''))
