import ast,unittest,copy
from pathlib import Path
from mcct_semantics.reference import parse,run,SourceError,InputError,Held
from mcct_semantics.evidence import compare,sh3_partition,BOOT_KEYS,MODULE_KEYS,VARIANTS
ROOT=Path(__file__).resolve().parents[1]

def ob(n,v,state='OBSERVED'):return {'id':n,'state':state,'outcome':v}
class ReferenceTests(unittest.TestCase):
 def test_no_compiler_import(self):
  a=ast.parse((ROOT/'mcct_semantics/reference.py').read_text());names=[]
  for n in ast.walk(a):
   if isinstance(n,ast.Import):names.extend(x.name for x in n.names)
   if isinstance(n,ast.ImportFrom):names.append(n.module)
  self.assertEqual(set(names),{'dataclasses','hashlib','json'})
 def test_scalar_unsigned_and_identity(self):
  raw=(ROOT/'fixtures/hlir/carry_add_original.hlir').read_bytes();p=parse(raw);self.assertEqual(run(p,{'x':2**32-1,'y':2}),{'status':'DEFINED','value':1});self.assertEqual(p.identity(),parse(b'# comment\n'+raw).identity())
  with self.assertRaises(InputError):run(p,{'x':True,'y':2})
 def test_structured_order_and_lazy_if(self):
  p=parse((ROOT/'fixtures/hlir2/ordered_refusal.hlir').read_bytes());self.assertEqual(run(p,{'x':5,'divisor':0,'index':99}),{'status':'REFUSED','reason':'DIVISION_BY_ZERO'})
  p=parse((ROOT/'fixtures/hlir2/division_contract.hlir').read_bytes());self.assertEqual(run(p,{'x':5,'y':0,'enabled':False}),{'status':'OK','value':0})
 def test_arena_output_staged_and_bounds_precede_value(self):
  raw=b'(module a (entry main) (fuel 100) (effects bounded_stream) (input 1) (output 1) (fn main (params) (locals) (returns u64) (block (put output byte (u64 0) (u8 9)) (put output byte (u64 1) (udiv (u8 1) (u8 0))) (return (u64 1)))))'
  p=parse(raw);q=run(p,b'');self.assertEqual((q['status'],q['output']),(4,b''));self.assertEqual(run(p,b'xx')['status'],2)
  with self.assertRaises(Held):run(p,b'',step_budget=1)
 def test_arena_invalid_source(self):
  from mosaic_mcct.selfhost3.fixtures import invalid_sources
  for n,raw in invalid_sources():
   with self.subTest(n=n),self.assertRaises(SourceError):parse(raw)
class WitnessTests(unittest.TestCase):
 def test_agreement_not_authority(self):
  q=compare({'status':'OK','value':1},[ob('native',{'status':'OK','value':1})]);self.assertEqual(q['disposition'],'MATCH_BOUNDED');self.assertFalse(q['selection_eligible'])
 def test_boolean_not_integer_and_no_majority(self):
  r={'status':'OK','value':True};q=compare(r,[ob('a',r),ob('b',r),ob('c',{'status':'OK','value':1})]);self.assertEqual(q['disposition'],'WITNESS_DISAGREEMENT');self.assertEqual(q['differing_witnesses'],['c'])
 def test_unavailable_is_hold(self):
  r={'status':0};self.assertEqual(compare(r,[ob('a',r),ob('b',None,'UNSUPPORTED')])['disposition'],'UNSUPPORTED');self.assertEqual(compare(r,[ob('a',None,'RESOURCE_HELD')])['disposition'],'RESOURCE_HELD');self.assertEqual(compare(r,[ob('a',None,'ENVIRONMENT_FAILURE')])['disposition'],'ENVIRONMENT_FAILURE')
 def test_source_refusal_is_typed(self):
  r={'status':'SOURCE_REFUSED','reason':'TYPE'};self.assertEqual(compare(r,[ob('a',r)])['disposition'],'SOURCE_REFUSAL')
 def test_legacy_domain_needs_basis(self):
  with self.assertRaises(ValueError):compare({'status':0},[],language_domain='LEGACY_UNDEFINED')
  for domain in ('LEGACY_UNDEFINED','LEGACY_UNSPECIFIED','LEGACY_IMPLEMENTATION_DEFINED'):
   q=compare({'status':0},[ob('a',{'status':1})],language_domain=domain,classification_basis='external classification fixture');self.assertEqual(q['disposition'],domain);self.assertFalse(q['selection_eligible'])
 def test_d14_identity_separation(self):
  b=[{**dict.fromkeys(BOOT_KEYS,'a'),'diverse_seeds':[{'tool':'gcc','output_sha256':'x','typed_sha256':'y','seed_sha256':'old'}],'decoded_instruction_records':42}];m=[{**dict.fromkeys(MODULE_KEYS,'a'),'artifacts':{**{n:{'elf_sha256':n,'bytes':1} for n in VARIANTS},'c_reference':{'elf_sha256':'old','bytes':2}}}]
  def part(b,m,tools):return sh3_partition(b,m,[],[],[],{},tools,{}, {},{})
  a=part(b,m,{'gcc':'old'});c=copy.deepcopy(b);d=copy.deepcopy(m);c[0]['diverse_seeds'][0]['seed_sha256']='new';c[0]['decoded_instruction_records']=43;d[0]['artifacts']['c_reference']['elf_sha256']='new';v=part(c,d,{'gcc':'new'});self.assertEqual(a['subject_root'],v['subject_root']);self.assertEqual(a['correspondence_root'],v['correspondence_root']);self.assertNotEqual(a['occurrence_root'],v['occurrence_root']);d[0]['artifacts']['compact']['elf_sha256']='different';self.assertNotEqual(a['subject_root'],part(c,d,{'gcc':'new'})['subject_root'])
