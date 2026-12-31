"""Bounded application acceptance (does not establish external authority)."""
import json,unittest
from copy import deepcopy
from itertools import product
from mosaic_cgre import applications as a, runtime as rt, optimized, verification, checkpoint, infrastructure
from mosaic_cgre.model import shape, Refusal, digest
from test_contracts import cli

class Applications(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.rows={c:a.app_run({'case':c}) for c in a.CASES}
    def test_roster(self):self.assertEqual(len(self.rows),16);self.assertEqual(len(a.NETS),11)
    def test_all_contracts(self):
        for x in self.rows.values():shape('application-result',x);self.assertEqual(x['authority_effect'],'NONE')
    def test_net_correspondence(self):
        for c in a.NETS:
            r=self.rows[c]['result'];shape('net-analyze-result',r);self.assertTrue(r['complete']);self.assertEqual(len(r['states']),r['oracle_state_count']);self.assertEqual(len(r['edges']),r['oracle_edge_count']);self.assertEqual(r['standing'],'BOUNDED_ORACLE_CORRESPONDENCE')
    def test_blocked_chip(self):
        r=self.rows['chip-blocked']['result'];self.assertEqual(r['deadlocks'],[[2,3,0]]);self.assertEqual(len(r['capacity_blocked']),2);self.assertEqual(r['edges'],[])
    def test_relaxed_chip(self):
        r=self.rows['chip-relaxed']['result'];self.assertEqual((len(r['states']),len(r['edges'])),(7,10));self.assertTrue(all(sum(x)==5 for x in r['states']))
    def test_petri_conflict(self):
        r=self.rows['petri-conflict']['result'];self.assertEqual((len(r['states']),len(r['edges'])),(3,4));self.assertTrue(r['capacity_blocked'])
    def test_source_sink(self):
        r=self.rows['petri-source']['result'];self.assertEqual((len(r['states']),len(r['edges'])),(9,16))
    def test_all_witnesses(self):
        for c in a.NETS:
            w=self.rows[c]['result']['witness'];shape('net-witness-result',w);self.assertEqual(w['standing'],'WITNESSED_MARKING');self.assertEqual(verification.replay(w['verified']),w['replay']);self.assertEqual(a.decode(a.NETS[c]['capacity'],w['verified']['occurrence']['final']['graph']),w['target'])
    def test_negative_target(self):self.assertEqual(a.net_witness({'net':a.NETS['chip-blocked'],'target':[3,2,0]})['standing'],'NO_PATH_IN_DECLARED_GRAPH')
    def test_geometry(self):
        expect={'geometry-positive-low':['detour','finish'],'geometry-positive-high':['direct'],'geometry-negative-high':['detour','finish'],'geometry-no-alternative':[]}
        for c,route in expect.items():
            r=self.rows[c]['result'];self.assertEqual(r['route'],route);self.assertEqual(verification.replay(r['verified']),r['replay'])
            if c=='geometry-no-alternative':self.assertEqual(r['verified']['occurrence']['termination'],'GUARD_UNRESOLVED')
    def test_geometry_oracle(self):
        for c in a.GEOMETRY:
            r=self.rows[c]['result'];cert=r['verified']['occurrence']['guard_records']['direct']['result']
            if cert['standing'] in ('EXACT','ENCLOSURE'):self.assertEqual(cert['sign'],r['clearance_sign_oracle'])
    def test_adaptive(self):
        r=self.rows['adaptive-recovery']['result'];self.assertEqual(r['proposal']['standing'],'HELD_EXTERNAL_APPROVAL');o=r['refused_activation']['occurrence'];self.assertEqual(o['termination'],'EDIT_EXCEEDS_CEILING');self.assertEqual(o['events'][-1]['before'],o['events'][-1]['after']);self.assertEqual(verification.replay(r['refused_activation']),r['replay'])
    def test_migration(self):
        self.assertFalse(any(x[-1] for x in self.rows['migration-unknown']['result']['states']));self.assertTrue(any(x[-1] for x in self.rows['migration-reconciled']['result']['states']))
        self.assertEqual(set(t['id'] for t in a.NETS['migration-reconciled']['transitions']),{'reconcile','propose'})
    def test_configuration(self):self.assertTrue(any(x[-1] for x in self.rows['configuration-admitted']['result']['states']));self.assertFalse(any(x[-1] for x in self.rows['configuration-revoked']['result']['states']))
    def test_knowledge(self):
        for c in ['knowledge-alternatives','knowledge-one-withdrawn']:self.assertTrue(any(x[-1] for x in self.rows[c]['result']['states']))
        self.assertFalse(any(x[-1] for x in self.rows['knowledge-both-withdrawn']['result']['states']))
    def test_invalid_bounds(self):
        q=deepcopy(a.NETS['chip-blocked']);q['initial'][0]=8
        with self.assertRaisesRegex(Refusal,'NET_INITIAL_CAPACITY'):a.net_compile(q)
        q=deepcopy(a.NETS['chip-blocked']);q['capacity']=[8,8,8]
        with self.assertRaisesRegex(Refusal,'NET_MARKING_BOUND'):a.net_compile(q)
    def test_nontrivial_matching_and_stable_nodes(self):
        p=a.net_compile(a.NETS['petri-conflict']);s=a.subject(p['model']);rows=rt.match(s)['matches'];self.assertEqual(len(rows),1);r=p['model']['rules'][rows[0]['action']['rule']];self.assertEqual(r['lhs']['nodes'],r['rhs']['nodes']);self.assertNotEqual(r['lhs']['edges'],r['rhs']['edges'])
    def test_small_marking_grid(self):
        for initial in product(range(2),repeat=2):
            q=a.net('grid',['left','right'],[1,1],list(initial),[('move',[1,0],[0,1]),('return',[0,1],[1,0]),('fill',[0,0],[1,0]),('drain',[0,1],[0,0])]);r=a.net_analyze(q);self.assertTrue(r['complete'])
    def test_cli(self):
        c,r=cli('net-compile','--input','-',input=json.dumps(a.NETS['chip-blocked']));self.assertEqual(c,0);shape('net-compile-result',r['result']);c,r=cli('app-run','--input','-',input=json.dumps({'case':'adaptive-recovery'}));self.assertEqual(c,3);shape('application-result',r['result'])
    def test_checkpoint_on_application(self):
        v=self.rows['geometry-positive-low']['result']['verified'];q=deepcopy(v['request']);q['actions']=q['actions'][:1];q['plan']['candidate_rules']=q['plan']['candidate_rules'][:1];prefix,_=a.verified(q);cp=checkpoint.prepare(prefix);res=checkpoint.resume({'checkpoint':cp,'expected_checkpoint_root':cp['checkpoint_root'],'goal_type':'Goal','actions':v['request']['actions'][1:]});self.assertEqual(res['verified'],v)
    def test_binding_plan(self):
        v=self.rows['chip-relaxed']['result']['witness']['verified'];p=infrastructure.prepare_binding({'kind':'occurrence','subject':v});self.assertEqual(p['authority_effect'],'NONE');self.assertEqual(p['profile']['claim'],'EXACT_REPRESENTATION_BINDING_ONLY')
if __name__=='__main__':unittest.main()
