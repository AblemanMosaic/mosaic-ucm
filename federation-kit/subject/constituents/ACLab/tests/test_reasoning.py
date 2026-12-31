import unittest,json,copy
from pathlib import Path
from mosaic_aclab import reasoning as r
from mosaic_aclab.reason_fixtures import fixtures,make
from mosaic_aclab.reason_experiment import finite_oracle,conventional,schedule,score,scripted,payloads,ARMS
from mosaic_aclab.cli import invoke
from mosaic_aclab.core import root

class Reasoning(unittest.TestCase):
    def test_fixture_oracle(self):
        for p in fixtures():
            c=r.solve(p,root(p));o=finite_oracle(p);r.verify(p,c,root(p),root(c));self.assertTrue(set(c['known'])<=set(o['known']));self.assertEqual(c['answers'],conventional(p)['answers'])
            if c['complete']:self.assertEqual(c['known'],o['known']);self.assertEqual(c['answers'],o['answers'])
    def test_budget_boundary(self):
        ps={p['id']:p for p in fixtures()};a,b=[r.solve(ps[k],root(ps[k])) for k in ('budget_boundary','budget_exact')];self.assertEqual(a['known'],b['known']);self.assertEqual(a['answers']['b'],'HELD_BUDGET');self.assertEqual(b['answers']['b'],'SUPPORTED')
    def test_conflict_nonexplosion(self):
        p=make('both',['p','q'],['p','!p'],[],['p','q']);self.assertEqual(r.solve(p,root(p))['answers'],{'p':'CONFLICT','q':'UNDETERMINED'})
    def test_negative_not_absent(self):
        p=make('x',['p','q'],[],[('r1',['!p'],'q')],['p','q']);self.assertEqual(r.solve(p,root(p))['answers'],{'p':'UNDETERMINED','q':'UNDETERMINED'})
    def test_pins(self):
        p=fixtures()[0];c=r.solve(p,root(p));self.assertRaisesRegex(ValueError,'REASON_CERTIFICATE_PIN',r.verify,p,c,root(p),'0'*64)
    def test_wrong_conclusion_refused(self):
        p=fixtures()[0];c=r.solve(p,root(p));c['answers'][p['queries'][0]]='REFUTED';self.assertRaisesRegex(ValueError,'REASON_ANSWER_MISMATCH',r.verify,p,c,root(p),root(c))
    def test_session(self):
        p=fixtures()[0];h=root(p);cs=[{'op':'ask','query':p['queries'][0]},{'op':'derive'},{'op':'verify'},{'op':'ask','query':p['queries'][0]}];s=r.session(p,h,cs,4);self.assertEqual(s['events'][0]['standing'],'HELD_NOT_CHECKED');self.assertEqual(s['events'][-1]['standing'],'CHECKED_QUERY');self.assertEqual(r.session(p,h,cs,3)['standing'],'HELD_CALL_BUDGET')
    def test_schedule(self):
        a,b=schedule(),schedule();self.assertEqual(len(a),108);self.assertEqual([x['trial_id'] for x in a],[x['trial_id'] for x in b]);self.assertEqual({x['arm'] for x in a},set(ARMS))
    def test_scoring(self):
        for p in fixtures():
            inputs,_=payloads(p)
            for arm in ARMS[1:]:self.assertTrue(score(p,arm,scripted(p,arm,inputs[arm]))['all_correct'])
        self.assertFalse(score(fixtures()[0],ARMS[0],'not json')['format_valid'])
    def test_cli_dispatch(self):
        p=invoke('reason-fixtures')[0];q={'problem':p,'expected_problem_root':root(p)};c=invoke('reason-solve',q);self.assertEqual(invoke('reason-verify',dict(q,certificate=c,expected_certificate_root=root(c)))['standing'],'CHECKED_EXACT_CLOSURE');self.assertEqual(len(invoke('discover')['operations']),28)
    def test_schemas(self):
        from jsonschema import Draft202012Validator
        base=Path(__file__).resolve().parents[1]/'contracts';ps=json.loads((base/'reasoning-problem.schema.json').read_text());cs=json.loads((base/'reasoning-certificate.schema.json').read_text());Draft202012Validator.check_schema(ps);Draft202012Validator.check_schema(cs)
        for p in fixtures():Draft202012Validator(ps).validate(p);Draft202012Validator(cs).validate(r.solve(p,root(p)))
