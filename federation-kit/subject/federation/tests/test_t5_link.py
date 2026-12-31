"""The linker workload tests exact byte admission, source correspondence and capture replay."""
from pathlib import Path
import platform
import sys
import unittest
from unittest.mock import patch

import provider_link as link


def runtime_node(limit, invocation):
    return dict(link.make_node(limit), invocation_id=invocation)


class LinkWorkloadTests(unittest.TestCase):
    def test_only_declared_variable_is_the_input_ceiling(self):
        lower, upper = (link.make_node(n) for n in (1412, 1413))
        self.assertNotEqual(lower.pop("attempt_id"), upper.pop("attempt_id"))
        self.assertEqual(lower["budget"].pop("framed_input_bytes_max"), 1412)
        self.assertEqual(upper["budget"].pop("framed_input_bytes_max"), 1413)
        self.assertEqual(lower, upper)

    def test_byte_overrun_stops_before_native_process_or_build(self):
        node = runtime_node(1412, "test-over")
        with patch.object(link, "build_and_link", side_effect=AssertionError("dispatch forbidden")):
            row = link.execute(node, {}, Path("."))
            replay = link.execute(node, {}, Path("."), recorded=row)
        self.assertEqual(row, replay)
        self.assertEqual(row["value"], {"resource_decision":"REFUSED", "outcome":"REFUSED_AT_ADAPTER",
                                       "input_bytes":1413, "output_bytes":0, "native_dispatches":0})
        self.assertIsNone(row["details"]["native_capture"])
        self.assertEqual(row["details"]["cco_evaluation"]["outcomes"][0]["attempt"], "test-over")

    def test_physical_limit_is_distinct_from_adapter(self):
        node = link.make_node(1413)
        self.assertEqual(node["provider"]["native"]["framed_input_hard_ceiling_bytes"], 524288)
        self.assertEqual(node["provider"]["admission"]["stage"], link.STAGE)
        for value in (-1, 524289, True):
            with self.subTest(value=value), self.assertRaises(ValueError):
                link.make_node(value)

    @unittest.skipUnless(sys.platform == "linux" and platform.machine() in ("x86_64","amd64"), "native fixture")
    def test_equal_boundary_returns_same_bytes_and_replay_does_not_execute_native(self):
        node = runtime_node(1413, "test-equal")
        row = link.execute(node, {}, Path("."))
        self.assertEqual(row["status"], "MATCHED")
        self.assertEqual(row["value"], {"resource_decision":"SATISFIED", "outcome":"LINKED",
                                       "input_bytes":1413, "output_bytes":1453, "native_dispatches":1})
        cap = row["details"]["native_capture"]
        self.assertEqual(bytes.fromhex(cap["stdout_hex"]), link.expected_frame(link.pinned("qty-word.bin")))
        with patch.object(link, "build_and_link", side_effect=AssertionError("no fresh dispatch on replay")):
            self.assertEqual(link.execute(node, {}, Path("."), recorded=row), row)


if __name__ == "__main__":
    unittest.main()
