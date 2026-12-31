import unittest,copy
from mosaic_aclab import systems as s
from mosaic_aclab.system_fixtures import fixtures
from mosaic_aclab.core import root,independent
from mosaic_aclab.cli import invoke

class Systems(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ps=fixtures();cls.inv=s.investigate(cls.ps,[root(p) for p in cls.ps]);cls.c={r['id']:r['certificate'] for r in cls.inv['results']}
    def test_base_schedule(self):
        c=self.c['base'];self.assertEqual(c['candidate']['starts'],[0,2,4,0]);self.assertEqual((c['candidate']['makespan'],c['candidate']['cost_units']),(5,160))
    def test_gate_separation(self):
        for k,v in [('permit_conflict','CONFLICT'),('permit_missing','UNDETERMINED'),('stop_order','REFUTED'),('gate_budget','HELD_BUDGET')]:
            c=self.c[k];self.assertEqual(c['gate_verdict'],v);self.assertEqual(c['candidate'],self.c['base']['candidate']);self.assertEqual(c['proceed_standing'],'HELD')
    def test_infeasible(self):
        for k in ('cycle','machine_outage','inspect_deadline'):
            self.assertEqual(self.c[k]['status'],'INFEASIBLE_IN_DECLARED_MODEL');self.assertIsNone(self.c[k]['candidate'])
    def test_holds(self):
        self.assertIsNone(self.c['search_hold']['candidate']);self.assertIsNotNone(self.c['search_incumbent_hold']['candidate'])
        for k in ('search_hold','search_incumbent_hold'):self.assertEqual(self.c[k]['status'],'HELD_SEARCH_BUDGET');self.assertEqual(self.c[k]['proceed_standing'],'HELD')
    def test_cost_and_scenario(self):
        self.assertEqual(self.c['material_delay']['candidate']['makespan'],8);self.assertEqual(self.c['crew_shortage']['candidate']['makespan'],7);self.assertEqual(self.c['delayed_dependency_removal']['candidate']['makespan'],5);self.assertGreater(self.c['cost_window']['candidate']['cost_units'],160);self.assertEqual(self.c['cost_tie_break']['candidate']['starts'][3],1)
    def test_budget_exact_boundary(self):
        p=copy.deepcopy(self.ps[0]);p['max_probes']=self.c['base']['probes'];c=s.solve(p,root(p));self.assertTrue(c['complete']);s.verify(p,c,root(p),root(c));p['max_probes']-=1;c=s.solve(p,root(p));self.assertFalse(c['complete']);s.verify(p,c,root(p),root(c))
    def test_projection(self):
        g=self.inv['dependency_graph'];self.assertEqual(independent(g),self.inv['dependency_observation']);i=[p['id'] for p in self.ps].index('delayed_dependency_removal');r=invoke('system-impact',{'scenarios':self.ps,'expected_roots':[root(p) for p in self.ps],'revision':i,'source':3,'target':2});self.assertEqual(r['witness']['kind'],'CLOSED_CUT')
    def test_cli(self):
        p=invoke('system-fixtures')[0];q={'problem':p,'expected_problem_root':root(p)};c=invoke('system-solve',q);self.assertEqual(invoke('system-verify',dict(q,certificate=c,expected_certificate_root=root(c)))['standing'],'CHECKED_EXACT_OPTIMUM_OR_INFEASIBILITY')
    def test_schema(self):
        import json
        from pathlib import Path
        from jsonschema import Draft202012Validator as V
        d=Path(__file__).resolve().parents[1]/'contracts'
        for f,records in [('system-scenario.schema.json',self.ps),('schedule-certificate.schema.json',list(self.c.values()))]:
            schema=json.loads((d/f).read_text());V.check_schema(schema)
            for r in records:V(schema).validate(r)
