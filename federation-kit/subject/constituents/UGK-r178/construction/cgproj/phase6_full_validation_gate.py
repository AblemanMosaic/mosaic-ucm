#!/usr/bin/env python3
"""Phase 6 — Final Deep Validation Leaf (CGProj), r176-h1.

MAINTAINED DEEP-SURFACE GATE.  This gate is a *leaf* of ``verify_deep.sh``;
it is deliberately not a second aggregate orchestrator.

Historical Phase 6 recursively re-ran P1..P5b and repeatedly invoked the full
conformance surface.  After the release surface grew and r175 added closed-world
hygiene, that duplicated lifecycle became both expensive and semantically
misaligned with the canonical release posture.  r176-h1 keeps the original
validation intent without recursion:

  A. all prior CGProj phase gate sources exist (aggregate ownership stays in
     ``verify_deep.sh``);
  B. one isolated canonical ``verify_release.py`` run passes the current live
     release surface;
  C. current M2/A1/rho/scale execution checks pass;
  D. active law hash is the r176 JAS law hash;
  E. the candidate tree is hygienic without this verifier mutating it;
  F. optional r9 reconciliation remains explicitly corpus-dependent;
  G. the aggregate has an anti-vacuity negative-control mode.

Projection removability and jurisdiction are *not* duplicated here: Phase 2
proves canonical release success with ``ugk/projections/`` physically deleted,
and Phases 4.5/5b prove their more specific jurisdiction/explain properties.
``verify_deep.sh`` runs those gates independently on isolated tree copies.

Usage:
  python phase6_full_validation_gate.py <repo_dir> [--r9 <r9_clean_tgz>] [--self-fail-demo]
Exit 0 = PASS; nonzero = FAIL.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile

PY = sys.executable
ARGV = sys.argv[1:]
SELF_FAIL = "--self-fail-demo" in ARGV
ARGV = [a for a in ARGV if a != "--self-fail-demo"]
REPO = os.path.abspath(ARGV[0] if ARGV else ".")
R9 = None
if "--r9" in ARGV:
    i = ARGV.index("--r9")
    if i + 1 >= len(ARGV):
        raise SystemExit("--r9 requires an archive path")
    R9 = os.path.abspath(ARGV[i + 1])

results: list[tuple[str, bool]] = []
not_established: list[tuple[str, str]] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    results.append((name, bool(ok)))
    print("  " + ("PASS" if ok else "FAIL") + "  " + name + (" — " + detail if detail else ""))


def skip(name: str, detail: str = "") -> None:
    not_established.append((name, detail))
    print("  N/E   " + name + (" — " + detail if detail else "") + " [not-established]")


def clean_env(root: str, genesis: str | None = None) -> dict[str, str]:
    e = dict(os.environ)
    e.update({
        "PYTHONPATH": root,
        "PYTHONDONTWRITEBYTECODE": "1",
        "PYTHONUTF8": "1",
        "PYTHONIOENCODING": "utf-8:backslashreplace",
    })
    if genesis:
        e["UGK_GENESIS_DIR"] = genesis
    return e


def run(cmd: list[str], *, cwd: str, env: dict[str, str], timeout: int = 180) -> subprocess.CompletedProcess[str]:
    try:
        return subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired as exc:
        return subprocess.CompletedProcess(cmd, 124, exc.stdout or "", exc.stderr or "")


print("=== Phase 6: Final Deep Validation Leaf (current constitutional successor) ===")
print("repo: " + REPO + "\n")

# ---------------------------------------------------------------------------
# A. Prior phase sources are present.  Their execution is owned by verify_deep.
# ---------------------------------------------------------------------------
phase_sources = [
    "phase1_structural_validity_gate.py",
    "phase2_execution_removability_gate.py",
    "phase3_determinism_gate.py",
    "phase4_fidelity_gate.py",
    "phase4_5_jurisdiction_gate.py",
    "phase5a_docs_integration_gate.py",
    "phase5b_explain_gate.py",
]
missing = [p for p in phase_sources if not os.path.isfile(os.path.join(REPO, "construction", "cgproj", p))]
check("prior CGProj phase gate sources present (execution owned by verify_deep)", not missing,
      "7/7 present" if not missing else "missing=" + repr(missing))

# ---------------------------------------------------------------------------
# B. One canonical release verification on an isolated copy.
# ---------------------------------------------------------------------------
with tempfile.TemporaryDirectory() as td:
    dst = os.path.join(td, "repo")
    shutil.copytree(REPO, dst, ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".git"))
    p = run([PY, os.path.join(dst, "verify_release.py")], cwd=dst, env=clean_env(dst), timeout=180)
    out = (p.stdout or "") + (p.stderr or "")
    m = re.search(r"(\d+)/(\d+)\s+passed", out)
    canonical_ok = p.returncode == 0 and "=== verify_release PASS ===" in out and bool(m) and m.group(1) == m.group(2)
    check("canonical release verification on isolated copy", canonical_ok,
          (m.group(0) if m else "no pass count") + " exit=" + str(p.returncode))

# ---------------------------------------------------------------------------
# C. Current execution/conservativity leaves.
# ---------------------------------------------------------------------------
with tempfile.TemporaryDirectory() as genesis:
    env = clean_env(REPO, genesis)

    v = run([PY, "-m", "ugk.conformance.m2_vectors_runner"], cwd=REPO, env=env)
    vo = (v.stdout or "") + (v.stderr or "")
    vm = re.search(r"39\s*/\s*39", vo)
    check("M2 vectors 39/39", v.returncode == 0 and bool(vm), "39/39" if vm else "missing count")

    a = run([PY, "-c",
             "from ugk.conformance import a1_conservativity_gate as g; r=g.run_gate(); "
             "print('A1', bool(r.passed), len(r.checks))"], cwd=REPO, env=env)
    check("A1 conservativity 7/7", a.returncode == 0 and "A1 True 7" in (a.stdout or ""),
          (a.stdout or "").strip()[:80])

    rfx = run([PY, "-c",
               "from ugk.conformance import rho_fixtures as g; r=g.run_fixtures(); "
               "print('RHO', all(v for (_,v,*_) in r), len(r))"], cwd=REPO, env=env)
    check("rho fixtures ALL PASS", rfx.returncode == 0 and "RHO True" in (rfx.stdout or ""),
          (rfx.stdout or "").strip()[:80])

    sc = run([PY, "-m", "ugk.scale.conformance"], cwd=REPO, env=env)
    sco = (sc.stdout or "") + (sc.stderr or "")
    check("scale conformance 7/7", sc.returncode == 0 and bool(re.search(r"7\s*/\s*7", sco)),
          "7/7" if re.search(r"7\s*/\s*7", sco) else "missing count")

    al = run([PY, "-m", "ugk.scale.al_conformance"], cwd=REPO, env=env)
    alo = (al.stdout or "") + (al.stderr or "")
    check("scale AL 22/22", al.returncode == 0 and ("AL CLEAN" in alo or bool(re.search(r"22\s*/\s*22", alo))),
          "AL CLEAN/22/22" if ("AL CLEAN" in alo or re.search(r"22\s*/\s*22", alo)) else "missing verdict")

# ---------------------------------------------------------------------------
# D. Active law identity.
# ---------------------------------------------------------------------------
ledger = json.load(open(os.path.join(REPO, "ugk", "amendment_ledger.json"), encoding="utf-8"))
LAW_EXPECTED = ledger[-1].get("successor_law_hash")
law = hashlib.sha256(open(os.path.join(REPO, "ugk", "invariants.py"), "rb").read()).hexdigest()
check("law_hash == current amendment-ledger head", law == LAW_EXPECTED, law)

# ---------------------------------------------------------------------------
# E. Hygiene is observational: this gate does not delete/repair its subject.
# ---------------------------------------------------------------------------
junk: list[str] = []
for dp, dns, fs in os.walk(REPO):
    rel_dp = os.path.relpath(dp, REPO)
    if os.path.basename(dp) == "__pycache__":
        junk.append(rel_dp)
    if os.path.basename(dp).endswith(".egg-info") or os.path.basename(dp) == ".pytest_cache":
        junk.append(rel_dp)
    for f in fs:
        if f.endswith(".pyc"):
            junk.append(os.path.relpath(os.path.join(dp, f), REPO))
check("hygiene: verifier subject contains no cache/build artifacts", not junk,
      "clean" if not junk else "junk=" + repr(junk[:12]))

# ---------------------------------------------------------------------------
# F. Optional historical r9 reconciliation remains corpus-dependent.
# ---------------------------------------------------------------------------
if R9 and os.path.exists(R9):
    with tempfile.TemporaryDirectory() as r9root:
        with tarfile.open(R9) as t:
            t.extractall(r9root)
        # The old reconciliation is retained only as a conservative shape check.
        # Locate a single extracted repository root when the archive wraps one directory.
        entries = [os.path.join(r9root, p) for p in os.listdir(r9root)]
        roots = [p for p in entries if os.path.isdir(p)]
        base = roots[0] if len(roots) == 1 and not os.path.isfile(os.path.join(r9root, "README.md")) else r9root

        def tree_files(root: str) -> dict[str, str]:
            out: dict[str, str] = {}
            for dp, _, fs in os.walk(root):
                if "__pycache__" in dp:
                    continue
                for f in fs:
                    if f.endswith(".pyc"):
                        continue
                    path = os.path.join(dp, f)
                    out[os.path.relpath(path, root)] = hashlib.sha256(open(path, "rb").read()).hexdigest()
            return out

        old = tree_files(base); cur = tree_files(REPO)
        removed = sorted(set(old) - set(cur))
        check("historical r9 reconciliation: no predecessor files removed", not removed,
              "removed=0" if not removed else "removed=" + repr(removed[:12]))
else:
    skip("historical r9 reconciliation", "external r9 corpus not supplied; no current-release standing depends on this leg")

# ---------------------------------------------------------------------------
# G. Anti-vacuity negative control.
# ---------------------------------------------------------------------------
if SELF_FAIL:
    check("(self-fail demo) injected component failure", False, "intentional")

ok = all(v for _, v in results)
print("\n  components checked: %d  |  not-established (corpus-dependent): %d" % (len(results), len(not_established)))
print("  PHASE 6 FULL VALIDATION GATE: " + ("PASS" if ok else "FAIL") +
      (" (%d not-established)" % len(not_established) if not_established else ""))
assert ok == all(v for _, v in results)
sys.exit(0 if ok else 1)
