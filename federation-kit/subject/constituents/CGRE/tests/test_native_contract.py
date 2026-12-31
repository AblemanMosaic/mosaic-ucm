"""Native ABI uniqueness boundary: valid lowering never supplies duplicate edges."""
import json
import unittest
from pathlib import Path
from copy import deepcopy
from mosaic_cgre.model import compile_model, digest, Refusal
from mosaic_cgre.runtime import bind, lower

ROOT = Path(__file__).resolve().parents[1]

class NativeContract(unittest.TestCase):
    def setUp(self):
        self.model = json.loads((ROOT/'examples/counter.standalone.json').read_text())

    def test_duplicate_required_edges_refused_at_semantic_boundary(self):
        rule = next(r for r in self.model['rules'].values() if r['lhs']['edges'])
        rule['lhs']['edges'].append(deepcopy(rule['lhs']['edges'][0]))
        rule['lhs']['edges'].sort()
        with self.assertRaisesRegex(Refusal, 'SCHEMA_INVALID'):
            compile_model(self.model)

    def test_duplicate_required_edges_cannot_be_injected_into_lowered_subject(self):
        e = lower({'projection': compile_model(self.model), 'guards': {}})
        rule = next(r for r in e['instructions'].values() if r['require_edges'])
        rule['require_edges'].append(deepcopy(rule['require_edges'][0]))
        e['executable_root'] = digest({k:v for k,v in e.items() if k != 'executable_root'})
        with self.assertRaisesRegex(Refusal, 'EXECUTABLE_CORRESPONDENCE'):
            bind({'executable': e, 'expected_root': e['executable_root']})
