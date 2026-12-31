import json, shutil, subprocess, sys, tempfile, unittest
from pathlib import Path
from mcct_portable9 import rebuild as r,fast_model as fast
from mcct_portable5 import emit, model, campaign as prior
from mcct_boot4r4 import model as boot

class Catalog(unittest.TestCase):
    def test_stage_roster(self):
        self.assertEqual(tuple(n for n,_,_ in r.catalog()),r.STAGES)
    def test_exact_twelve_sources(self):
        self.assertEqual(sum(len(ss) for _,ss,_ in r.catalog()),12)
    def test_contract_scope(self):
        a=json.loads((r.ROOT/'spec/maturity5r8-abi.json').read_text())
        self.assertEqual(a['stages'],list(r.STAGES));self.assertFalse(a['model']['hardware_evidence']);self.assertEqual(a['turn4_external_disposition'],'HELD')
    def test_shell_syntax(self):
        if shutil.which('sh') is None:self.skipTest('POSIX shell required')
        self.assertEqual(subprocess.run(['sh','-n',str(r.ROOT/'tools/hlir-portable-rebuild.sh')]).returncode,0)
    def test_authorization(self):
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp)/'new';self.assertRaisesRegex(ValueError,'AUTHORIZATION',r.qualify,d,False);self.assertFalse(d.exists())
    def test_output_isolation(self):
        self.assertRaisesRegex(ValueError,'OUTPUT_INSIDE_SOURCE',r.require_external,r.ROOT/'new')
    def test_scalar_description(self):
        self.assertEqual(r.desc({'status':'COMPUTED','value':42}),{'status':'COMPUTED','value':42})

@unittest.skipUnless(sys.platform=='linux' and sys.byteorder=='little' and shutil.which('gcc'),'Linux/GCC model build required')
class Model(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory();cls.addClassCleanup(cls.tmp.cleanup);p=Path(cls.tmp.name)/'engine.so'
        if not Path('/usr/include/openssl/evp.h').exists():raise unittest.SkipTest('OpenSSL headers needed')
        fast.build(p);cls.engine=fast.Engine(p);cls.image=prior.specimen()[2]
        cls.progs={t:emit.build(cls.image,t)[0]['entry.elf'] for t in r.TARGETS}
    def compare(self,target,raw,limit,chunk):
        b=self.progs[target];a=model.ProcessModel(target,b).run(raw,'u64',max_steps=limit,chunk=chunk);v=self.engine.process(target,b).run(raw,'u64',max_steps=limit,chunk=chunk);self.assertEqual(a,v);return v
    def test_arm_model_trace(self):
        self.assertEqual(self.compare('aarch64',b'',100000,3)['outcome'],{'status':'COMPUTED','value':42})
    def test_riscv_model_trace(self):
        self.assertEqual(self.compare('riscv64',b'',100000,3)['outcome'],{'status':'COMPUTED','value':42})
    def test_step_hold_trace(self):
        for t in r.TARGETS:self.assertEqual(self.compare(t,b'',2,17)['outcome'],{'status':'MODEL_HELD','reason':'STEP_LIMIT'})
    def test_input_bound(self):
        for t in r.TARGETS:self.compare(t,b'abc',100000,1)
    def test_request_ceiling(self):
        p=self.engine.process('aarch64',self.progs['aarch64']);self.assertRaisesRegex(ValueError,'MODEL_REQUEST',p.run,b'','u64',1000000001)
