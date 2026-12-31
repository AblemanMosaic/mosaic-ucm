import unittest,tempfile,sys,platform,subprocess,struct
from pathlib import Path
from mcct_common import ROOT,env
from mosaic_mcct.bootstrap.encoder import stage0,reference,pack,model_encode,values,SOURCE,OPS
from mosaic_mcct.bootstrap.application import build_encoder_app,build_chain_app
from mosaic_mcct.bootstrap.campaign import encoder_cases
from mosaic_mcct.bootstrap import chain
from mosaic_mcct.hlir2.model import evaluate
from mcct_g.machine import execute
class Bootstrap(unittest.TestCase):
    def test_closed_registry(self):
        self.assertEqual([x['id'] for x in OPS],list(range(26)));good,bad=encoder_cases()
        for r in good[::12]+bad:
            v=reference(r);o=evaluate(SOURCE.read_bytes(),values(r));self.assertEqual(o['status'],'REFUSED' if v is None else 'OK')
            if v is not None:self.assertEqual(o['value'],v)
    def test_exact_seed_and_repeat(self):
        p,r=stage0();self.assertEqual(p,stage0()[0]);self.assertEqual(len(p['code']),4*len(r));self.assertEqual(model_encode(p['code'],r[:16],p['receipt']['stack_bytes'])[0],p['code'][:64])
    def test_chain_language(self):
        rs=list(chain.records());self.assertEqual(len(rs),1555);self.assertEqual(len({tuple(r) for r in rs}),1555)
        for r in rs[::73]:
            c=chain.expected_code(r);self.assertEqual(len(c),28);self.assertEqual(evaluate(chain.CHAIN_SOURCE.read_bytes(),chain.values(r))['value'],list(struct.unpack('<7I',c)));self.assertEqual(execute(c,64,True,[0x80000000,0xffffffff])['outcome']['value'],chain.semantic(r,0x80000000,0xffffffff))
    @unittest.skipUnless(sys.platform=='linux' and platform.machine()=='x86_64','native x86 Linux only')
    def test_native_tools(self):
        p,records=stage0();r=[2,1,6,0,0]
        for f,rs,bad,expected in [(build_encoder_app,records,[99,0,0,0,0],p['code']),(build_chain_app,[r],[1,7,0,0,0],chain.expected_code(r))]:
            a=f();self.assertEqual(a,f());
            with tempfile.TemporaryDirectory() as d:
                exe=Path(d)/'app';exe.write_bytes(a['elf']);exe.chmod(0o700)
                for data,status,result in [(pack(rs),0,expected),(pack([rs[0],bad]),4,b''),(pack([rs[0]])+b'\x00',5,b'')]:
                    q=subprocess.run([str(exe)],input=data,capture_output=True,env={**env(),'PATH':'/nonexistent'},timeout=10);self.assertEqual((q.returncode,q.stdout,q.stderr),(status,result,b''))
