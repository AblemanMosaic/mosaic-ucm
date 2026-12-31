import copy,unittest,tempfile,sys,platform
from pathlib import Path
from mcct_general5 import journal as j
from mcct_general4 import journal as old
from mcct_general2 import frontend as f,source_oracle as oracle,reference as ir
from mcct_general3 import direct

class ReusableJournal(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.models={m:j.make(m) for m in j.MODES}
    def match(self,mode,raw):
        im,o=self.models[mode];exp=j.expected(raw,mode);self.assertEqual(oracle.execute(o,raw),exp);self.assertEqual(ir.evaluate(im,raw),exp)
    def test_empty(self):
        for m in j.MODES:self.match(m,b'')
    def test_reuse_mixed(self):
        raw=old.chain([{'text':'long text','list':[1,2,3]},None,{'x':'a'},[True,False],-2]);self.match('plain',raw);self.match('observe',raw)
    def test_padding(self):
        for mod in (55,56,63,0):
            raw=old.chain(['x'*((mod-len(old.chain([''])))%64)]);self.assertEqual(len(raw)%64,mod);self.match('plain',raw)
    def test_observation_contract(self):
        raw=old.chain([1,{'k':'v'}]);im,o=self.models['observe'];x=oracle.execute(o,raw);self.assertEqual(x,j.expected(raw,'observe'));self.assertEqual(len(j.trace_info(raw,x)['rows']),2)
    def test_allocation_bound(self):
        cfg=copy.deepcopy(j.config('plain'));cfg['limits']['allocations']=16;src=j.sources();im=f.link([f.compile_module(s) for s in src],cfg);o=oracle.check_sources(src,cfg);raw=old.chain([None]);exp={'status':'RESOURCE_HELD','reason':'ALLOCATIONS'};self.assertEqual(ir.evaluate(im,raw),exp);self.assertEqual(oracle.execute(o,raw),exp)
    def test_refusal_staged(self):
        raw=old.chain([1,2])[:-1]
        for m in j.MODES:self.match(m,raw)
    @unittest.skipUnless(sys.platform=='linux' and platform.machine()=='x86_64','native Linux x86-64')
    def test_native_and_mapping(self):
        raw=old.chain([1,2]);parent=direct.build(old.make()[0])[2];mapping=lambda x:x['layout']['stack_start']+x['stack_bytes']
        with tempfile.TemporaryDirectory() as tmp:
            for m in j.MODES:
                im,_=self.models[m];p=direct.write(im,Path(tmp)/m);self.assertEqual(direct.run(p,raw,'rec_ru'),j.expected(raw,m));self.assertEqual(direct.run(p,raw[:-1],'rec_ru'),old.refuse());self.assertLess(mapping(direct.build(im)[2]),mapping(parent))
