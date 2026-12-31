"""Zero-authority cold-boot orientation projection for UGK.

`ugk orient` composes already-governed descriptive sources into one deterministic
entry view. It is navigation only: no authority, standing, admission, or effect
is created by this projection. Deployment state is read-only when supplied.
"""
from __future__ import annotations

import hashlib
import json
import re
from collections import Counter
from pathlib import Path
from typing import Any


def _root() -> Path:
    return Path(__file__).resolve().parents[1]


def _canon(obj: Any) -> bytes:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def _release_projection(root: Path) -> dict[str, Any]:
    text = (root / "RELEASE.txt").read_text(encoding="utf-8")
    def field(label: str) -> str | None:
        m = re.search(r"^" + re.escape(label) + r":\s+([^\s]+)", text, re.M)
        return m.group(1) if m else None
    return {
        "version": __import__("ugk").__version__,
        "release": field("release") or "UNASSIGNED",
        "internal_identity_state": "IDENTITY_DECLARED_IN_SUBJECT",
        "publication_standing": "EXTERNAL_PROVENANCE_REQUIRED",
        "publication_rule": (
            "The subject may identify its release/version/frame but cannot self-establish "
            "canonical mint/publication standing; consult an external mint-provenance receipt "
            "and exact-byte release evidence."
        ),
    }


def _deployment_state(state_dir: str | None) -> tuple[dict[str, Any], bool]:
    """Return read-only deployment summary and whether an explicit unreadable state is an error."""
    if not state_dir:
        return {
            "status": "NOT_ESTABLISHED_NO_STATE_DIR",
            "chain_intact": None,
            "receipt_count": None,
            "authority_model": "not established",
            "note": "Supply --state-dir to project deployment-bound receipt/authority state.",
        }, False
    sd = Path(state_dir).resolve()
    db = sd / "ugk.db"
    if not db.is_file():
        return {
            "status": "NOT_ESTABLISHED_STATE_ABSENT",
            "state_dir": str(sd),
            "chain_intact": None,
            "receipt_count": None,
            "authority_model": "not established",
            "note": "No ugk.db exists; orientation did not create state.",
        }, False
    try:
        from ugk.storage.store import UGKReceiptStore
        store = UGKReceiptStore(db_path=str(db), read_only=True)
        model_id = "not declared"
        model_hash = ""
        try:
            row = store._conn.execute(
                "SELECT model_id, model_hash FROM authority_model_archive ORDER BY timestamp DESC LIMIT 1"
            ).fetchone()
            if row:
                model_id, model_hash = row
        except Exception:
            pass
        if model_id == "not declared":
            try:
                from ugk.charter import DeploymentManifest
                manifest = DeploymentManifest.load(sd)
                if manifest and manifest.verify_hash() and manifest.verify_derived_fields():
                    model_id = manifest.authority_model
                    model_hash = manifest.manifest_hash
            except Exception:
                pass
        out = {
            "status": "AVAILABLE_READ_ONLY",
            "state_dir": str(sd),
            "chain_intact": bool(store.verify_stream_hash()),
            "receipt_count": int(store.receipt_count()),
            "authority_model": model_id,
        }
        if model_hash:
            out["authority_model_source_hash"] = model_hash
        return out, False
    except Exception as exc:
        return {
            "status": "REFUSED_STATE_UNREADABLE",
            "state_dir": str(sd),
            "chain_intact": None,
            "receipt_count": None,
            "authority_model": "not established",
            "error": f"{type(exc).__name__}: {exc}",
        }, True


