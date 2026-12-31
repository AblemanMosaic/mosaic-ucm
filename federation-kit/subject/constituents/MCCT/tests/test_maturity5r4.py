"""Ordinary focused controls for the portable general-region realization."""
import unittest
from mcct_portable5 import campaign as c, emit, model
from mcct_general2 import frontend as f


class PortableGeneralTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.programs = c.parent.programs()
        cls.cases = {row['id']: row for row in c.roster()}
        cls.cache = {}

    def image(self, name):
        ss, cfg = self.programs[name]
        return f.link([f.compile_module(s) for s in ss], cfg)

    def built(self, name, target):
        key = name, target
        if key not in self.cache:
            art, meta = emit.build(self.image(name), target)
            self.cache[key] = (art, meta, model.ProcessModel(target, art['entry.elf']))
        return self.cache[key]

    def check_case(self, case_id):
        row = self.cases[case_id]
        for t in c.TARGETS:
            with self.subTest(target=t):
                _, meta, proc = self.built(row['program'], t)
                result = proc.run(row['raw'], meta['returns'], max_steps=c.STEP_LIMIT, chunk=17)
                self.assertEqual(result['outcome'], row['expected'])
        return row['expected']

    def test_scalar_and_control(self):
        self.check_case('scalar-all')
        self.check_case('control')

    def test_while(self):
        self.check_case('while')
        self.check_case('while_hold')

    def test_record_resource_order(self):
        for n in ('record_heap', 'record_alloc', 'record_order'):
            self.check_case(n)

    def test_staged_output(self):
        for n in ('output_bounds', 'output_byte', 'output_empty'):
            self.check_case(n)

    def test_recursion_alias(self):
        self.check_case('v1-recursion_alias')

    def test_recursion_resources(self):
        for n in ('fuel', 'call_depth', 'heap_cells', 'allocations'):
            self.check_case('v1-recursion_' + n)

    def test_sixteen_arguments(self):
        self.check_case('abi-16')

    def test_short_reads_and_writes(self):
        row = self.cases['null']
        for t in c.TARGETS:
            _, meta, proc = self.built(row['program'], t)
            for chunk in (1, 17, 4096):
                result = proc.run(row['raw'], meta['returns'], max_steps=c.STEP_LIMIT, chunk=chunk)
                self.assertEqual(result['outcome'], row['expected'])

    def test_direct_elf_layout(self):
        for t in c.TARGETS:
            a, m, p = self.built('scalar_ops', t)
            self.assertEqual(a['entry.text'], p.code)
            self.assertEqual(p.meta['machine'], emit.TARGETS[t][1])
            self.assertEqual(p.meta['data_bytes'], m['data_bytes'])
            self.assertEqual(p.meta['entry'], emit.BASE + emit.TEXT)
            self.assertEqual(p.meta['segments'], 3)
            self.assertTrue(all(x % 16 == 0 for x in m['frames'].values()))

    def test_deterministic_emission(self):
        for t in c.TARGETS:
            a, m, _ = self.built('scalar_ops', t)
            self.assertEqual((a, m), emit.build(self.image('scalar_ops'), t))

    def test_all_compiler_stages_emit(self):
        for n in c.parent.STAGES:
            for t in c.TARGETS:
                a, m, p = self.built(n, t)
                self.assertEqual(a['entry.text'], p.code)
                self.assertGreater(m['functions'], 0)
                self.assertLessEqual(m['stack_bytes'], emit.MAX_STACK)

    def test_model_hold_is_distinct(self):
        for t in c.TARGETS:
            _, m, p = self.built('scalar_ops', t)
            self.assertEqual(p.run(b'', m['returns'], max_steps=1)['outcome'],
                             {'status': 'MODEL_HELD', 'reason': 'STEP_LIMIT'})

    def test_fixed_roster(self):
        self.assertEqual(len(c.roster()), 71)
        self.assertEqual(len(self.cases), 71)
        self.assertEqual(len(self.programs), 31)
        self.assertFalse(any(row['private'] for row in c.roster()))


if __name__ == '__main__':
    unittest.main()
