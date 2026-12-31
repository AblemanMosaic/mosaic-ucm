#!/usr/bin/env python3
"""Generate the exact P/PPI Windows staging-resilience adapter contract."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "spec" / "PIPPI-WINDOWS-STAGING-RESILIENCE-ADAPTER.json"
SOURCE_PATHS = (
    "docs/PIPPI-WINDOWS-STAGING-RESILIENCE.md",
    "skill/pippi-windows-staging-resilience/SKILL.md",
    "skill/pippi-windows-staging-resilience/references/failure-signatures.md",
    "skill/pippi-windows-staging-resilience/scripts/probe_windows_staging.py",
)
BOUNDARY = {
    "standing": "INFORMATION_ONLY",
    "authority_effect": "NONE",
    "real_a5": False,
    "g0": "CLOSED",
}


def canonical(value: object) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False).encode("utf-8")


def sha(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def record() -> dict[str, object]:
    members = []
    for relative in SOURCE_PATHS:
        raw = (ROOT / relative).read_bytes()
        members.append({"path": relative, "sha256": sha(raw), "bytes": len(raw)})
    source_body = {"members": members, "member_count": len(members)}
    body = {
        "schema": "mosaic.ucm.pippi-windows-staging-resilience-adapter.v0.1",
        "adapter_id": "PIPPI_WINDOWS_STAGING_RESILIENCE",
        "classification": "APPLICATION_ADAPTER",
        "public_version": "v0.1",
        "engineering_revision": "r040",
        "pack_id": "WINDOWS_STAGING_RESILIENCE",
        "source_members": members,
        "source_root": sha(canonical(source_body)),
        "reused_ucm_primitives": [
            "EFFECT_RECOVERY",
            "EXECUTION_CONTEXT",
            "NO_UNCERTAIN_REDISPATCH",
            "PROCESS_CUSTODY",
        ],
        "diagnostic_classes": [
            "LOOPBACK_DENIED",
            "PRODUCT_OR_UNKNOWN_FAILURE",
            "TEMP_ACL_DENIED",
        ],
        "permitted_recommendations": [
            "HOLD_TEMP_CUSTODY",
            "WORKSPACE_TEMP_AND_LOOPBACK_AVAILABLE",
            "WORKSPACE_TEMP_AVAILABLE_LOOPBACK_REQUIRES_SCOPED_EXCEPTION",
            "WORKSPACE_TEMP_AVAILABLE_LOOPBACK_UNKNOWN",
        ],
        "default_selected": False,
        "probe_is_evidence": False,
        "probe_is_qualification": False,
        "enforced_host_claim": False,
        "raw_exception_message_disclosure": False,
        "uncertain_effect_redispatch_allowed": False,
        **BOUNDARY,
    }
    return {**body, "adapter_root": sha(canonical(body))}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--write", action="store_true")
    group.add_argument("--check", action="store_true")
    args = parser.parse_args()
    expected = canonical(record()) + b"\n"
    mismatch = not OUTPUT.is_file() or OUTPUT.read_bytes() != expected
    if args.write:
        OUTPUT.parent.mkdir(parents=True, exist_ok=True)
        OUTPUT.write_bytes(expected)
        mismatch = False
    result = {"status": "PASS" if not mismatch else "REFUSED",
              "path": OUTPUT.relative_to(ROOT).as_posix(),
              "adapter_root": record()["adapter_root"],
              "mismatch": mismatch, **BOUNDARY}
    print(json.dumps(result, sort_keys=True))
    return 0 if not mismatch else 3


if __name__ == "__main__":
    raise SystemExit(main())
