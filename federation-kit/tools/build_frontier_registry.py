"""Build the exact-head registry for the ClaudeWork-owned system frontiers.

The registry distinguishes session-owner subject roots from independently
recomputed tree and archive identities.  A filesystem locator is navigation,
never identity or authority.
"""
from __future__ import annotations

import hashlib
import json
import re
import tomllib
from pathlib import Path
from typing import Any


WORK = Path(__file__).resolve().parents[1]
CLAUDE = Path("C:/Mosaic/ClaudeWork")
SUBJECT = WORK / "subject"
OUT = WORK / "registry" / "CLAUDEWORK-SYSTEM-HEADS.json"


def canonical(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False).encode("utf-8")


def sha(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def rooted(domain: str, value: Any) -> str:
    return sha(domain.encode("ascii") + b"\0" + canonical(value))


def identity(path: Path) -> dict[str, Any]:
    raw = path.read_bytes()
    return {"bytes": len(raw), "sha256": sha(raw)}


def relative(path: Path) -> str:
    return path.resolve().relative_to(CLAUDE.resolve()).as_posix()


def tree_identity(path: Path) -> dict[str, Any]:
    rows = []
    files = [item for item in path.rglob("*") if item.is_file()]
    for item in sorted(files, key=lambda item: item.relative_to(path).as_posix()):
        if any(part in {"__pycache__", ".git", ".venv", "node_modules"}
               for part in item.relative_to(path).parts):
            continue
        raw = item.read_bytes()
        rows.append({"path": item.relative_to(path).as_posix(),
                     "bytes": len(raw), "sha256": sha(raw)})
    return {"member_count": len(rows), "logical_bytes": sum(r["bytes"] for r in rows),
            "tree_root": rooted("UCM02.CLAUDEWORK.EXACT.TREE.V1", {"members": rows})}


def version(path: Path) -> str | None:
    config = path / "pyproject.toml"
    if not config.is_file():
        return None
    data = tomllib.loads(config.read_text("utf-8"))
    return data.get("project", {}).get("version")


def backend_profile(path: Path) -> dict[str, Any]:
    counts: dict[str, int] = {}
    for item in path.rglob("*"):
        if not item.is_file() or any(part in {"__pycache__", ".git", ".venv", "node_modules"}
                                     for part in item.relative_to(path).parts):
            continue
        suffix = item.suffix.lower() or "<none>"
        counts[suffix] = counts.get(suffix, 0) + 1
    return {
        "python_source_observed": counts.get(".py", 0) > 0,
        "c_or_cpp_source_observed": sum(counts.get(key, 0) for key in (".c", ".h", ".cc", ".cpp")) > 0,
        "web_source_observed": sum(counts.get(key, 0) for key in (".js", ".mjs", ".ts", ".html", ".css")) > 0,
        "hlir_source_observed": counts.get(".hlir", 0) > 0,
        "native_binary_observed": sum(counts.get(key, 0) for key in (".exe", ".dll", ".so", ".elf")) > 0,
        "observation_only": True,
    }


def latest_projection(owner: Path) -> Path:
    candidates = []
    for path in owner.rglob("PROGRAM-GRAPH-PROJECTION.json"):
        text = path.parent.name.lower()
        numbers = [int(value) for value in re.findall(r"(?:t|turn-?)(\d+)", text)]
        score = max(numbers) if numbers else -1
        candidates.append((score, "attempt" not in text, path.as_posix(), path))
    if not candidates:
        raise ValueError(f"NO_PROGRAM_GRAPH_PROJECTION:{owner}")
    return max(candidates)[-1]


def session_head(system_id: str, owner_rel: str, source_rel: str, relation: str,
                 declared_version: str | None = None) -> dict[str, Any]:
    owner = CLAUDE / owner_rel
    projection = latest_projection(owner)
    data = json.loads(projection.read_bytes())
    source = CLAUDE / source_rel
    return {
        "system_id": system_id,
        "owner": "CLAUDEWORK_SESSION_FRONTIER",
        "head_kind": "OWNER_SESSION_SUBJECT_ROOT",
        "owner_projection_locator": relative(projection),
        "owner_projection_identity": identity(projection),
        "subject_root": data["subject_root"],
        "graph_root": data["graph_root"],
        "projection_root": data["projection_root"],
        "anchor_status": data.get("anchor_status", "UNKNOWN"),
        "closure_claim_permitted": data.get("closure_claim_permitted", False),
        "source_candidate_locator": source_rel,
        "declared_version": declared_version or version(source),
        "backend_profile": backend_profile(source),
        "relation_to_ucm_v02": relation,
        "evidence_grade": "OWNER_SESSION_DECLARED_NOT_INDEPENDENTLY_ANCHORED",
        "locator_is_identity": False,
        "authority_effect": "NONE",
    }


def artifact_head(system_id: str, artifact_rel: str, relation: str,
                  declared_version: str | None = None) -> dict[str, Any]:
    artifact = CLAUDE / artifact_rel
    if not artifact.is_file():
        raise ValueError(f"MISSING_EXACT_ARTIFACT:{artifact_rel}")
    return {
        "system_id": system_id,
        "owner": "CLAUDEWORK_SESSION_FRONTIER",
        "head_kind": "EXACT_ARTIFACT",
        "artifact_locator": artifact_rel,
        "artifact_identity": identity(artifact),
        "declared_version": declared_version,
        "relation_to_ucm_v02": relation,
        "evidence_grade": "EXACT_BYTES_RECOMPUTED",
        "locator_is_identity": False,
        "authority_effect": "NONE",
    }


def tree_head(system_id: str, source_rel: str, relation: str,
              declared_version: str | None = None) -> dict[str, Any]:
    source = CLAUDE / source_rel
    if not source.is_dir():
        raise ValueError(f"MISSING_EXACT_TREE:{source_rel}")
    return {
        "system_id": system_id,
        "owner": "CLAUDEWORK_SESSION_FRONTIER",
        "head_kind": "EXACT_TREE_CANDIDATE",
        "source_candidate_locator": source_rel,
        "tree_identity": tree_identity(source),
        "declared_version": declared_version or version(source),
        "backend_profile": backend_profile(source),
        "relation_to_ucm_v02": relation,
        "evidence_grade": "EXACT_TREE_RECOMPUTED",
        "locator_is_identity": False,
        "authority_effect": "NONE",
    }


def constituent_head(system_id: str, subpath: str, relation: str,
                     declared_version: str | None = None) -> dict[str, Any]:
    source = SUBJECT / subpath
    if not source.is_dir():
        raise ValueError(f"MISSING_V02_CONSTITUENT:{subpath}")
    return {
        "system_id": system_id,
        "owner": "UCM_V02_SESSION_FRONTIER",
        "head_kind": "UCM_V02_EXACT_CONSTITUENT_TREE",
        "distribution_locator": subpath,
        "tree_identity": tree_identity(source),
        "declared_version": declared_version or version(source),
        "relation_to_ucm_v02": relation,
        "evidence_grade": "EXACT_TREE_RECOMPUTED_FROM_VERIFIED_T9_DISTRIBUTION",
        "locator_is_identity": False,
        "authority_effect": "NONE",
    }


def build() -> dict[str, Any]:
    entries = [
        artifact_head("UCM-V02-T9", "ucm-v02/intake/UCM-v0.2-T9-R001-FULL-SOURCE/SOURCE-CATALOG.json",
                      "FEDERATION_BASELINE", "0.2 T9 R001"),
        artifact_head("UCM-PIPPI-R049", "governor/ucm-kit-r049/KIT-MANIFEST.json",
                      "BYTE_IDENTICAL_TO_V02_CONSTITUENT", "0.1 r049"),
        constituent_head("CCO", "constituents/CCO", "PINNED_CONSTITUENT_FIRST_CLASS_PROVIDER", "Turn F r001"),
        constituent_head("UGK-R178", "constituents/UGK-r178", "PINNED_CONSTITUENT", "0.2.0 r178"),
        constituent_head("ACLAB", "constituents/ACLab", "PINNED_CONSTITUENT_IDENTICAL_TO_CLAUDEWORK_ARCHIVE", "0.5.0a1"),
        constituent_head("COMPUTATIONAL-ULTRA", "constituents/Computational-Ultra", "PINNED_CONSTITUENT_IDENTICAL_TO_CLAUDEWORK_ARCHIVE", "0.1.0a1"),
        constituent_head("OPTIMIZATION-ATLAS", "constituents/Optimization-Atlas", "PINNED_CONSTITUENT_PARALLEL_TO_COMPUTATIONAL_ATLAS", "Batch E r001"),
        constituent_head("CMBA", "constituents/CMBA-wheel-contents", "PINNED_CONSTITUENT", "0.1.0a7"),
        constituent_head("GOORRT", "reference-sources/GOORRT", "REFERENCE_ONLY"),
        session_head("MCCT", "mcct/governance/pippi-claudework-r049", "mcct/repo",
                     "OWNER_FRONTIER_BEHIND_V02_PINNED_MATURITY_LINE", "0.11.0a1 SS3"),
        tree_head("CGRE-CLAUDEWORK", "cgre/r002-port/mosaic-cgre",
                  "OWNER_FRONTIER_BEHIND_V02_PINNED_0_3_LINE", "0.1.0rc1"),
        session_head("MCG", "mcg/mcg-universal-program-20261109/implementation/governance/pippi-claudework-r049",
                     "mcg/mcg-universal-program-20261109/implementation", "NEW_PROVIDER"),
        session_head("MCIC", "mcic/governance/pippi-claudework-r049",
                     "mcic/qualify/p5-corrected-windows-r001/candidate", "NEW_PROVIDER", "0.11.0a1"),
        session_head("MEC", "mec/governance/pippi-claudework-r049",
                     "mec/batch-g-u4/mosaic-environment-compiler", "NEW_PROVIDER", "0.1.0a8"),
        session_head("MOSAIC-CONSOLE", "mosaic-console/governance/pippi-claudework-r049",
                     "mosaic-console/mosaic-console-world-v0.1-mvw-client-e-staging", "NEW_PROVIDER_STAGING_HEAD", "0.1 staging"),
        session_head("MOSAIC-WORLD-ENGINE", "mosaic-world-engine/governance/pippi-claudework-r049",
                     "mosaic-world-engine/world-core-r013", "NEW_PROVIDER", "world-core r013"),
        session_head("MVW", "mvw/governance/pippi-claudework-r049", "mvw",
                     "NEW_PROVIDER_MULTI_COMPONENT_FRONTIER"),
        session_head("SEMCRYS", "semcrys/governance/pippi-claudework-r049", "semcrys/core",
                     "OWNER_FRONTIER_NEWER_PARALLEL_TO_V02_REFERENCE", "0.1.1"),
        session_head("MOSAIC-UI", "session-artifacts/governance/pippi-claudework-r049", "mosaic-ui/source",
                     "NEW_PROVIDER_WITH_PYTHON_AND_C_REALIZATIONS", "0.2.0rc6"),
        session_head("TABSTER", "tabster/governance/pippi-claudework-r049",
                     "tabster/bundle-r005/development/durable-browsing", "NEW_PROVIDER", "0.1.0.dev10"),
        tree_head("MMC", "mmc/mosaic-migration-compiler", "NEW_PROVIDER", "0.1.0a9"),
        artifact_head("MEMORY-VAULT", "memory-vault/standalone-hosting-r003/mosaic-memory-vault-0.1.0-windows-x64.zip",
                      "NEW_PROVIDER_AND_OPTIONAL_PACK", "0.1.0 r003"),
        tree_head("MOSAIC-READER", "mosaic-reader/standalone-0.2.0rc1-r003/mosaic-reader-windows-x64",
                  "NEW_PROVIDER_AND_CLIENT", "0.2.0rc1 r003"),
        artifact_head("COMPUTATIONAL-ATLAS", "computational-atlas/releases/Computational_Atlas_r006_c1_release/Computational_Atlas_CANONICAL_CANDIDATE_r006_c1.zip",
                      "PARALLEL_LINE_TO_OPTIMIZATION_ATLAS", "r006 c1"),
        artifact_head("COMPUTATIONAL-BRIDGES", "computational-atlas/releases/Computational_Bridges_v0_7_r001_release/Computational_Bridges_v0_7_r001.zip",
                      "NEW_EXPERIMENTAL_INSTITUTION_NOT_CONSTITUTIONAL_KERNEL", "0.7 r001"),
    ]
    entries.sort(key=lambda row: row["system_id"])
    counts: dict[str, int] = {}
    for row in entries:
        counts[row["head_kind"]] = counts.get(row["head_kind"], 0) + 1
    body = {
        "schema": "ucm02.claudework-system-head-registry.v0.1",
        "registry_id": "CLAUDEWORK-FRONTIERS-2026-11-27-R001",
        "ucm_federation_baseline": "UCM02.T9.R001",
        "successor_working_edition": "UCM02.T10.R001-CANDIDATE",
        "owner_policy": "The named ClaudeWork sessions provisionally control their system frontiers. This does not merge identities or grant publication authority.",
        "version_policy": "Preserve each public version. Engineering revision advancement is the default; public version changes require explicit user authorization.",
        "entry_count": len(entries),
        "head_kind_counts": counts,
        "entries": entries,
        "standing": "INFORMATION_ONLY",
        "authority_effect": "NONE",
        "real_a5": False,
        "g0": "CLOSED",
    }
    return {**body, "registry_root": rooted("UCM02.CLAUDEWORK.SYSTEM.HEAD.REGISTRY.V0.1", body)}


def main() -> int:
    value = build()
    OUT.write_bytes(json.dumps(value, indent=2, sort_keys=True, ensure_ascii=False).encode("utf-8") + b"\n")
    print(json.dumps({"status": "PASS", "entries": value["entry_count"],
                      "registry_root": value["registry_root"], **{k: value[k] for k in ("standing", "authority_effect")}},
                     sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
