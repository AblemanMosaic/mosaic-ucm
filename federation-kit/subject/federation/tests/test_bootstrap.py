"""Ordinary contract tests, no native execution or process dispatch."""
import unittest
import bootstrap as b


class BootstrapTests(unittest.TestCase):
    def test_restricted_auto(self):
        self.assertEqual(b.negotiate('AUTO',b.HOST_CAPS)['selected'],'HOSTED')
    def test_hybrid_no_silent_fallback(self):
        r=b.negotiate('HYBRID',b.HOST_CAPS)
        self.assertEqual(r['status'],'HELD_ENVIRONMENT_CAPABILITY')
        self.assertFalse(r['fallback_after_refusal'])
    def test_hybrid_handoff(self):
        r=b.negotiate('AUTO',dict.fromkeys(b.CAPS,True))
        self.assertEqual(r['status'],'HYBRID_HANDOFF_ONLY')
    def test_native_not_claimed(self):
        self.assertEqual(b.negotiate('NATIVE',dict.fromkeys(b.CAPS,True))['status'],'HELD_NATIVE_FEDERATION')
    def test_declared_capabilities_required(self):
        with self.assertRaises(ValueError):b.negotiate('AUTO',{})
        with self.assertRaises(ValueError):b.negotiate('AUTO',dict(b.HOST_CAPS,source_read=1))
    def test_known_process_entrypoint_held(self):
        fence=b.Fence()
        with self.assertRaises(PermissionError):fence.audit('subprocess.Popen',())
        self.assertEqual(fence.denied,['subprocess.Popen'])
    def test_known_native_loader_held(self):
        fence=b.Fence()
        with self.assertRaises(PermissionError):fence.audit('ctypes.dlopen',())
        self.assertEqual(fence.denied,['ctypes.dlopen'])
    def test_cumulative_request_accounting(self):
        x=b.Hosted.__new__(b.Hosted);x.input_left=3;x.measurements=[]
        x.admit(b'ab','first');x.admit(b'c','second')
        self.assertEqual(x.input_left,0)
        with self.assertRaises(ValueError):x.admit(b'd','third')
    def test_preserve_external_gates(self):
        self.assertEqual(len(b.HOLDS),14)
        self.assertEqual(b.BOUND['authority_effect'],'NONE')
