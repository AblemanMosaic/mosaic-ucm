import copy,json,unittest,tempfile,importlib.util
from pathlib import Path
from mosaic_cgre.model import compile_model,digest,shape,Refusal
from mosaic_cgre.runtime import lower,search,execute,Held
from mosaic_cgre.integration import prepare,verify_exchange,impact,realize_config,export_occurrence,verify_export,local_config
from test_contracts import cli
ROOT=Path(__file__).resolve().parents[1]
def model(native=False):return json.loads((ROOT/'examples'/('reflection.model.json' if native else 'reflection.standalone.json')).read_text())
def exchange(m=None,guards=None,software=None):
    e=lower({'projection':compile_model(m or model()),'guards':guards or {}});return prepare({'executable':e,'expected_root':e['executable_root'],'software_root':software or digest('test-software')})
def realization(x,s='FIELD',q='EXACT',b=8,expr='sqrt2'):
    return {'exchange':x,'expected_exchange_root':x['exchange_root'],'configuration':{'STRATEGY':s,'CLAIM':q,'PRECISION_BITS':b},'bits':min(8,b),'expression':expr}
def diff(a,b,trust=False):return impact({'before':a,'expected_before_root':a['exchange_root'],'after':b,'expected_after_root':b['exchange_root'],'receiver_trust_changed':trust})
def export_request(x=None,held=False):
    x=x or exchange();e=x['request']['executable'];s={'executable':e,'expected_root':e['executable_root']};p=search(dict(s,goal_type='C'),True)
    q=dict(s,plan=p['plan'],actions=p['actions']);o=execute(q)
    if held:
        q['actions'].append({'rule':'unlock','match':{'x':'n0'}});q['plan']['candidate_rules'].append('unlock');o=execute(q)
    v={'request':q,'occurrence':o,'expected_root':s['expected_root'],'expected_request_root':digest(q),'expected_head':o['head'],'expected_occurrence_root':o['occurrence_root']}
    return {'exchange':x,'expected_exchange_root':x['exchange_root'],'verified':v,'metadata':{'environment_root':digest('env'),'verifier_root':digest('verifier'),'issuer_root':digest('issuer'),'issued_at':1,'now':2,'not_after':3}}
