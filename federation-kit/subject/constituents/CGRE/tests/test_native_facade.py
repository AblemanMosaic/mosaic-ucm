"""Source-only operation discovery and facade contract correspondence."""
import json,subprocess,sys,unittest
from mosaic_cgre import native_runtime as native

class NativeFacade(unittest.TestCase):
    def test_realization_discovery(self):
        expected=native.invoke('discover')
        self.assertEqual(expected['package_version'],'0.3.0a1')
        self.assertEqual(expected['authority_effect'],'NONE')
        self.assertTrue(expected['selection_policy']['no_fallback'])
        for argv in (['realizations'],['native','discover']):
            p=subprocess.run([sys.executable,'-B','-m','mosaic_cgre',*argv],capture_output=True,check=True)
            self.assertEqual(json.loads(p.stdout),expected)
    def test_native_contracts(self):
        for name in ('cli','architecture','r5-operations','receiver-target','realizations'):
            p=subprocess.run([sys.executable,'-B','-m','mosaic_cgre','native','contract','--contract',name],capture_output=True,check=True)
            self.assertEqual(json.loads(p.stdout),native.contract(name))
        self.assertEqual(len(native.contract('cli')['operations']),17)
