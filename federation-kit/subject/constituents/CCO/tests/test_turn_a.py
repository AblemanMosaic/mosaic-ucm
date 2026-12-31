"""Ordinary regression cases for the Turn A interpretation and evidence boundaries."""

from copy import deepcopy
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import verify


class TurnAContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root = verify.ROOT
        cls.closure, cls.keys = verify.baseline(root)
        cls.schema = verify.read_json(root / 'contract' / 'exchange.schema.json')
        cls.catalog = verify.read_json(root / 'evidence' / 'catalog.json')['sources']
        cls.obs = verify.read_json(root / 'evidence' / 'observations.json')['observations']
        cls.fixtures = {k: verify.read_json(root / 'fixtures' / (k + '.json')) for k in verify.SOURCES}

    def check_filing(self, name, fixture):
        return verify.check_fixture(fixture, name, self.schema, self.closure, self.keys, self.catalog, self.obs)

    def test_release_reconstructs_twelve_scoped_answers(self):
        report = verify.run(verify.ROOT)
        self.assertEqual('PASS', report['status'])
        self.assertEqual('NOT_RUN', report['original_source_comparison']['status'])
        self.assertEqual(0, report['reexecuted_compiler_cases'])
        answers = [a for f in report['fixtures'].values() for a in f['answers']]
        self.assertEqual(12, len(answers))
        self.assertEqual(4, sum(a['disposition'] == 'HELD' for a in answers))

    def test_missing_original_reports_unavailable(self):
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaisesRegex(verify.Invalid, 'missing T2 archive'):
                verify.check_sources(Path(directory), self.catalog, self.obs)

    def test_ledger_hold_needs_its_premise(self):
        fixture = deepcopy(self.fixtures['T2'])
        hold = next(a for a in fixture['finding']['answers'] if a['disposition'] == 'HELD')
        del hold['missing_premise']
        with self.assertRaisesRegex(verify.Invalid, 'missing premise'):
            self.check_filing('T2', fixture)

    def test_independent_acceptance_stays_held(self):
        fixture = deepcopy(self.fixtures['T6'])
        decision = next(a for a in fixture['finding']['answers'] if 'T6.independent_acceptance' in a['support'])
        decision['disposition'] = 'SUPPORTED'
        with self.assertRaisesRegex(verify.Invalid, 'required CAMPAIGN HELD'):
            self.check_filing('T6', fixture)

    def test_identity_roles_keep_their_distinct_source_fields(self):
        fixture = deepcopy(self.fixtures['T6'])
        fixture['evidence']['identity_roles']['subject_root'] = 'T6.occurrence_root'
        with self.assertRaisesRegex(verify.Invalid, 'incorrect identity binding'):
            self.check_filing('T6', fixture)

    def test_expected_refusal_is_separate_from_false_match(self):
        observations = deepcopy(self.obs)
        observations['T4.case_match']['value'] = False
        with self.assertRaisesRegex(verify.Invalid, 'case_match'):
            verify.native_predicates('T4', observations)

    def test_zero_is_distinct_from_false(self):
        observations = deepcopy(self.obs)
        observations['T6.ugk_occurrences']['value'] = False
        with self.assertRaisesRegex(verify.Invalid, 'ugk_occurrences'):
            verify.native_predicates('T6', observations)

    def test_pointer_addresses_array_and_escaped_keys(self):
        self.assertEqual(0, verify.pointer({'a/b': [{'~test': 0}]}, '/a~1b/0/~0test'))
        with self.assertRaisesRegex(verify.Invalid, 'out of range'):
            verify.pointer([5], '/1')


if __name__ == '__main__':
    unittest.main()
