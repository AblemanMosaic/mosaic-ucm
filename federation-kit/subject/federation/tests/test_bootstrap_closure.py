"""Source closure and input selection for the two fixed Turn 9 profiles."""
from pathlib import Path
import tempfile
import unittest

import bootstrap_closure as c
import ucm02 as u


class BootstrapClosureTests(unittest.TestCase):
    def test_manifest_preserves_paths(self):
        digest = '1' * 64
        self.assertEqual(c.manifest_entries((digest + '  dir/two words\n').encode()),
                         {'dir/two words': digest})

    def test_duplicate_manifest_row(self):
        data = ('1' * 64 + '  file\n').encode()
        with self.assertRaisesRegex(ValueError, 'CLOSURE_MANIFEST_ENTRY'):
            c.manifest_entries(data + data)

    def test_outer_and_provider_agreement(self):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            group = root / 'constituents/example'
            group.mkdir(parents=True)
            (group / 'module.py').write_bytes(b'abc')
            fed = root / 'federation'
            fed.mkdir()
            (fed / 'one').write_bytes(b'x')
            (fed / 'SOURCE-SHA256SUMS').write_bytes(b'index')
            provider = {'groups': ['example'], 'files': {'constituents/example/module.py': u.digest(b'abc')}}
            federation = {'one': u.digest(b'x')}
            outer = {'federation/one': u.digest(b'x'), c.FEDERATION_INDEX: u.digest(b'index'), **provider['files']}
            files = c.managed_inventory(root, outer, federation, provider)
            self.assertEqual(sum(x['bytes'] for x in files.values()), 9)
            outer['constituents/example/module.py'] = u.digest(b'other')
            with self.assertRaisesRegex(ValueError, 'CLOSURE_OUTER_CORRESPONDENCE'):
                c.managed_inventory(root, outer, federation, provider)

    def test_link_requires_no_external_inputs(self):
        self.assertEqual(c.external_pins(c.HERE.parent, 'link-frame'), {})
        c.verify_inputs(None, {})

    def test_lifecycle_names_three_independent_pins(self):
        pins = c.external_pins(c.HERE.parent, 'recorded-lifecycle')
        self.assertEqual(set(pins), {'T6R004', 'T6R006', 'supplementary'})
        self.assertEqual(sum(v['bytes'] for v in pins.values()), 5182002)
        with self.assertRaisesRegex(ValueError, 'PINNED_INPUT_DIRECTORY_REQUIRED'):
            c.verify_inputs(None, pins)

    def test_native_host_contract(self):
        data = u.decode((c.HERE.parent / c.CONTRACT).read_bytes())
        host = data['host_assumptions']
        self.assertEqual(host['hosted']['external_commands'], [])
        self.assertEqual(set(host['native']['external_commands']),
                         {'sh', 'dirname', 'basename', 'mkdir', 'wc', 'cat', 'chmod'})
        self.assertEqual([len(data['native_sources'][k + '_sources'])
                          for k in ('object', 'link', 'backend')], [4, 1, 5])

    def test_kernel_source_roster(self):
        raw = u.decode((c.HERE / 'spec/kernel-construction-files.json').read_bytes())
        names = raw['shared'] + raw['native_additions']
        self.assertEqual(len(set(names)), len(names))
        self.assertIn('federation/fixtures/native/scheduler.hlir', raw['shared'])
        self.assertIn('federation/fixtures/native/composition.hlir', raw['shared'])
        self.assertIn('constituents/MCCT/tools/hlir-native-rebuild.sh', raw['native_additions'])
