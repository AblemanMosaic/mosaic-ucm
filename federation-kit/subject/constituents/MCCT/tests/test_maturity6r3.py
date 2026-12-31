import copy,json,unittest
from mcct_substrate6r3 import model as m
from mcct_general2 import reference as ir,source_oracle as oracle

class Turn6R003(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.images={n:m.make(n) for n in m.MAGIC};cls.parent=json.loads((m.ROOT/'contracts/amcas-contract.json').read_bytes())
    def check(self,lane,raw):
        e=m.reference(lane,raw);im,src=self.images[lane];self.assertEqual(ir.evaluate(im,raw),e);self.assertEqual(oracle.execute(src,raw),e);return e
    def fixture(self):
        c=copy.deepcopy(self.parent['realization_contract']);c['axes']=[{'id':'a','value_type':'INTEGER','mutability':'FROZEN'},{'id':'b','value_type':'BOOLEAN','mutability':'INSTANCE'}];c['constraints']=[]
        for i,(op,terms) in enumerate(zip(m.OPS,[{'axis':'a','value':0},{'axis':'a','value':1},{'axis':'a','values':[0,2]},{'axis':'a','minimum':-1,'maximum':1},{'if':{'axis':'b','equals':True},'then':{'axis':'a','equals':0}},{'assignments':{'a':2,'b':True}}])):c['constraints'].append({'id':str(i),'severity':'ADVISORY' if i==0 else 'HARD','operator':op,'terms':terms,'refusal_code':'TEST'})
        return c
    def test_predicates(self):
        c=self.fixture();v=self.check('constraint',m.pack_constraint(c,{'a':0,'b':False},{'a':2,'b':True}));r=m.decode_constraint(bytes.fromhex(v['output_hex']),c);self.assertEqual([x['status'] for x in r['after_checks']],['FAIL','PASS','PASS','FAIL','FAIL','FAIL']);self.assertFalse(r['preserved']);self.assertEqual(r['frozen_axis_violations'],['a'])
    def test_advisory_distinction(self):
        c=self.fixture();c['constraints']=c['constraints'][:1];r=m.decode_constraint(bytes.fromhex(self.check('constraint',m.pack_constraint(c,{'a':0,'b':False},{'a':1,'b':False}))['output_hex']),c);self.assertTrue(r['after_admissible']);self.assertFalse(r['preserved']);self.assertEqual(r['hard_ids'],[])
    def test_signed_range(self):
        c=self.fixture();c['constraints']=[c['constraints'][3]];c['constraints'][0]['terms'].update(minimum=-(1<<63),maximum=-1);r=m.decode_constraint(bytes.fromhex(self.check('constraint',m.pack_constraint(c,{'a':-(1<<63),'b':False},{'a':(1<<63)-1,'b':False}))['output_hex']),c);self.assertTrue(r['before_admissible']);self.assertFalse(r['after_admissible'])
    def test_empty_constraint_set(self):
        c=self.fixture();c['constraints']=[];r=m.decode_constraint(bytes.fromhex(self.check('constraint',m.pack_constraint(c,{'a':0,'b':False},{'a':0,'b':True}))['output_hex']),c);self.assertTrue(r['preserved']);self.assertEqual(r['changed_axes'],['b'])
    def test_parent_obligation_reference(self):
        ir_doc=json.loads((m.ROOT/'contracts/amcas-compiled-ir.json').read_bytes());v=m.reference('obligation',m.pack_obligation(self.parent));self.assertEqual(bytes.fromhex(v['output_hex']),m.canonical(ir_doc['obligations']))
    def test_parent_composition(self):
        c=self.parent;r=c['realization_contract'];p=m.project_tessera(r,[x['id'] for x in r['constraints'] if x['severity']=='HARD']);a=json.loads(bytes.fromhex(m.reference('obligation',m.pack_obligation(c))['output_hex']));self.assertEqual(m.assemble_ir(c,a,p),json.loads((m.ROOT/'contracts/amcas-compiled-ir.json').read_bytes()))
    def test_sort_and_applicability(self):
        c=copy.deepcopy(self.parent);c['capabilities']=[];c['effects']=[];c['acceptance']=[];r=c['cm1']['requirements'][0];c['cm1']['requirements']=[{**r,'id':'z','applicability':'CONDITIONAL'},{**r,'id':'a','applicability':'REQUIRED'},{**r,'id':'b','applicability':'NOT_APPLICABLE'}];v=self.check('obligation',m.pack_obligation(c));rows=json.loads(bytes.fromhex(v['output_hex']));self.assertEqual([x['id'] for x in rows],['CM1:a','CM1:z']);self.assertEqual([x['required'] for x in rows],[True,False])
    def test_empty_obligations(self):
        c=copy.deepcopy(self.parent);c['capabilities']=[];c['effects']=[];c['acceptance']=[];c['cm1']['requirements']=[];self.assertEqual(self.check('obligation',m.pack_obligation(c)),m.computed(b'[]'))
    def test_control_roster(self):
        for c in m.controls():self.assertEqual(self.check(c['lane'],bytes.fromhex(c['raw_hex'])),m.refuse())
    def test_abi(self):
        d=json.loads((m.ROOT/'spec/maturity6r3-abi.json').read_bytes());self.assertEqual(d['authority_effect'],'NONE');self.assertEqual(d['lanes']['constraint']['magic'],m.MAGIC['constraint'].decode());self.assertEqual(d['resource_envelopes'],{k:m.config(k)['limits'] for k in m.MAGIC})
