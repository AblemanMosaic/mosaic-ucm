import hashlib, importlib.util, unittest
from mosaic_aclab import consolidation, systems
from mosaic_aclab.cli import invoke
from mosaic_aclab.core import root,independent
from mosaic_aclab.e_fixtures import exposure_pair,HELPER_IR
from mosaic_aclab.system_fixtures import fixtures

class Consolidation(unittest.TestCase):
    def test_profile_exposure(self):
        ps=exposure_pair();profiles=[consolidation.invalidation_profile(p,root(p)) for p in ps]
        for p,r in zip(ps,profiles):
            self.assertEqual([f['affected_origins'] for f in r['frames']],[f['affected'] for f in independent(p)['frames'][1:]])
        self.assertEqual([len(r['frames'][0]['changed_origins']) for r in profiles],[1,1])
        self.assertEqual([len(r['frames'][0]['affected_origins']) for r in profiles],[95,1])
    def test_integrated(self):
        ps=fixtures()[:4];r=invoke('integrated-review',{'scenarios':ps,'expected_roots':[root(p) for p in ps],'source':HELPER_IR,'source_sha256':hashlib.sha256(HELPER_IR.encode()).hexdigest()})
        self.assertEqual([c['standing'] for c in r['cases']],['MODEL_REVIEW_CANDIDATE_ONLY','HELD','HELD','HELD'])
        self.assertEqual([c['gate_verdict'] for c in r['cases']],['SUPPORTED','CONFLICT','UNDETERMINED','REFUTED'])
        self.assertEqual(r['helper_spec_inputs'],65536);self.assertEqual(r['authority_effect'],'NONE')
    @unittest.skipUnless(importlib.util.find_spec('scipy'),'optional SciPy baseline')
    def test_baseline(self):
        ps=fixtures();
        for p in (ps[0],ps[6],ps[12],ps[15]):
            r=invoke('system-milp',{'problem':p,'expected_problem_root':root(p)})
            self.assertEqual(r['candidate'],systems.oracle(p)['candidate'])
    def test_discovery(self):
        self.assertEqual(len(invoke('discover')['operations']),28)
        self.assertEqual(invoke('discover')['version'],'0.5.0a1')
