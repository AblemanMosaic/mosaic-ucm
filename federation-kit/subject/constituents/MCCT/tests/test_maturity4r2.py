import platform,sys,tempfile,unittest,struct
from pathlib import Path
from mcct_boot4r2 import semantic as s
from mcct_general2 import frontend as f,reference as ir,source_oracle as oracle
from mcct_general3 import direct

class NativeSemantic(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.im,cls.src=s.make()
    def check(self,raw):
        a=s.reference(raw);self.assertEqual(a,ir.evaluate(self.im,raw));self.assertEqual(a,oracle.execute(self.src,raw));self.assertEqual(s.oracle_accept(raw),a['status']=='COMPUTED');return a
    def test_binding_targets_and_types(self):
        raw=s.sample('(let x (u64 7) (add x x))');x=self.check(raw);t=bytes.fromhex(x['output_hex']);rows=list(s.ROW.iter_unpack(t[8:]));targets=[target for ty,target in rows if target];self.assertEqual(len(targets),2);self.assertEqual(targets[0],targets[1]);self.assertTrue(all(ty==1 for ty,target in rows if target))
    def test_record_and_reference(self):
        for expr in ('(field 0 (record rec_ubr (u64 8) true (alloc (u64 1))))','(let a (alloc (u64 2)) (let x (store a (u64 1) (u64 7)) (load a (u64 1))))'):
            self.assertEqual(self.check(s.sample(expr))['status'],'COMPUTED')
    def test_call_and_effects(self):
        r=s.sample('(call b f (u64 9))',eff='input',imports='(import b f (params u64) (returns u64) (effects input))');self.assertEqual(self.check(r)['status'],'COMPUTED');self.assertEqual(self.check(r.replace(b'(effects input)',b'(effects none)',1))['status'],'REFUSED')
    def test_static_refusals(self):
        for raw in (s.sample('missing'),s.sample('(u64 18446744073709551616)'),s.sample('(if true (u64 1) false)'),s.sample('(let x (u64 1) x)',params='(x u64)')):self.assertEqual(self.check(raw)['status'],'REFUSED')
    def test_projection_bridge(self):
        raw=s.sample('(u64 2)');t=bytes.fromhex(self.check(raw)['output_hex']);obj=s.receive(raw,t);self.assertEqual(obj,f.compile_module(raw));self.assertEqual(obj,f.validate_object(obj))
    def test_projection_binding(self):
        raw=s.sample('(u64 2)');t=bytes.fromhex(s.reference(raw)['output_hex']);self.assertRaises(ValueError,s.receive,raw,t[:-1]);self.assertRaises(ValueError,s.receive,s.sample('false'),t)
    def test_record_code(self):
        self.assertEqual(s.code('rec_ubr'),64+1+2*4+3*16);self.assertEqual(s.code('rec_uuuuuuuu'),65536+sum(1<<(i*2) for i in range(8)))
    @unittest.skipUnless(sys.platform=='linux' and platform.machine()=='x86_64','native Linux x86-64')
    def test_native_self_subject_and_hold(self):
        with tempfile.TemporaryDirectory() as td:
            p=direct.write(self.im,Path(td)/'direct');raw=s.SOURCE.read_bytes();self.assertEqual(direct.run(p,raw,'rec_ru'),s.reference(raw));r=s.resource_case()['raw'];self.assertEqual(s.reference(r)['status'],'COMPUTED');self.assertEqual(direct.run(p,r,'rec_ru'),{'status':'RESOURCE_HELD','reason':'CALL_DEPTH'})