def build_orientation(*, state_dir: str | None = None, template_id: str | None = None) -> tuple[dict[str, Any], bool]:
    """Build a deterministic, source-bound orientation projection.

    The returned bool is True only when an explicitly supplied deployment state was
    unreadable. Missing state is a lawful NOT_ESTABLISHED posture, not an error.
    """
    root = _root()
    from ugk.self_description import SUBSYSTEMS, CONCEPTS, capability_records, current_frame
    from ugk.invariants import INVARIANT_REGISTRY
    from ugk.storage.binding import LEGEND_HASH, LEGEND_ENTRY_COUNT
    from ugk.orchestration.environment import derive_environment_profile
    from ugk.orchestration.policy import derive_orchestration_policy

    profile = derive_environment_profile(template_id)
    policy = derive_orchestration_policy(profile)
    caps = capability_records()
    cap_status = Counter(r["status"] for r in caps)
    deployment, state_error = _deployment_state(state_dir)
    active = [s.subsystem_id for s in SUBSYSTEMS if not s.status.startswith("DORMANT")]
    dormant = [s.subsystem_id for s in SUBSYSTEMS if s.status.startswith("DORMANT")]
    no_native = sorted(r["capability_id"] for r in caps if r["status"] == "DECLARED_NO_UGK_REALIZATION")

    payload: dict[str, Any] = {
        "schema": "ugk.agent-orientation.v1",
        "projection": {
            "kind": "COLD_BOOT_ORIENTATION",
            "authority_effect": "NONE",
            "standing_effect": "NONE",
            "effect_authority": "NONE",
            "deterministic_for_same_sources": True,
            "source_bound": True,
            "claim_ceiling": "DESCRIPTIVE_NAVIGATION_ONLY",
        },
        "identity_and_publication": _release_projection(root),
        "constitutional_frame": {
            **current_frame(),
            "legend_hash": LEGEND_HASH,
            "legend_entries": LEGEND_ENTRY_COUNT,
            "invariant_count": len(INVARIANT_REGISTRY),
        },
        "deployment_state": deployment,
        "execution_environment": {
            "profile": profile.as_dict(),
            "derived_orchestration_policy": policy.as_dict(),
            "boundary": "execution strategy only; semantic/authority/standing effects NONE",
        },
        "system_topology": {
            "subsystem_count": len(SUBSYSTEMS),
            "active_or_bounded_subsystems": sorted(active),
            "dormant_or_opt_in_subsystems": sorted(dormant),
            "concept_count": len(CONCEPTS),
            "concept_ids": sorted(c.concept_id for c in CONCEPTS),
        },
        "evidence_topology": {
            "machine_capability_count": len(caps),
            "capability_status_counts": dict(sorted(cap_status.items())),
            "declared_no_native_ugk_realization": no_native,
            "headless_runner": "ACTIVE_REFERENCE_INSTRUMENT",
            "ctr": "COVERAGE_TRACEABILITY_NOT_SATISFACTION",
            "esr": "DISCOVERY_NOT_REALIZATION_OR_AUTHORITY",
        },
        "epistemic_and_reliance": {
            "esa": "DERIVED_DEFEASIBLE; establish subject-specific claims from governed evidence",
            "srsa": "DERIVED_DEFEASIBLE; lit reliance axes do not authorize effects",
            "deployment_projection": (
                "AVAILABLE_FROM_READ_ONLY_STATE" if deployment["status"] == "AVAILABLE_READ_ONLY"
                else "NOT_ESTABLISHED_WITHOUT_READABLE_DEPLOYMENT_STATE"
            ),
            "next_evidence_commands": [
                "ugk health --state-dir <dir> --format json",
                "ugk explain ESR",
                "ugk explain ESA",
                "ugk explain SRSA",
                "ugk explain HeadlessRunner",
                "ugk explain CTR",
            ],
        },
        "lawful_next_moves": [
            {"move": "inspect", "status": "AVAILABLE", "authority_required": False, "route": "ugk explain <concept>"},
            {"move": "derive_environment", "status": "AVAILABLE", "authority_required": False, "route": "ugk environment --template <id>"},
            {"move": "gather_witness", "status": "CAPABILITY_DEPENDENT", "authority_required": False, "route": "HeadlessRunner / consumer evidence provider"},
            {"move": "resume_verification", "status": "CONDITIONAL", "authority_required": False, "condition": "exact subject_root + plan_root + admissible checkpoint"},
            {"move": "govern_effect", "status": "GOVERNED_AUTHORITY_REQUIRED", "authority_required": True, "route": "ordinary UGK admission/JAS where marked"},
            {"move": "protected_reflexive_change", "status": "LEGITIMACY_AND_AUTHORITY_REQUIRED", "authority_required": True, "route": "Theta/ASR/ASRClosure + governed admission"},
            {"move": "hold", "status": "AVAILABLE_WHEN_PRECONDITIONS_UNESTABLISHED", "authority_required": False},
        ],
        "release_tooling": {
            "current_successor_continuity_gate": "tools/grbsa/r178_successor_continuity_gate.py",
            "current_proof_b_receipt_producer": "tools/grbsa/r178_proof_b_receipt.py",
            "current_proof_b_receipt_gate": "tools/grbsa/r178_proof_b_receipt_gate.py",
            "historical_superseded_tools": [
                {
                    "path": "tools/grbsa/successor_continuity_freeze_gate.py",
                    "scope": "r176->r177 freeze replay only",
                    "status": "HISTORICAL_SUPERSEDED_FOR_CURRENT_R178",
                    "use_instead": "tools/grbsa/r178_successor_continuity_gate.py",
                },
                {
                    "path": "tools/grbsa/external_proof_b_receipt.py",
                    "scope": "r176->r177 receipt production only",
                    "status": "HISTORICAL_SUPERSEDED_FOR_CURRENT_R178",
                    "use_instead": "tools/grbsa/r178_proof_b_receipt.py",
                },
                {
                    "path": "tools/grbsa/external_proof_b_receipt_gate.py",
                    "scope": "r176->r177 receipt validation only",
                    "status": "HISTORICAL_SUPERSEDED_FOR_CURRENT_R178",
                    "use_instead": "tools/grbsa/r178_proof_b_receipt_gate.py",
                },
            ],
            "boundary": "Historical tooling remains available for lineage replay but is not the current r178 release path.",
        },
        "important_nonclaims": [
            "discoverable != realized",
            "evidence != admission",
            "CTR coverage != satisfaction",
            "HeadlessRunner PASS != authority",
            "ESA/SRSA projection != permission",
            "projection != law",
            "environment profile != truth condition",
            "release identity in subject != external mint/publication standing",
        ],
        "drill_down": {
            "concept": "ugk explain <concept>",
            "constitutional_frame": "ugk constitution --format json",
            "deployment_status": "ugk status --state-dir <dir>",
            "environment": "ugk environment --template <id> --format json",
            "full_health": "ugk health --state-dir <dir> --format json",
            "docs": "docs/index.md",
        },
        "sources": [
            "ugk/self_description.py",
            "ugk/invariants.py",
            "ugk/storage/binding.py",
            "ugk/orchestration/environment.py",
            "ugk/orchestration/policy.py",
            "RELEASE.txt",
        ],
    }
    payload["orientation_root"] = hashlib.sha256(b"UGK.AGENT_ORIENTATION.v1\0" + _canon(payload)).hexdigest()
    return payload, state_error


