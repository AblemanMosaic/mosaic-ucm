import io, json, subprocess, sys, unittest
from contextlib import redirect_stdout, redirect_stderr
from unittest.mock import patch
from mosaic_cgre.cli import main
from pathlib import Path
from jsonschema import Draft202012Validator
from mosaic_cgre.model import validate, compile_model, verify_projection, check_plan, digest, load_contract, shape, Refusal, strict_json
from mosaic_cgre.receiver import draft
ROOT=Path(__file__).resolve().parents[1]
def load(p):return json.loads((ROOT/p).read_text(encoding='utf-8'))
def fixture():return load('examples/reflection.model.json')
def cli(*args,input=None):
    out,err=io.StringIO(),io.StringIO()
    stream=io.TextIOWrapper(io.BytesIO((input or '').encode('utf-8')),encoding='utf-8')
    with patch('sys.stdin',stream),redirect_stdout(out),redirect_stderr(err):code=main(list(args))
    if err.getvalue():raise AssertionError(err.getvalue())
    v=json.loads(out.getvalue());shape('response',v);return code,v
class Contracts(unittest.TestCase):
    def test_01_schema_meta(self):
        for p in (ROOT/'src/mosaic_cgre/contracts').glob('*.json'):
            if p.stem!='catalog':Draft202012Validator.check_schema(load_contract(p.stem))
    def test_02_catalog(self):
        c=load_contract('catalog');shape('capability-array',c);self.assertEqual(len(c),44);self.assertEqual(len({x['operation'] for x in c}),len(c));self.assertEqual(sum(x['status']=='IMPLEMENTED' for x in c),43)
        for v in c:
            for k in ['input_schema','result_schema','output_schema']:
                if v[k] and v[k]!='json-schema':load_contract(v[k])
    def test_03_reflection(self):self.assertEqual(validate(fixture())['rules'],5)
    def test_04_counter(self):self.assertEqual(validate(load('examples/counter.model.json'))['rules'],7)
    def test_05_projections(self):
        for n in ['counter','reflection']:
            m=load(f'examples/{n}.model.json');p=compile_model(m);shape('execution-ir',p);self.assertEqual(p,load(f'examples/{n}.execution.json'));self.assertEqual(p['model'],m);self.assertEqual(verify_projection(p)['projection_root'],p['projection_root'])
    def test_06_separate_domains(self):
        m=fixture();a=compile_model(m)['domains'];m['active']=['back'];b=compile_model(m)['domains'];self.assertEqual([k for k in a if a[k]!=b[k]],['program'])
    def test_07_plan(self):self.assertEqual(check_plan(load('examples/reflection.plan.json'),fixture())['standing'],'CANDIDATE_WELL_FORMED')
    def test_08_ceiling(self):
        m=fixture();m['active']=['extra']
        with self.assertRaisesRegex(Refusal,'RULE_CEILING'):validate(m)
    def test_09_dangling(self):
        m=load('examples/counter.model.json');m['initial']['edges']=[['missing','top','rootA']]
        with self.assertRaisesRegex(Refusal,'DANGLING_EDGE'):validate(m)
    def test_10_counter_invariant(self):
        m=load('examples/counter.model.json');m['initial']['nodes']['orphan']='cell:A'
        with self.assertRaisesRegex(Refusal,'COUNTER_ORPHAN'):validate(m)
    def test_11_edit_catalog(self):
        m=fixture();m['edits']['adapt']=['undefined']
        with self.assertRaisesRegex(Refusal,'EDIT_TARGET'):validate(m)
    def test_12_expr_identity(self):
        m=fixture();d=m['expressions']['sqrt2'];d['nodes'][d['root']]['value']='3'
        with self.assertRaisesRegex(Refusal,'EXPRESSION_IDENTITY'):validate(m)
    def test_13_expr_literal(self):
        m=fixture();n={'op':'rat','args':[],'value':'2/4'};h=digest(n);m['expressions']['sqrt2']={'root':h,'nodes':{h:n}}
        with self.assertRaisesRegex(Refusal,'NONCANONICAL_RATIONAL'):validate(m)
    def test_14_order(self):
        m=fixture();m['types'].reverse()
        with self.assertRaisesRegex(Refusal,'CANONICAL_ORDER'):validate(m)
    def test_15_unknown(self):
        m=fixture();m['grants']=[]
        with self.assertRaisesRegex(Refusal,'SCHEMA_INVALID'):validate(m)
    def test_16_plan_pins(self):
        m=fixture();p=load('examples/reflection.plan.json');p['model_root']='0'*64
        with self.assertRaisesRegex(Refusal,'MODEL_ROOT_MISMATCH'):check_plan(p,m)
    def test_17_plan_ceiling(self):
        p=load('examples/reflection.plan.json');p['candidate_rules']=['extra']
        with self.assertRaisesRegex(Refusal,'PLAN_CEILING'):check_plan(p,fixture())
    def test_18_projection_correspondence(self):
        p=compile_model(fixture());p['domains']['ceiling']='0'*64
        with self.assertRaisesRegex(Refusal,'PROJECTION_MISMATCH'):verify_projection(p)
    def test_19_receiver_draft(self):
        d=draft(fixture());shape('receiver-draft',d);self.assertEqual(d,load('integrations/ucm/reflection.rsc-draft.json'));self.assertEqual(d['native_validation'],'NOT_RUN');self.assertEqual(d['model_root'],digest(fixture()));self.assertFalse(d['contract']['authority']['self_admission'])
    def test_20_rsc_local_pair_matrix(self):
        c=draft(fixture())['contract']; axes={a['id']:a['domain']['values'] for a in c['axes'] if a['value_type']=='ENUM'}; admitted=set()
        for s in axes['STRATEGY']:
            for q in axes['CLAIM']:
                cfg={'STRATEGY':s,'CLAIM':q}; terms=[r['terms'] for r in c['constraints']]
                if all(cfg[t['if']['axis']]!=t['if']['equals'] or cfg[t['then']['axis']]==t['then']['equals'] for t in terms):admitted.add((s,q))
        self.assertEqual(admitted,{('FIELD','EXACT'),('FIELD','SIGN'),('INTERVAL','ENCLOSURE'),('INTERVAL','SIGN'),('BINARY64','DIAGNOSTIC')})
    def test_21_cli_discovery(self):
        code,r=cli('discover','--json');self.assertEqual(code,0);shape('capability-array',r['result']);self.assertEqual(r['result'],load_contract('catalog'))
    def test_22_cli_describe_schema(self):
        code,r=cli('describe','compile');self.assertEqual(code,0);shape('capability',r['result']);self.assertEqual(r['result']['result_schema'],'execution-ir');code,r=cli('schema','semantic-ir');self.assertEqual(code,0);Draft202012Validator.check_schema(r['result'])
    def test_23_cli_validate_compile_verify(self):
        code,r=cli('validate','--input','examples/reflection.model.json');self.assertEqual(code,0);shape('validation-result',r['result']);code,r=cli('compile','--input','examples/reflection.model.json');self.assertEqual(code,0);shape('execution-ir',r['result']);code,r=cli('verify-projection','--input','-',input=json.dumps(r['result']));self.assertEqual(code,0);shape('projection-result',r['result'])
    def test_24_cli_plan(self):
        code,r=cli('check-plan','--input','examples/reflection.plan.json','--model','examples/reflection.model.json');self.assertEqual(code,0);shape('plan-result',r['result'])
    def test_25_cli_held(self):
        code,r=cli('ucm-draft','--input','examples/reflection.model.json');self.assertEqual(code,3);self.assertEqual(r['code'],'RECEIVER_UNBOUND');shape('receiver-draft',r['result'])
        for x in load_contract('catalog'):
            if x['status']=='RESERVED':
                code,r=cli(x['operation']);self.assertEqual((code,r['standing'],r['code']),(3,'HELD','NOT_IMPLEMENTED'))
    def test_26_cli_invalid_json(self):
        for text in ['{"a":1,"a":2}','{"x":1.0}','{"x":NaN}','{']:
            code,r=cli('validate','--input','-',input=text);self.assertEqual((code,r['standing']),(2,'REFUSED'))
    def test_27_cli_determinism(self):self.assertEqual(cli('compile','--input','examples/reflection.model.json'),cli('compile','--input','examples/reflection.model.json'))
    def test_28_model_projection_legacy_fields(self):
        # Both fixtures were derived from CRC; verify expected control/graph fields explicitly.
        m=fixture();self.assertEqual(m['active'],['adapt']);self.assertEqual(m['edits']['unlock'],['extra']);self.assertNotIn('extra',m['ceiling']);self.assertEqual(m['initial'],{'nodes':{'start':'A'},'edges':[]})
        n=load('examples/counter.model.json');self.assertIn('loop|dec+',n['rules']);self.assertEqual(len(n['initial']['nodes']),10)
    def test_29_no_authority(self):
        m=fixture();m['evidence_policy']['external_effects']=True
        with self.assertRaisesRegex(Refusal,'SCHEMA_INVALID'):validate(m)
    def test_30_execution_budget(self):
        p=load('examples/reflection.plan.json');m=fixture();m['limits']['steps']=2;p['model_root']=digest(m)
        with self.assertRaisesRegex(Refusal,'STEP_BUDGET'):check_plan(p,m)
    def test_31_process_smoke(self):
        p=subprocess.run([sys.executable,'-B','-m','mosaic_cgre','validate','--input','examples/reflection.model.json'],cwd=ROOT,capture_output=True,text=True,check=False)
        self.assertEqual(p.returncode,0);self.assertEqual(p.stderr,'');shape('response',json.loads(p.stdout))
if __name__=='__main__':unittest.main()
