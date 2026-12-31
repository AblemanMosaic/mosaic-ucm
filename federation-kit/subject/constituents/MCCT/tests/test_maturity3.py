import hashlib,struct,unittest
from pathlib import Path
from copy import deepcopy
from mcct_general.frontend import compile_module,link,SourceError,validate_image,read_json
from mcct_general.reference import evaluate
from mcct_general.native import emit
from mcct_general.campaign import make_images,cases

FIX=Path(__file__).resolve().parents[1]/'fixtures/maturity3'
class GeneralHLIR(unittest.TestCase):
    def test_declared_ordinary_cases(self):
        images=make_images()
        for c in cases():
            with self.subTest(case=c['id']):self.assertEqual(evaluate(images[c['program']],c['raw']),c['expected'])
    def test_deterministic_object_and_link(self):
        mods=[compile_module((FIX/(n+'.hlir')).read_bytes()) for n in ('bytes','journal')];cfg=read_json(FIX/'journal-config.json');a=link(mods,cfg);b=link(list(reversed(mods)),cfg);self.assertEqual(a,b);self.assertEqual(emit(a),emit(b));self.assertEqual(validate_image(a),a);self.assertEqual(set(emit(a)),{'runtime.h','runtime.c','module_0.c','module_1.c'})
    def test_missing_import_and_wrong_signature(self):
        j=compile_module((FIX/'journal.hlir').read_bytes());b=compile_module((FIX/'bytes.hlir').read_bytes());cfg=read_json(FIX/'journal-config.json')
        with self.assertRaisesRegex(SourceError,'UNRESOLVED_IMPORT'):link([j],cfg)
        changed=(FIX/'journal.hlir').read_bytes().replace(b'(import bytes word (params u64) (returns u64)',b'(import bytes word (params bool) (returns u64)')
        with self.assertRaises(SourceError):compile_module(changed)
        with self.assertRaisesRegex(SourceError,'UNRESOLVED_IMPORT'):link([j,compile_module((FIX/'bytes.hlir').read_bytes().replace(b'(exports word copy equal)',b'(exports copy equal)'))],cfg)
    def test_object_identity(self):
        a=make_images()['recursion'];a['objects'][0]['functions']['main']['returns']='bool'
        with self.assertRaisesRegex(SourceError,'OBJECT_REBUILD_MISMATCH'):validate_image(a)
    def test_effect_and_types(self):
        for body,reason in [('(input_len)','EFFECT_INPUT'),('(load (u64 1) (u64 0))','EXPRESSION_TYPE'),('(add true (u64 1))','EXPRESSION_TYPE'),('(u64 18446744073709551616)','U64_RANGE')]:
            raw=f'(module m (effects none) (imports) (exports main) (fn main (params) (returns u64) (body {body})))'.encode()
            with self.subTest(body=body),self.assertRaisesRegex(SourceError,reason):compile_module(raw)
    def test_lazy_branch_and_refusal_order(self):
        cfg=read_json(FIX/'recursion-config.json');cfg['entry']=['m','main'];cfg['limits']['fuel']=100
        for body,expected in [('(if (or true (eq (shl (u64 1) (u64 64)) (u64 1))) (u64 9) (u64 0))',{'status':'COMPUTED','value':9}),('(let a (alloc (u64 1)) (store a (u64 2) (shl (u64 1) (u64 64))))',{'status':'REFUSED','reason':'SHIFT_RANGE'}),('(let a (alloc (u64 1)) (load a (u64 1)))',{'status':'REFUSED','reason':'BOUNDS'}),('(add (u64 18446744073709551615) (u64 1))',{'status':'COMPUTED','value':0})]:
            raw=f'(module m (effects none) (imports) (exports main) (fn main (params) (returns u64) (body {body})))'.encode();self.assertEqual(evaluate(link([compile_module(raw)],cfg),b''),expected)
