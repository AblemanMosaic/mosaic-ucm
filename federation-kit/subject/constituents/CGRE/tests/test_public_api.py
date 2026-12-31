"""Release interface correspondence and catalogue coverage."""
import json, unittest
from pathlib import Path
from mosaic_cgre import api, __version__
from mosaic_cgre.model import load_contract, shape
from test_contracts import cli
ROOT = Path(__file__).resolve().parents[1]

class PublicAPI(unittest.TestCase):
    def test_dispatch_roster(self):
        implemented = {x['operation'] for x in load_contract('catalog') if x['status']=='IMPLEMENTED'}
        self.assertEqual(implemented, set(api.HANDLERS) | api.DISCOVERY | {'check-plan'})
    def test_discovery_correspondence(self):
        for op, name in [('discover', None), ('describe', 'checkpoint-resume'), ('schema', 'net-request')]:
            code, output = cli(op, *([name] if name else []))
            expected = api.invoke(op, name=name)
            self.assertEqual(output, expected)
            self.assertEqual(code, api.EXIT_CODES[expected['standing']])
    def test_shared_model_and_runtime(self):
        model = json.loads((ROOT/'examples/reflection.standalone.json').read_text())
        p=api.invoke('compile', model); self.assertEqual(p['standing'],'PASS')
        self.assertEqual(cli('compile','--input','-',input=json.dumps(model))[1],p)
        e=api.invoke('lower', {'projection':p['result'],'guards':{}})['result']
        req={'executable':e,'expected_root':e['executable_root'],'goal_type':'C'}
        p=api.invoke('plan',req); self.assertEqual(p['result']['standing'],'GOAL_FOUND')
        self.assertEqual(cli('plan','--input','-',input=json.dumps(req))[1],p)
        p=api.invoke('opt-plan',req); self.assertEqual(p['result']['standing'],'GOAL_FOUND')
        self.assertEqual(p['result'],api.invoke('plan',req)['result'])
    def test_hold_and_refusal(self):
        for op, value, name in [('export',None,None), ('validate',{},None), ('schema',None,'missing'), ('unknown',None,None)]:
            actual=api.invoke(op,value,name=name); shape('response',actual)
            self.assertIn(actual['standing'],('HELD','REFUSED')); self.assertEqual(actual['authority_effect'],'NONE')
    def test_native_unbound(self):
        m=json.loads((ROOT/'examples/reflection.model.json').read_text())
        p=api.invoke('compile',m)['result']; r=api.invoke('lower',{'projection':p,'guards':{}})
        self.assertEqual(r['standing'],'HELD'); self.assertEqual(r['result']['standing'],'HELD_RECEIVER_BINDING')
    def test_version(self):
        self.assertEqual(__version__,'0.3.0a1')