class Receiver(unittest.TestCase):
    def test_c01_prepare(self):
        x=exchange();shape('receiver-exchange',x);self.assertEqual(verify_exchange({'exchange':x,'expected_exchange_root':x['exchange_root']})['standing'],'LOCAL_EXCHANGE_CORRESPONDENCE');self.assertEqual(len(x['roots']),15)
    def test_c02_unbound_preserved(self):
        x=exchange(model(True));self.assertEqual(x['request']['executable']['standing'],'HELD_RECEIVER_BINDING');self.assertIsNone(x['amcas_initializer']['manifest_root']);self.assertTrue(all(r['standing']=='HELD' for r in x['receivers']))
    def test_c03_obligation_total(self):
        x=exchange();self.assertEqual([r['id'] for r in x['obligations']],x['request']['executable']['projection']['obligations'])
    def test_c04_matrix(self):
        x=exchange();self.assertEqual(len(x['rsc_cases']),26);self.assertEqual(sum(r['expected_admissible'] for r in x['rsc_cases']),10);self.assertTrue(all(local_config(x['rsc'],r['configuration'])==r['expected_admissible'] for r in x['rsc_cases']))
    def test_c05_single_precision(self):
        m=model();m['limits']['precision_bits']=1;x=exchange(m);self.assertEqual(len(x['rsc_cases']),14);self.assertEqual(sum(r['expected_admissible'] for r in x['rsc_cases']),5)
    def test_c06_exact(self):
        r=realize_config(realization(exchange()));shape('receiver-realization',r);self.assertEqual(r['certificate_check']['standing'],'EXACT');self.assertEqual(r['numeric_result']['numeric_receipt']['result']['pair'],['0','1'])
    def test_c07_precision(self):
        x=exchange();lo=realize_config(realization(x,'INTERVAL','SIGN',8,'near_zero'));hi=realize_config(realization(x,'INTERVAL','SIGN',128,'near_zero'));self.assertEqual((lo['certificate_check']['standing'],hi['certificate_check']['standing']),('HELD','ENCLOSURE'));self.assertEqual(hi['numeric_result']['numeric_receipt']['result']['sign'],1)
    def test_c08_diagnostic(self):
        r=realize_config(realization(exchange(),'BINARY64','DIAGNOSTIC'));self.assertEqual(r['certificate_check']['standing'],'DIAGNOSTIC_ONLY')
    def test_c09_excluded(self):
        with self.assertRaisesRegex(Refusal,'RSC_CONFIGURATION_EXCLUDED'):realize_config(realization(exchange(),'BINARY64','EXACT'))
    def test_c10_native_execution_held(self):
        with self.assertRaisesRegex(Held,'RECEIVER_UNBOUND'):realize_config(realization(exchange(model(True))))
    def test_c11_export(self):
        v=export_occurrence(export_request());shape('receiver-evidence',v);self.assertEqual(v['replay']['events'],3);self.assertEqual(v['external_tool_payload']['output_root'],'sha256:'+v['replay']['occurrence_root']);self.assertEqual(verify_export({'export':v,'expected_export_root':v['export_root']})['standing'],'LOCAL_EXPORT_CORRESPONDENCE')
    def test_c12_held_occurrence(self):
        v=export_occurrence(export_request(held=True));self.assertEqual(v['evidence']['standing'],'HELD');self.assertEqual(v['replay']['termination'],'EDIT_EXCEEDS_CEILING');self.assertIn('NO_GOAL_PASS_FROM_REPLAY_PASS',v['nonclaims'])
    def test_c13_window(self):
        v=export_request();v['metadata']['now']=3
        with self.assertRaisesRegex(Refusal,'EVIDENCE_WINDOW'):export_occurrence(v)
    def test_c14_subject(self):
        v=export_request();x=exchange(model(True));v['exchange']=x;v['expected_exchange_root']=x['exchange_root']
        with self.assertRaisesRegex(Refusal,'OCCURRENCE_SUBJECT_MISMATCH'):export_occurrence(v)
    def test_c15_no_change(self):
        x=exchange();v=diff(x,x);self.assertEqual(v['affected_projections'],[]);self.assertEqual(v['reuse'],'FULL_RECOMPUTE_REQUIRED')
    def test_c16_guard_impact(self):
        def g(b):return {'adapt':{'expression':'near_zero','request':{'kind':'sign','strategy':'interval','bits':8,'budget':b},'sign':1}}
        a=exchange(guards=g(8));b=exchange(guards=g(128));r=diff(a,b);self.assertEqual(r['changed_roots'],['executable','guards']);self.assertIn('numeric-certificate',r['affected_projections']);self.assertIn('current-use',r['affected_projections']);self.assertNotIn('semantic-model',r['affected_projections'])
    def test_c17_software_impact(self):
        a=exchange();b=exchange(software=digest('new-software'));r=diff(a,b);self.assertEqual(r['changed_roots'],['software']);self.assertIn('lowering',r['affected_projections']);self.assertIn('numeric-certificate',r['affected_projections']);self.assertIn('custody',r['affected_projections'])
    def test_c18_trust_impact(self):
        x=exchange();self.assertEqual(diff(x,x,True)['affected_projections'],['current-use','custody','revision-proposal'])
    def test_c19_cli_prepare(self):
        x=exchange();c,r=cli('receiver-prepare','--input','-',input=json.dumps(x['request']));self.assertEqual((c,r['standing']),(3,'HELD'));self.assertEqual(r['result'],x)
    def test_c20_cli_realize(self):
        x=exchange();c,r=cli('receiver-realize','--input','-',input=json.dumps(realization(x)));self.assertEqual(c,0);self.assertEqual(r['result']['certificate_check']['standing'],'EXACT');self.assertEqual(r['result']['native_standing'],'HELD_RECEIVER_BINDING')
    def test_c21_cli_export(self):
        c,r=cli('receiver-export','--input','-',input=json.dumps(export_request()));self.assertEqual(c,3);self.assertEqual(r['result']['standing'],'LOCAL_REPLAY_EXPORT')
    def test_c22_native_runner_inventory(self):
        spec=importlib.util.spec_from_file_location('runner',ROOT/'integrations/ucm/qualify_receiver.py');mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);(p/'sample').write_bytes(b'abc');self.assertEqual(mod.inventory(p),{'sample':mod.sha(b'abc')})
        self.assertIsNone(mod.observed_admission({'parsed':None,'exit_code':1,'timed_out':False}));self.assertIs(mod.observed_admission({'parsed':{'status':'PASS_ADMISSIBLE'},'exit_code':0,'timed_out':False}),True)
if __name__=='__main__':unittest.main()
