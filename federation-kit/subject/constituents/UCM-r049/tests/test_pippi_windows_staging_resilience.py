from __future__ import annotations

import importlib.util
import json
from pathlib import Path
import tempfile
import sys
import unittest


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))


def load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


class WindowsStagingResilienceTests(unittest.TestCase):
    def test_generated_adapter_contract_matches_exact_sources(self):
        builder = load("windows_staging_contract",
                       ROOT / "tools/build_pippi_windows_staging_adapter.py")
        observed = json.loads((
            ROOT / "spec/PIPPI-WINDOWS-STAGING-RESILIENCE-ADAPTER.json"
        ).read_text(encoding="utf-8"))
        self.assertEqual(observed, builder.record())
        self.assertEqual(observed["classification"], "APPLICATION_ADAPTER")
        self.assertFalse(observed["probe_is_qualification"])
        self.assertFalse(observed["enforced_host_claim"])
        self.assertEqual(observed["authority_effect"], "NONE")

    def test_optional_pack_is_built_in_but_not_selected_by_default(self):
        from ucm.pippi_packs import pack_registry

        registry = pack_registry()
        row = next(item for item in registry["packs"]
                   if item["pack_id"] == "WINDOWS_STAGING_RESILIENCE")
        self.assertEqual(row["distribution"], "BUILT_IN")
        self.assertFalse(row["required"])
        self.assertFalse(row["default_selected"])
        for profile, packs in registry["profiles"].items():
            self.assertEqual("WINDOWS_STAGING_RESILIENCE" in packs,
                             profile == "FULL_MOSAIC")

    def test_probe_uses_workspace_temp_cleans_up_and_redacts_errors(self):
        probe = load("windows_staging_probe",
                     ROOT / "skill/pippi-windows-staging-resilience/scripts/probe_windows_staging.py")
        scratch = ROOT / ".targeted-temp"
        scratch.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=scratch) as raw:
            parent = Path(raw)
            result = probe._workspace_temp_probe(parent)
            self.assertEqual(result, {"status": "PASS"})
            self.assertEqual(list(parent.iterdir()), [])
        error = probe._error(PermissionError("C:/Users/private/example"))
        self.assertNotIn("message", error)
        self.assertFalse(error["raw_message_disclosed"])
        self.assertEqual(len(error["message_sha256"]), 64)

    def test_release_and_cold_boot_builders_carry_the_adapter(self):
        release = load("release_with_windows_staging", ROOT / "tools/build_release.py")
        names = {path.relative_to(ROOT).as_posix() for path in release.runtime_files()}
        for required in (
            "skill/pippi-windows-staging-resilience/SKILL.md",
            "skill/pippi-windows-staging-resilience/references/failure-signatures.md",
            "skill/pippi-windows-staging-resilience/scripts/probe_windows_staging.py",
            "spec/PIPPI-WINDOWS-STAGING-RESILIENCE-ADAPTER.json",
            "docs/PIPPI-WINDOWS-STAGING-RESILIENCE.md",
        ):
            self.assertIn(required, names)
        source = (ROOT / "tools/build_pippi_cold_boot.py").read_text(encoding="utf-8")
        self.assertIn('"pippi-windows-staging-resilience"', source)
        self.assertIn("PIPPI-WINDOWS-STAGING-RESILIENCE-ADAPTER.json", source)


if __name__ == "__main__":
    unittest.main()
