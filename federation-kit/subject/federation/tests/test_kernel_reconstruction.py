"""Turn 9 portable reconstruction, receipt and output-directory contracts."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import kernel_reconstruction as reconstruction
import ucm02 as u


class ReconstructionTests(unittest.TestCase):
    def test_unknown_profile_creates_no_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / 'build'
            with self.assertRaisesRegex(ValueError, 'UNKNOWN_BOOTSTRAP_PROFILE'):
                reconstruction.reconstruct(u.ROOT.parent, 'auto', out)
            self.assertFalse(out.exists())

    def test_scratch_must_be_outside_source(self):
        with self.assertRaisesRegex(ValueError, 'OUTSIDE_SEALED'):
            reconstruction.reconstruct(u.ROOT.parent, 'hosted', u.ROOT)

    def test_existing_build_must_not_be_reused_for_reconstruction(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(FileExistsError):
                reconstruction.reconstruct(u.ROOT.parent, 'hosted', tmp)

    def test_failed_build_releases_its_directory_for_retry(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / 'build'
            with patch.object(reconstruction, '_pair', side_effect=ValueError('interrupted build')):
                with self.assertRaisesRegex(ValueError, 'interrupted build'):
                    reconstruction.reconstruct(u.ROOT.parent, 'hosted', out)
            self.assertFalse(out.exists())
            reconstruction.reconstruct(u.ROOT.parent, 'hosted', out)
            self.assertTrue((out / 'reconstruction.json').is_file())

    def test_portable_receipt_binds_both_checked_images_with_no_processes(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / 'build'
            with patch('subprocess.Popen', side_effect=AssertionError('unexpected process launch')):
                sk, ck, receipt = reconstruction.reconstruct(u.ROOT.parent, 'hosted', out)
                reconstruction.check_receipt(u.ROOT.parent, receipt)
            self.assertEqual(receipt['kernels']['scheduler']['image_root'], sk.image['image_root'])
            self.assertEqual(receipt['kernels']['composition']['image_root'], ck.image['image_root'])
            self.assertIsNone(receipt['compiler'])
            self.assertEqual((out / 'reconstruction.json').read_bytes(), u.canonical(receipt))
            self.assertEqual([p.name for p in out.iterdir()], ['reconstruction.json'])

    def test_receipt_rejects_swapped_kernel_identity(self):
        _, _, receipt = reconstruction.reconstruct(u.ROOT.parent, 'hosted')
        receipt['kernels']['scheduler'] = receipt['kernels']['composition']
        with self.assertRaisesRegex(ValueError, 'KERNEL_PAIR_RECEIPT_MISMATCH'):
            reconstruction.check_receipt(u.ROOT.parent, receipt)

    def test_receipt_checks_integer_types(self):
        _, _, receipt = reconstruction.reconstruct(u.ROOT.parent, 'hosted')
        receipt['live_effect_grants'] = False
        with self.assertRaisesRegex(ValueError, 'KERNEL_PAIR_RECEIPT_MISMATCH'):
            reconstruction.check_receipt(u.ROOT.parent, receipt)

    def test_missing_native_host_has_no_fallback_or_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / 'build'
            with patch.object(reconstruction.platform, 'machine', return_value='aarch64'):
                with self.assertRaisesRegex(ValueError, 'NATIVE_LINUX_X86_64_REQUIRED'):
                    reconstruction.reconstruct(u.ROOT.parent, 'native', out)
            self.assertFalse(out.exists())
