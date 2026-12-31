"""Reference serial subprocess provider for governed work plans.

This is a provider, not authority.  It executes eligible leaves, persists evidence after each
attempt, and may be replaced later (including by a separately admitted ``ugk.scale`` provider)
without changing the work-plan or pure-bundle semantics.
"""
from __future__ import annotations
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from typing import Callable
from .environment import EnvironmentProfile
from .policy import OrchestrationPolicy
from .work import (
    GovernedWorkPlan, LeafEvidence, VerificationBundle, SemanticDisposition, verify_bundle,
)

PROVIDER_ID = "serial-subprocess-v1"


def _sha_text(s: str) -> str:
    return hashlib.sha256(s.encode("utf-8", errors="replace")).hexdigest()


def _write_json(path: Path, value: dict) -> None:
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def run_serial(
    plan: GovernedWorkPlan,
    *,
    repo: Path,
    profile: EnvironmentProfile,
    policy: OrchestrationPolicy,
    evidence_dir: Path,
    resume_bundle: VerificationBundle | None = None,
    stop_after_attempts: int | None = None,
    timeout_for_leaf: Callable[[str, int], int] | None = None,
) -> VerificationBundle:
    if policy.max_concurrency != 1:
        raise ValueError("serial provider requires max_concurrency == 1")
    if policy.allow_nested_aggregation:
        raise ValueError("COMP-S-01 provider cannot enable nested aggregation")
    evidence_dir.mkdir(parents=True, exist_ok=True)
    logs = evidence_dir / "logs"; logs.mkdir(exist_ok=True)
    current: dict[str, LeafEvidence] = {}
    if resume_bundle is not None:
        pre = verify_bundle(plan, resume_bundle)
        # Structural refusal is never auto-repaired by resume.
        if pre.invalid:
            raise ValueError("resume bundle refused: " + ",".join(pre.invalid))
        for ev in resume_bundle.leaves:
            if ev.terminal:
                current[ev.leaf_id] = ev

    leaf_map = plan.leaf_map()
    attempts = 0
    base_env = dict(os.environ)
    base_env.update({
        "PYTHONDONTWRITEBYTECODE":"1", "PYTHONUTF8":"1", "PYTHONIOENCODING":"utf-8:backslashreplace",
        "PYTHONHASHSEED":"0", "PYTHONPATH":str(repo) + os.pathsep + base_env.get("PYTHONPATH", ""),
    })

    def persist() -> VerificationBundle:
        b = VerificationBundle(plan.plan_root, plan.subject_root, tuple(current.values()))
        _write_json(evidence_dir / "bundle.json", b.as_dict())
        v = verify_bundle(plan, b)
        _write_json(evidence_dir / "verdict.json", v.as_dict())
        checkpoint = {
            "schema":"ugk.orchestration.checkpoint.v1",
            "plan_root":plan.plan_root,
            "subject_root":plan.subject_root,
            "source_environment_profile_root":profile.profile_root,
            "source_orchestration_policy_root":policy.policy_root,
            "completed_terminal":list(v.completed_terminal),
            "remaining_frontier":list(v.remaining_frontier),
            "semantic_effect":"NONE",
            "authority_effect":"NONE",
            "standing_effect":"NONE",
        }
        from .canonical import commitment
        checkpoint["checkpoint_root"] = commitment("UGK.ORCHESTRATION_CHECKPOINT.v1", checkpoint)
        _write_json(evidence_dir / "checkpoint.json", checkpoint)
        return b

    persist()
    while True:
        progressed = False
        for leaf in sorted(plan.leaves, key=lambda x:x.leaf_id):
            if leaf.leaf_id in current and current[leaf.leaf_id].terminal:
                continue
            deps = [current.get(d) for d in leaf.dependencies]
            if any(x is None or x.disposition != SemanticDisposition.PASS for x in deps):
                continue
            effective_stop = stop_after_attempts if stop_after_attempts is not None else policy.max_leaf_attempts_per_invocation
            if effective_stop is not None and attempts >= effective_stop:
                return persist()
            if policy.checkpoint_before_leaf_attempt:
                persist()
            attempts += 1; progressed = True
            timeout = policy.default_leaf_timeout_seconds
            if timeout_for_leaf is not None:
                timeout = int(timeout_for_leaf(leaf.leaf_id, timeout))
            run_repo = repo
            td = None
            try:
                if leaf.isolated_repo_copy or policy.isolate_leaf_subject:
                    td = tempfile.TemporaryDirectory(prefix="ugk-leaf-")
                    run_repo = Path(td.name) / "repo"
                    shutil.copytree(repo, run_repo, ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".git", ".ugk-deep"))
                argv = [
                    (sys.executable if a == "{python}" else str(run_repo) if a == "{repo}" else a.replace("{repo}", str(run_repo)))
                    for a in leaf.argv
                ]
                env = dict(base_env); env["PYTHONPATH"] = str(run_repo) + os.pathsep + env.get("PYTHONPATH", "")
                try:
                    p = subprocess.run(argv, cwd=run_repo, env=env, capture_output=True, text=True, timeout=timeout)
                    out, err, rc = p.stdout or "", p.stderr or "", int(p.returncode)
                    if rc == 0:
                        combined = out + "\n" + err
                        if any(m in combined for m in leaf.not_established_markers):
                            disp = SemanticDisposition.NOT_ESTABLISHED
                        else:
                            disp = SemanticDisposition.PASS
                    else:
                        disp = SemanticDisposition.FAIL
                except subprocess.TimeoutExpired as e:
                    out = e.stdout.decode() if isinstance(e.stdout, bytes) else (e.stdout or "")
                    err = e.stderr.decode() if isinstance(e.stderr, bytes) else (e.stderr or "")
                    rc = None; disp = SemanticDisposition.HOLD_RESOURCE_ENVELOPE
                (logs / f"{leaf.leaf_id}.stdout.log").write_text(out, encoding="utf-8", errors="replace")
                (logs / f"{leaf.leaf_id}.stderr.log").write_text(err, encoding="utf-8", errors="replace")
                dep_roots = tuple(sorted((d, current[d].evidence_root) for d in leaf.dependencies))
                current[leaf.leaf_id] = LeafEvidence(
                    leaf_id=leaf.leaf_id, leaf_root=leaf.leaf_root, plan_root=plan.plan_root,
                    subject_root=plan.subject_root, disposition=disp, exit_code=rc,
                    stdout_sha256=_sha_text(out), stderr_sha256=_sha_text(err),
                    environment_profile_root=profile.profile_root, orchestration_policy_root=policy.policy_root,
                    provider_id=PROVIDER_ID, dependency_evidence_roots=dep_roots,
                )
                persist()
                # A HOLD remains resumable and must not be spun indefinitely in one resource envelope.
                if disp == SemanticDisposition.HOLD_RESOURCE_ENVELOPE:
                    return persist()
            finally:
                if td is not None: td.cleanup()
        if not progressed:
            return persist()
