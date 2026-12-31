import copy, tempfile, unittest
from pathlib import Path
import release as r
import ucm02 as u
import orchestrate as o

class ReleaseTests(unittest.TestCase):
    def fixture(self):
        body={'edition':'UCM02.T4.R001','lifecycle_predecessor':{'correspondence_root':'a'*64},'release_policy':{'live_activation':False,'auto_update':False,'public_release':False},'external_gates':u.spec('release-gates.json')['gates'],**o.BOUND}
        return {**body,'candidate_root':o.root('UCM02.T4.CANDIDATE.V1',body)}
    def test_pin_union(self):
        p=r.pins();self.assertEqual(len(p),22);self.assertEqual(sum(len(x['aliases']) for x in p.values()),25)
    def test_pin_aliases(self):
        self.assertEqual(len(r.pins()['MCCT-MATURITY-T6-R004-EVIDENCE.zip']['aliases']),2)
        self.assertEqual(len(r.pins()['supplementary-r001(1).zip']['aliases']),2)
    def test_gate_roster(self):
        gs=u.spec('release-gates.json')['gates'];self.assertEqual(len({g['id'] for g in gs}),14);self.assertTrue(all(g['status']=='HELD' and g['discharge']=='EXTERNAL_ONLY' for g in gs))
    def test_content_staging(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);src=root/'a';src.mkdir();(src/'different-name.zip').write_bytes(b'abc');pin={'expected.zip':{**u.identity(b'abc'),'aliases':['test']}}
            out=root/'b';res=r.stage([src],out,pin);self.assertEqual(res['count'],1);self.assertEqual((out/'expected.zip').read_bytes(),b'abc');self.assertEqual((src/'different-name.zip').read_bytes(),b'abc')
    def test_missing_input(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);out=root/'out';pin={'expected.zip':{**u.identity(b'abc'),'aliases':[]}}
            with self.assertRaises(ValueError):r.stage([root],out,pin)
            self.assertFalse(out.exists())
    def test_existing_directory(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);out=root/'out';out.mkdir();(out/'original').write_bytes(b'old')
            with self.assertRaises(ValueError):r.stage([root],out,{})
            self.assertEqual((out/'original').read_bytes(),b'old')
    def test_source_manifest(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);(root/'a').write_bytes(b'a');(root/'SOURCE-SHA256SUMS').write_text(u.digest(b'a')+'  a\n');self.assertEqual(r.source_identity(root)['entries'],1)
    def test_review_pin_requires_explicit_root(self):
        c=self.fixture()
        with self.assertRaises(ValueError):r.review_plan(c,'a'*64,'latest')
    def test_review_pin_requires_parent(self):
        c=self.fixture()
        with self.assertRaises(ValueError):r.review_plan(c,'b'*64,c['candidate_root'])
    def test_review_rollback_exact(self):
        c=self.fixture();p=r.review_plan(c,'a'*64,c['candidate_root']);self.assertEqual(p['before'],p['rollback']);self.assertEqual(p['before_sha256'],p['rollback_sha256']);self.assertEqual(p['selected']['deployment_effect'],'NONE');self.assertEqual(p['status'],'PROPOSAL_ONLY_NO_DISPATCH');self.assertEqual(len(p['external_holds']),14)
    def test_candidate_unchanged(self):
        c=self.fixture();before=copy.deepcopy(c);r.review_plan(c,'a'*64,c['candidate_root']);self.assertEqual(c,before)
    def test_review_template_no_acceptance(self):
        c=self.fixture();x=r.reviewer_template(c);self.assertEqual(x['disposition'],'NOT_RUN');self.assertIsNone(x['reviewer']);self.assertTrue(all(y['disposition']=='HELD' and not y['evidence'] for y in x['gates']))
    def test_candidate_root(self):
        c=self.fixture();self.assertEqual(r.check_candidate(c),c['candidate_root']);c['edition']='other'
        with self.assertRaises(ValueError):r.check_candidate(c)

if __name__=='__main__':unittest.main()
