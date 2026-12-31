import copy,platform,sys,tempfile,unittest
from pathlib import Path
from mcct_boot4 import parser as p,declarations as d,stream,inventory
from mcct_general2 import frontend as f,source_oracle as o,reference as ir
from mcct_general3 import direct

class Bootstrap4(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.p=p.make();cls.d=d.make()
    def check(self,mod,raw):
        im,src=self.p if mod is p else self.d;expect=mod.reference(raw);self.assertEqual(o.execute(src,raw),expect);self.assertEqual(ir.evaluate(im,raw),expect);return expect
    def test_span_and_tree(self):
        raw=b';ignore\r\n(a(b) c);tail';x=self.check(p,raw);self.assertEqual(p.decode(raw,bytes.fromhex(x['output_hex'])),['a',['b'],'c'])
    def test_lexical_refusal(self):
        for raw in (b'',b'()',b'() ()',b'(x',b'();\x00',b'('*49+b')'*49):self.check(p,raw)
    def test_declaration_index(self):
        self.check(d,p.source());x=self.check(d,d.SOURCE.read_bytes());self.assertEqual(x['status'],'COMPUTED');self.assertEqual(int.from_bytes(bytes.fromhex(x['output_hex'])[:8],'little'),21)
    def test_structural_not_semantic(self):
        raw=next(c['raw'] for c in d.roster() if c['id']=='decl_structural_not_typing');self.assertEqual(self.check(d,raw)['status'],'COMPUTED');self.assertRaises(f.SourceError,f.compile_module,raw)
    def test_tape_receiver(self):
        raw=b'(a)';t=bytearray.fromhex(p.reference(raw)['output_hex']);t[8]=1;self.assertRaises(ValueError,p.decode,raw,bytes(t))
    def test_resource_refusal(self):
        cfg=copy.deepcopy(p.CONFIG);cfg['limits']['allocations']=3;im=f.link([f.compile_module(p.source())],cfg);src=o.check_sources([p.source()],cfg);expected={'status':'RESOURCE_HELD','reason':'ALLOCATIONS'};self.assertEqual(ir.evaluate(im,b'()'),expected);self.assertEqual(o.execute(src,b'()'),expected)
    @unittest.skipUnless(sys.platform=='linux' and platform.machine()=='x86_64','native Linux x86-64')
    def test_native(self):
        with tempfile.TemporaryDirectory() as td:
            for m,model in ((p,self.p),(d,self.d)):
                path=direct.write(model[0],Path(td)/m.__name__.split('.')[-1]);raw=p.source();self.assertEqual(direct.run(path,raw,'rec_ru'),m.reference(raw))
    def test_inventory(self):self.assertEqual(inventory.inventory(),f.read_json(p.ROOT/'spec/maturity4r1-inventory.json'))

class StreamContract(unittest.TestCase):
    def test_partial_reads_and_writes(self):
        s=stream.begin(4,4);s=stream.step(s,'read',chunk=b'a');s=stream.step(s,'read',chunk=b'b');s=stream.step(s,'eof');self.assertEqual(s.received,b'ab');s=stream.step(s,'stage',output=b'xy');self.assertEqual(s.written,0);s=stream.step(s,'publish');s=stream.step(s,'write_ack',count=1);self.assertEqual(s.phase,'WRITE');s=stream.step(s,'write_ack',count=1);self.assertEqual((s.phase,s.written),('COMPLETE',2))
    def test_refusals(self):
        s=stream.begin(1,1);self.assertEqual(stream.step(s,'read',chunk=b'ab').phase,'REFUSED');s=stream.step(s,'eof');r=stream.step(s,'stage',output=b'ab');self.assertEqual((r.phase,r.written),('REFUSED',0));r=stream.step(s,'refuse',reason='SEMANTIC');self.assertEqual((r.phase,r.written),('REFUSED',0))
    def test_invalid_and_partial_failure(self):
        s=stream.begin(2,2);self.assertRaises(ValueError,stream.step,s,'publish');s=stream.step(s,'eof');s=stream.step(s,'stage',output=b'ab');self.assertRaises(ValueError,stream.step,s,'write_ack',count=1);s=stream.step(s,'publish');s=stream.step(s,'write_ack',count=1);s=stream.step(s,'io_fail',reason='IO');self.assertEqual((s.phase,s.written),('ENVIRONMENT_FAILURE',1))
    def test_empty(self):
        s=stream.begin(0,0);s=stream.step(s,'eof');s=stream.step(s,'stage',output=b'');self.assertEqual(stream.step(s,'publish').phase,'COMPLETE')
