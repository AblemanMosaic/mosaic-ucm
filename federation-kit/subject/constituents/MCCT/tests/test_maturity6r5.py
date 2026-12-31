import json,tempfile,unittest
from pathlib import Path
from mcct_substrate6r5 import model as m
from mcct_boot4.campaign import seal

class Turn6R005(unittest.TestCase):
    def test_content_identity(self):
        with tempfile.TemporaryDirectory() as d:
            c=m.CAS(Path(d)/'cas');a=c.put(b'fixture');self.assertEqual(a,c.put(b'fixture'));self.assertEqual(c.get(a),b'fixture');self.assertEqual(len(m.exact_tree(c.store)),1)
    def test_snapshot_keeps_paths(self):
        with tempfile.TemporaryDirectory() as d:
            c=m.CAS(Path(d)/'cas');x={'r004/a':b'x','r005/a':b'x','r005/b':b'y'};self.assertEqual(c.restore(c.snapshot(x)),x);self.assertEqual(len(m.exact_tree(c.store)),2)
    def test_missing_object(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(FileNotFoundError):m.CAS(Path(d)).get(m.blob(b'absent'))
    def test_content_size_binding(self):
        with tempfile.TemporaryDirectory() as d:
            c=m.CAS(Path(d));a=c.put(b'x')
            with self.assertRaises(ValueError):c.get({**a,'bytes':2})
    def test_relative_names(self):
        self.assertEqual(m.path_ok('r004/held.bin').as_posix(),'r004/held.bin')
        for n in ('','../file','/file','a\\b','a/./b'):
            with self.subTest(n=n),self.assertRaises(ValueError):m.path_ok(n)
    def test_materialize_new_output_only(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'new';m.materialize({'a/b':b'x'},p);self.assertEqual(m.exact_tree(p),{'a/b':b'x'})
            with self.assertRaises(FileExistsError):m.materialize({'a/b':b'y'},p)
    def test_context_preserves_unknowns(self):
        facts={'parent_roots':{'subject_root':'s','correspondence_root':'c','occurrence_root':'o'}};v=m.context(facts);fields={x['field'] for x in v['facts']};self.assertNotIn('observation.intermediate_not_required',fields);self.assertNotIn('dependency.complete',fields);self.assertIn('governance.negative_result_contextual',fields)
    def test_revision_commitment(self):
        t={'h_body':'t','commitments':{'H_s':'s'}};c={'binding':{'binding_root':'b'},'receipt':{'receipt_hash':'r'}};a=m.revision('R004',None,{'a':m.blob(b'a')},t,c);b=m.revision('R005',a['revision_root'],a['state_index'],t,c);self.assertNotEqual(a['revision_root'],b['revision_root']);self.assertEqual(b['parent_revision_root'],a['revision_root']);self.assertEqual(b['authority_effect'],'NONE')
    def test_lineage_history_preserves_predecessor(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);t={'h_body':'t','commitments':{}};c={'binding':{'binding_root':'b'},'receipt':{'receipt_hash':'r'}};a=m.revision('R004',None,{'r004/a':m.blob(b'x')},t,c);b=m.revision('R005',a['revision_root'],{**a['state_index'],'r005/b':m.blob(b'y')},t,c);l={'schema':'mcct.t6r5.lineage.v1','parent_archive_sha256':m.PARENT_EVIDENCE,'authority_effect':'NONE','head':b['revision_root'],'revisions':[a,b]};m.save(p/'lineage.json',l);seal(p);self.assertEqual(m.open_lineage(p),l)
    def test_abi_boundary(self):
        a=json.loads((m.ROOT/'spec/maturity6r5-abi.json').read_bytes());self.assertEqual(a['authority_effect'],'NONE');self.assertEqual(a['production_authority'],'NONE');self.assertFalse(a['effect_reexecution']);self.assertEqual(a['parent']['commit'],m.PARENT_COMMIT)