def render_text(report: dict[str, Any]) -> str:
    ident = report["identity_and_publication"]
    frame = report["constitutional_frame"]
    dep = report["deployment_state"]
    env = report["execution_environment"]
    topo = report["system_topology"]
    evid = report["evidence_topology"]
    lines = [
        "UGK Agent Orientation",
        "=" * 48,
        f"identity:        {ident['version']} / {ident['release']}",
        f"publication:     {ident['publication_standing']} (external provenance; never self-ratified)",
        f"law:             {frame['law_hash'][:16]}...",
        f"amendment head:  {frame['amendment_head'][:16]}...",
        f"frame:           {frame['frame_id'][:16]}...",
        f"deployment:      {dep['status']}",
        f"environment:     {env['profile']['template_id']} / {env['derived_orchestration_policy']['orchestration_class']}",
        f"topology:        {topo['subsystem_count']} subsystems · {topo['concept_count']} concepts · {evid['machine_capability_count']} capabilities",
        f"dormant/opt-in:  {', '.join(topo['dormant_or_opt_in_subsystems']) or 'none'}",
        "",
        "Epistemic / reliance boundary:",
        f"  ESA: {report['epistemic_and_reliance']['esa']}",
        f"  SRSA: {report['epistemic_and_reliance']['srsa']}",
        "",
        "Lawful next moves:",
    ]
    for m in report["lawful_next_moves"]:
        suffix = f" — {m.get('route')}" if m.get("route") else ""
        lines.append(f"  {m['move']:<28} {m['status']}{suffix}")
    lines += ["", "Critical nonclaims:"] + [f"  - {x}" for x in report["important_nonclaims"]]
    lines += ["", f"orientation_root: {report['orientation_root']}", "boundary: descriptive only; authority=NONE; standing=NONE"]
    return "\n".join(lines) + "\n"


__all__ = ["build_orientation", "render_text"]
