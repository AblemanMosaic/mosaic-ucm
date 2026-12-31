import sys,json,unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R))
import ultra_cli as cli
from ultra_cli import ultra,atlas_b,retrieval
class CoreTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.s=ultra.Store(R/'legend/v4');cls.addClassCleanup(cls.s.close)
 def test_all_records(self):self.assertEqual(len(self.s.all()),803);self.assertEqual(self.s.meta['counts']['ADMISSION_REF'],0)
 def test_exact_source_files(self):
    for row in cli.PINS['origins']:self.assertEqual(ultra.sha((R/row['path']).read_bytes()),row['sha256'])
 def test_all_addresses(self):
    for row in self.s.directory:
        x=self.s.get(ultra.address(self.s.meta,row));self.assertEqual(x['root'],row['record_root'])
 def test_original_rank(self):
    ix=retrieval.Index(self.s.directory);ix.verify();self.assertEqual(len(ix.keys),54)
    for q in ultra.read(R/'data/queries.json'):
        for method in ['OVERLAP','BM25_BINARY']:self.assertEqual(ix.rank(q['query'],method),ix.reference(q['query'],method));self.assertEqual(ix.rank(q['query'],method),ix.list_rank(q['query'],method))
 def test_screens(self):
    c={'id':'ordinary','subject_root':'0'*64,'facts':[]};ix=retrieval.Index(self.s.directory)
    for k in ix.keys:
        r=cli.screen(self.s,k,c);self.assertEqual(r['CM1_admission'],'NOT_ESTABLISHED');self.assertFalse(r['execution_authorized'])
 def test_four_values(self):
    def fact(i,field,v):return {'id':str(i),'scope':'whole','field':field,'value':v,'basis':'DECLARED','unit':None,'evidence_refs':['fixture']}
    a=[fact(1,'dependency.independent',True),fact(2,'hardware.isa_supported',True),fact(3,'procedure.tails_handled',True)]
    for facts,expected in [(a,'TRUE'),(a[:2],'UNKNOWN'),([a[0],{**a[1],'value':False},a[2]],'FALSE'),(a+[fact(4,'hardware.isa_supported',False)],'CONFLICTING')]:
        r=cli.screen(self.s,'O028',{'id':'fixture','subject_root':'0'*64,'facts':facts});self.assertEqual(r['truth'],expected);self.assertFalse(r['execution_authorized']);self.assertTrue(r['S_obligations'])
 def test_recipes(self):
    for row in self.s.directory:
        if row['kind']=='RECIPE':
            x=cli.invoke(self.s,'compose',{'key':row['key'],'context':{'id':'fixture','subject_root':'0'*64,'facts':[]}});self.assertFalse(x['execution_authorized']);self.assertGreater(x['open_obligations'],0)
 def test_rank_and_screen_budget(self):
    x=cli.invoke(self.s,'investigate',{'query':'checkpoint replay','method':'BM25_BINARY','budget':4,'hints':['O028'],'context':{'id':'fixture','subject_root':'0'*64,'facts':[]}});self.assertLessEqual(len(x['rows']),4);self.assertEqual(x['rows'][0]['record']['key'],'O028');self.assertTrue(any('LEXICAL_RANK' in r['origin'] for r in x['rows']))
