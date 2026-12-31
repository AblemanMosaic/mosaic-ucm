import unittest
from mosaic_aclab.core import *
from mosaic_aclab.cli import invoke
from mosaic_aclab.fixtures import training,transfer,make
from mosaic_aclab.experiment import fit,select
from mosaic_aclab.realizations import ARMS

class Core(unittest.TestCase):
    def test_all_fixtures(self):
        for q in training()+transfer():
            obs=independent(q)
            self.assertEqual(check(q,obs,root(q))['standing'],'EXACT_FINITE_CORRESPONDENCE')
    def test_exact_roster_patch(self):
        q={'schema':SCHEMA,'id':'test','domain':'compiler-cfg','vertices':['a','b','c','d'],'revisions':[[[0,1],[1,2]],[[0,1],[1,3]],[[0,1],[1,3]]],'scope':'EXACT_DECLARED_FINITE_GRAPH'}
        f=independent(q)['frames'];self.assertEqual(f[0]['rows'],[[0,1,2],[1,2],[2],[3]]);self.assertEqual(f[1]['rows'],[[0,1,3],[1,3],[2],[3]]);self.assertEqual(f[1]['affected'],[0,1]);self.assertEqual(f[2]['affected'],[])
    def test_query_path_cut(self):
        q=make('compiler-cfg','local',n=32,updates=2)
        for s,t in [(0,0),(0,2),(2,0),(0,31)]:
            w=query(q,0,s,t);c=verify_query(q,w,root(q),root(w));self.assertTrue(c['standing'].startswith('CHECKED'));self.assertEqual(w['kind']=='PATH',t in independent(q)['frames'][0]['rows'][s])
    def test_stale_pin(self):
        q=training()[0];w=query(q,0,0,0)
        with self.assertRaisesRegex(ValueError,'QUERY_PIN'):verify_query(q,w,'0'*64,root(w))
    def test_selection(self):
        records=[{'domain':'compiler-cfg','feature_key':feature_key(q),'median_ns':{a:10+i for i,a in enumerate(ARMS)},'problem_root':root(q),'id':q['id']} for q in training()];p=fit(records,[])
        for q in transfer()[:-1]:self.assertEqual(select(q,p)['selected'],ARMS[0])
        self.assertEqual(select(transfer()[-1],p)['standing'],'HELD_NO_MATCHED_SOURCE_CLASS')
    def test_sdk(self):
        q=transfer()[-1];r=invoke('run',q,arm='PYTHON_FULL_BFS');self.assertEqual(invoke('verify',{'problem':q,'observation':r['observation'],'expected_problem_root':root(q)})['observation_root'],r['observation_root'])
    def test_discovery(self):self.assertEqual(invoke('discover')['authority_effect'],'NONE')
    def test_schema(self):
        import json
        from pathlib import Path
        from jsonschema import Draft202012Validator
        path=Path(__file__).resolve().parents[1]/'contracts'/'graph-revisions.schema.json';s=json.loads(path.read_text());Draft202012Validator.check_schema(s)
        for q in training()+transfer():Draft202012Validator(s).validate(q)

    def test_result_schemas(self):
        from jsonschema import Draft202012Validator
        from pathlib import Path
        import json
        base=Path(__file__).resolve().parents[1]/'contracts'
        q=transfer()[-1]
        for name,obj in [('observation',independent(q)),('query-witness',query(q,0,0,31)),('selection',select(q,{'feature_table':{}}))]:
            schema=json.loads((base/(name+'.schema.json')).read_text());Draft202012Validator.check_schema(schema);Draft202012Validator(schema).validate(obj)
