"""Turn 9 occurrence binding, inventory, and profile selection contracts."""
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest

import federation_bootstrap as f


class BootstrapOccurrenceTests(unittest.TestCase):
    def setUp(self):
        self.plan = {'workload': 'link-frame', 'plan_root': 'a' * 64}
        self.pair = {'profile': 'hosted', 'pair_root': 'b' * 64}
        self.closure = {'profile': 'hosted', 'workload': 'link-frame', 'closure_root': 'c' * 64}
        self.start = {
            **f.workloads.start_record(self.plan),
            **f.profile_binding('hosted', self.pair, self.closure),
        }

    def check(self, **updates):
        f.check_start({**self.start, **updates}, self.plan, self.pair, self.closure)

    def test_start_binds_profile_sources_and_environment(self):
        self.check()
        for updates in ({'provider_realization': 'NATIVE'}, {'composition_profile': 'NATIVE_HLIR'},
                        {'pair_root': '0' * 64}, {'closure_root': '0' * 64},
                        {'reconstruction_identity': {}}, {'provider_input_ledger': 'NONE'}):
            with self.subTest(updates=updates), self.assertRaises(ValueError):
                self.check(**updates)

    def test_start_checks_exact_authority_types(self):
        for changes in ({'authority_effect': 'OTHER'}, {'obligations_discharged': False}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                self.check(**changes)

    def test_closure_for_same_plan_and_profile(self):
        for wrong in ({'profile': 'native'}, {'workload': 'recorded-lifecycle'}):
            with self.subTest(wrong=wrong), self.assertRaises(ValueError):
                f.check_start(self.start, self.plan, self.pair, self.closure | wrong)

    def test_native_requires_matching_reported_environment(self):
        pair = self.pair | {'profile': 'native'}
        dep = self.closure | {'profile': 'native'}
        start = self.start | f.profile_binding('native', pair, dep)
        f.check_start(start | {'host': {'system': 'Linux', 'machine': 'x86_64'}}, self.plan, pair, dep)
        with self.assertRaisesRegex(ValueError, 'NATIVE_START_TARGET'):
            f.check_start(start | {'host': {'system': 'Windows', 'machine': 'AMD64'}}, self.plan, pair, dep)

    def test_read_requires_complete_inventory(self):
        with TemporaryDirectory() as work:
            p = Path(work)
            f.workloads.write(p / 'plan.json', self.plan)
            f.lifecycle.seal(p)
            with self.assertRaisesRegex(ValueError, 'EVIDENCE_INVENTORY'):
                f.read_record(p)

    def test_record_reencoding_is_exact(self):
        with TemporaryDirectory() as work:
            p = Path(work)
            for name in f.RECORD_FILES - {'SHA256SUMS'}:
                f.workloads.write(p / name, {'fixture': True})
            f.lifecycle.seal(p)
            self.assertEqual(set(f.read_record(p)), f.RECORD_FILES - {'SHA256SUMS'})
            (p / 'SHA256SUMS').unlink()
            (p / 'plan.json').write_bytes(b'{"fixture": true}\n')
            f.lifecycle.seal(p)
            with self.assertRaisesRegex(ValueError, 'NONCANONICAL_EVIDENCE'):
                f.read_record(p)

    def test_explicit_authorization_precedes_execution(self):
        with self.assertRaisesRegex(ValueError, 'EXPLICIT_FIXTURE_AUTHORIZATION_REQUIRED'):
            f.run(SimpleNamespace(authorize_fixture_execution=False))

    def test_reading_other_release_via_current_entry_refuses(self):
        self.assertEqual(f.distribution_root(f.ROOT.parent), f.ROOT.parent)
        with self.assertRaisesRegex(ValueError, 'RUN_ENTRY_POINT_FROM_SELECTED_DISTRIBUTION'):
            f.distribution_root(f.ROOT.parent.parent)
