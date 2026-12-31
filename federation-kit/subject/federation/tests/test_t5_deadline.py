"""Regression controls for the three journal-learning operations' execution budgets."""
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

import lifecycle
from journal_budget import LEARNING_OPERATIONS, NodeBudget


def limits(seconds=10, input_bytes=20, output_bytes=20):
    return {"timeout_seconds": seconds, "input_bytes_max": input_bytes, "output_bytes_max": output_bytes}


class NodeBudgetTests(unittest.TestCase):
    def test_shared_deadline_counts_local_work_and_setup(self):
        now = [100.]
        lease = NodeBudget(limits(seconds=120), clock=lambda: now[0])
        now[0] += 45
        lease.admit_request(b"setup")
        now[0] += 60
        self.assertEqual(lease.remaining_time(), 15)
        now[0] += 15
        with self.assertRaisesRegex(ValueError, "NODE_DEADLINE_EXCEEDED"):
            lease.admit_request(b"graph")

    def test_request_limit_is_inclusive_and_shared_across_calls(self):
        lease = NodeBudget(limits(input_bytes=8))
        lease.admit_request(b"setup")
        lease.admit_request(b"abc")
        with self.assertRaisesRegex(ValueError, "NODE_REQUEST_BYTES_EXCEEDED"):
            lease.admit_request(b"x")

    @unittest.skipUnless(os.name == "posix", "POSIX direct fixture execution")
    def test_both_streams_and_subsequent_worker_share_allowance(self):
        lease = NodeBudget(limits(output_bytes=4))
        proc = lease.capture([sys.executable, "-c", "import os;os.write(1,b'12');os.write(2,b'34')"], None, None)
        self.assertEqual((proc.returncode, proc.stdout, proc.stderr), (0, b"12", b"34"))
        self.assertEqual(lease.output_left, 0)
        with self.assertRaisesRegex(ValueError, "NODE_CAPTURE_BYTES_EXCEEDED"):
            lease.capture([sys.executable, "-c", "print('x')"], None, None)

    @unittest.skipUnless(os.name == "posix", "POSIX direct fixture execution")
    def test_deadline_interrupts_a_quiet_worker_even_with_no_pipes_left(self):
        lease = NodeBudget(limits(seconds=0.15))
        with self.assertRaisesRegex(ValueError, "NODE_DEADLINE_EXCEEDED"):
            lease.capture([sys.executable, "-c", "import os,time;os.close(1);os.close(2);time.sleep(2)"], None, None)

    def test_actual_graph_route_shares_setup_budget_and_checks_local_completion(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            source = object.__new__(lifecycle.Lifecycle)
            source.work = out
            source.paths = {name: out / name for name in ("atlas", "aclab", "private", "supplementary")}
            expected = {"rows": 68, "queries": 2}
            node = {"operation": "journal.graph", "budget": limits(seconds=120),
                    "id": "learning/graph", "attempt_id": "slot", "obligation": {"expected": expected}}
            clock = [100.]
            lease = NodeBudget(node["budget"], clock=lambda: clock[0])
            calls = []

            def worker(op, request, extra=(), budget=None):
                self.assertIs(budget, lease)
                calls.append((op, budget.remaining_time()))
                if op == "setup":
                    clock[0] += 115
                    return {"paths": [out]}
                clock[0] += 6
                return {"rows_compared": 68, "query_results": [1, 2]}

            source.worker = worker
            with patch.object(lifecycle, "NodeBudget", return_value=lease), \
                 patch.object(lifecycle, "readj", return_value=[]), \
                 patch.object(lifecycle, "receipt_graph", return_value=({}, {})):
                with self.assertRaisesRegex(ValueError, "NODE_DEADLINE_EXCEEDED"):
                    source.execute(node, {}, out)
            self.assertEqual(calls, [("setup", 120), ("graph", 5)])

    def test_low_request_ceiling_prevents_dispatch_through_worker(self):
        with tempfile.TemporaryDirectory() as tmp:
            ctx = object.__new__(lifecycle.Lifecycle)
            ctx.work = Path(tmp)
            ctx.donor_src = Mock()
            with self.assertRaisesRegex(ValueError, "NODE_REQUEST_BYTES_EXCEEDED"):
                ctx.worker("preference", {"x": "x"}, budget=NodeBudget(limits(input_bytes=1)))
            ctx.donor_src.assert_not_called()
            self.assertFalse((ctx.work / "request-preference.json").exists())

    def test_supported_nodes_have_declared_budget_before_provider_entry(self):
        ctx = object.__new__(lifecycle.Lifecycle)
        ctx._execute = Mock(return_value={"status": "MATCHED"})
        for op in LEARNING_OPERATIONS:
            node = {"operation": op, "budget": limits()}
            self.assertEqual(ctx.execute(node, {}, None), {"status": "MATCHED"})
            self.assertIsInstance(ctx._execute.call_args.args[-1], NodeBudget)


if __name__ == "__main__":
    unittest.main()
