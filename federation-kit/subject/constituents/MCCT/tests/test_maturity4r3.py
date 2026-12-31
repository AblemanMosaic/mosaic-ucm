"""Ordinary fixed local object/link contract tests; no adversarial campaign."""
import struct,tempfile,unittest,sys
from pathlib import Path
from mcct_boot4r3 import model as m
from mcct_general3 import direct
from mcct_general2 import frontend as f

class ObjectLinkTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.tmp=tempfile.TemporaryDirectory();root=Path(cls.tmp.name);cls.paths={}
  for lane in m.CONFIGS:
   im,_=m.make(lane);cls.paths[lane]=direct.write(im,root/lane)
 @classmethod
 def tearDownClass(cls):cls.tmp.cleanup()
 def emit(self,s):
  out=direct.run(self.paths['object'],s,'rec_ru');self.assertEqual(out,m.object_reference(s));self.assertEqual(out['status'],'COMPUTED');return m.raw(out)
 def link(self,objects,entry):
  r=m.frame(objects,entry);out=direct.run(self.paths['link'],r,'rec_ru');self.assertEqual(out,m.link_reference(r));return out
 def test_native_source_complete_object(self):
  s=m.simple('a','(let x (u64 7) (add x x))');b=self.emit(s);raw,n,rows=m.unpack_object(b);self.assertEqual(raw,s);self.assertEqual(n,m.name('a'));self.assertEqual(rows[0][2:7],(1,1,0,1,0))
 def test_native_dense_expression_records(self):
  s=m.simple('a','(let x (u64 7) (add x x))');b=self.emit(s);_,_,_,n,sl,tl,dl,yl=m.H.unpack_from(b);off=m.H.size+n*m.ROW.size+sl+tl+dl+yl;rows=list(m.EXPR.iter_unpack(b[off:]));self.assertEqual([x[1] for x in rows],[m.OP[k] for k in ['let','u64','add','var','var']]);self.assertEqual(rows[-1][3],rows[-2][3]);self.assertGreater(rows[-1][3],0)
 def test_native_source_refusal(self):
  s=m.simple('a','(add true (u64 0))');self.assertEqual(direct.run(self.paths['object'],s,'rec_ru'),m.REFUSED)
 def test_cross_module_link_and_order(self):
  c=m.link_cases()[1];o=[self.emit(s) for s in c['sources']];a=self.link(o,c['entry']);b=self.link(o[::-1],c['entry']);self.assertEqual(a,b);data=m.raw(a);magic,entry,token,count,size=m.LH.unpack_from(data);self.assertEqual((magic,entry,count),(m.LNK,1,1));self.assertEqual(m.LINKROW.unpack_from(data,40+size)[::2],(1,2))
 def test_unresolved_import(self):
  c=next(c for c in m.link_cases() if c['id']=='missing_donor');self.assertEqual(self.link([self.emit(s) for s in c['sources']],c['entry']),m.REFUSED)
 def test_cross_module_signature_effect_and_visibility(self):
  for c in m.link_cases():
   if c['id'] in ('parameter_mismatch','effect_mismatch','private_export','return_mismatch'):
    with self.subTest(id=c['id']):self.assertEqual(self.link([self.emit(s) for s in c['sources']],c['entry']),m.REFUSED)
 def test_record_output_entry(self):
  c=next(c for c in m.link_cases() if c['id']=='record_entry');self.assertEqual(self.link([self.emit(s) for s in c['sources']],c['entry'])['status'],'COMPUTED')
 def test_application_and_compiler_modules(self):
  for id in ('r005_reusable_journal','r003_object_compiler'):
   c=next(c for c in m.link_cases() if c['id']==id)
   with self.subTest(id=id):self.assertEqual(self.link([self.emit(s) for s in c['sources']],c['entry'])['status'],'COMPUTED')
 def test_framing_boundaries(self):
  for id,raw in m.frame_cases():
   with self.subTest(id=id):self.assertEqual(direct.run(self.paths['link'],raw,'rec_ru'),m.REFUSED)
 def test_receiver_reconstructs_exact_object(self):
  b=self.emit(m.simple('a'));s,n,rows=m.unpack_object(b);self.assertEqual(m.object_reference(s),m.computed(b));self.assertEqual(len(rows),1)

if __name__=='__main__':unittest.main()
