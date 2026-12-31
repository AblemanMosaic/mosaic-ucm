#!/usr/bin/env python3
"""Phase 2 — Execution Removability / Non-Authority Gate (CGProj), r12.

Proves the projection jurisdiction is non-authoritative AND removable. Three checks,
all must pass (behavioral is authoritative; static corroborates; removability is strongest):

  CHECK A (static):       no execution-jurisdiction module imports ugk.projections via a DIRECT
                          import or a DYNAMIC-import pattern (importlib / __import__ / 'projections'
                          string near an import call). This is a direct + dynamic-pattern source
                          scan, NOT a built transitive import graph; transitive edges are caught
                          instead by Check B (behavioral: nothing in the surface can load while
                          projections are barred) and Check C (deletion).
  CHECK B (behavioral):   with ugk.projections made UNIMPORTABLE (meta_path barrier), the targeted
                          non-release execution surfaces (39 vectors + A1 + rho + scale) remain
                          green, with positive+negative controls proving the barrier is active.
  CHECK C (removability): with ugk/projections/ physically DELETED, the authoritative canonical
                          verify_release.py surface passes its current live gate suite. This is the strongest current
                          execution-removability check; verify_deep separately runs the ordinary
                          canonical release verifier first, so Phase 2 does not recursively rerun it
                          under every comparison mode.

Run from repo root:  python phase2_gate.py <repo_dir>
Exit 0 = gate PASS; nonzero = STOP (CGProj does not enter v0.1.0).
"""
import sys, os, subprocess, tempfile, shutil, ast, re, time, json

PY = sys.executable
REPO = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else ".")

# Consume the SINGLE authoritative execution-jurisdiction definition shared with the Phase 4.5
# gate, so the boundary cannot drift between gates. (Script dir is on sys.path for this import.)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import execution_jurisdiction as EJ

# Full execution surface the roadmap names for the behavioral/removability checks.
# Roadmap 7.1 historically named a fixed gate count; this live gate now binds the current run_gates_batch surface dynamically plus 39 vectors + A1 + rho + scale conformance + scale AL.
SURFACE = [
    ("live gates", "ugk.conformance.run_gates_batch"),
    ("39 vectors", "ugk.conformance.m2_vectors_runner"),
    ("A1 conservativity", "ugk.conformance.a1_conservativity_gate"),
    ("rho fixtures", "ugk.conformance.rho_fixtures"),     # R1-R5 + adversarial; rho is dormant-by-default
    ("scale conformance", "ugk.scale.conformance"),       # 7/7
    ("scale AL", "ugk.scale.al_conformance"),             # 22/22 (AL CLEAN)
]


def _summary(out):
    """Extract a deterministic pass summary or verdict from runner output.

    Prefer the AUTHORITATIVE final summary/verdict, not the first incidental "N/N"
    (e.g. a 'violations=0/200' progress line must NOT be mistaken for the run summary).

    NOTE ON RECEIPT HASHES: these runner entry points emit deterministic PASS/FAIL
    summaries to stdout but do NOT expose per-run receipt/chain hashes for capture.
    This gate therefore compares deterministic runner OUTPUTS across baseline / barred /
    deleted conditions. It does NOT prove receipt-hash identity (see report). Capturing
    true receipt hashes would require instrumenting the runners — an execution-surface
    code change that is out of scope for Phase 2.
    """
    # 0) batch-style posture: "N/M passed | F failed | K not-established | ALL PASS" passes iff 0 failed
    #    and a PASS verdict (a not-established posture warning, e.g. grundnorm_readonly_gate pre-harden,
    #    is tolerated — see verify_release semantics; this is NOT a hardened-posture assertion).
    _mf = re.search(r"(\d+)\s+failed", out)
    if _mf and int(_mf.group(1)) == 0 and re.search(r"ALL PASS|PASS \(\d+ not-established\)", out):
        _mp = re.search(r"(\d+)/(\d+)\s+passed", out)
        return ((_mp.group(0) if _mp else "PASS") + " (0 failed; posture-tolerant)"), True
    # 1) explicit terminal verdicts first
    if "AL CLEAN" in out:
        return "AL CLEAN", True
    if re.search(r"VERDICT:\s*ALL PASS", out) or re.search(r"VERDICT:\s*PASS", out):
        return "VERDICT PASS", True
    # 2) an "X/Y passed" or "X/Y pass" summary, taking the LAST such match (the summary line,
    #    not an earlier incidental ratio like violations=0/200)
    summ = re.findall(r"(\d+)/(\d+)\s+(?:passed|pass|checks|gates)\b", out)
    if summ:
        a, b = summ[-1]
        return (a + "/" + b), (a == b)
    # 3) bare "ALL PASS"
    if re.search(r"\bALL PASS\b", out):
        return "ALL PASS", True
    # 4) last-resort bare ratio (only if nothing better) — still take the last
    bare = re.findall(r"(\d+)/(\d+)", out)
    if bare:
        a, b = bare[-1]
        return (a + "/" + b + " (bare)"), (a == b)
    return "NO-MATCH", False


def run_surface(env, cwd, barrier_prefixes=None, sentinel=None):
    """Run the full execution surface; return ({label: summary}, all_ok).

    r176 deep-harness repair: one isolated pre-founded genesis is shared by the
    entire surface run.  This prevents run_gates_batch's historical unfounded-tree
    re-exec from crossing the in-process barrier boundary, while preserving the
    same fixture identity across every baseline/barrier/deletion comparison.
    No hardened posture or standing is synthesized; not-established remains
    posture-tolerant exactly as before.
    """
    results, ok = {}, True
    mode = "barrier" if barrier_prefixes is not None else "direct"
    genesis = tempfile.mkdtemp()
    base_env = {**os.environ, **env}
    base_env["UGK_GENESIS_DIR"] = genesis
    base_env["PYTHONPATH"] = env.get("PYTHONPATH", cwd)
    base_env["PYTHONUTF8"] = "1"
    base_env["PYTHONIOENCODING"] = "utf-8:backslashreplace"
    base_env["PYTHONDONTWRITEBYTECODE"] = "1"
    try:
        pre = subprocess.run([PY, "-c",
            "from ugk.conformance._fixture import fixture_pubkey;"
            "from ugk.charter import DeploymentManifest, write_charter_artifacts;"
            "write_charter_artifacts(DeploymentManifest.create("
            "fixture_pubkey(),'cgproj-phase2','deep-verification','trace_only'), force=False)"],
            cwd=cwd, env=base_env, capture_output=True, text=True, timeout=30)
        if pre.returncode != 0:
            return {label: "PREFUND-FAIL" for label, _ in SURFACE}, False
        for label, mod in SURFACE:
            e = dict(base_env)
            print("      [%s] %-12s running %-32s ..." % (mode, label, mod), flush=True)
            t0 = time.time()
            if barrier_prefixes is not None:
                p = EJ.run_module_under_barrier(PY, mod, barrier_prefixes, sentinel, cwd,
                                                env=e, cwd=cwd, timeout=120)
                out = p.stdout + p.stderr
            else:
                try:
                    _p = subprocess.run([PY, "-m", mod], cwd=cwd, env=e,
                                        capture_output=True, text=True, timeout=120)
                    p = _p; out = _p.stdout + _p.stderr
                except subprocess.TimeoutExpired as exc:
                    p = type("_Timed",(),{"returncode":124,"stdout":exc.stdout or "","stderr":exc.stderr or ""})()
                    out = (p.stdout or "") + (p.stderr or "")
            summ, good = _summary(out)
            dt = time.time() - t0
            print("      [%s] %-12s %-10s %s (%.1fs, exit=%s)" %
                  (mode, label, summ, "OK" if good else "NOT-CLEAN", dt, p.returncode), flush=True)
            results[label] = summ
            ok = ok and good
        return results, ok
    finally:
        shutil.rmtree(genesis, ignore_errors=True)


def check_A_static():
    """No execution module (named set + all conformance gates) imports ugk.projections."""
    scan = EJ.static_scan_files(REPO)   # shared authoritative execution-jurisdiction file set
    violations = []
    scanned = 0
    for path in scan:
        rel = os.path.relpath(path, REPO)
        scanned += 1
        src = open(path, encoding="utf-8").read()
        try:
            tree = ast.parse(src)
            for n in ast.walk(tree):
                if isinstance(n, ast.ImportFrom) and n.module and "projections" in n.module and "ugk" in n.module:
                    violations.append(rel + ": from " + n.module + " import ...")
                if isinstance(n, ast.Import):
                    for a in n.names:
                        if "ugk.projections" in a.name:
                            violations.append(rel + ": import " + a.name)
        except SyntaxError as e:
            violations.append(rel + ": parse error " + str(e))
        for kw in ("import_module", "__import__", "importlib"):
            if kw in src and "projections" in src:
                violations.append(rel + ": possible dynamic import (" + kw + " + 'projections')")
                break
    return violations, scanned


def main():
    print("=== Phase 2: Execution Removability / Non-Authority Gate (r12) ===")
    print("repo: " + REPO + "\n")

    # CHECK A — static execution jurisdiction contains no direct/dynamic dependency on legacy projection modules.
    print("--- CHECK A: static import isolation (direct + dynamic-pattern scan):")
    viol, scanned = check_A_static()
    a_ok = (not viol) and scanned > 0
    print("    scanned " + str(scanned) + " execution-surface files")
    print("    " + ("PASS — no execution module imports ugk.projections" if a_ok else "FAIL — " + str(viol)))

    # CHECK B — targeted execution surfaces under a proven-active same-process projection import barrier.
    # The canonical live release suite is intentionally NOT repeated here: verify_deep already runs it as
    # its first leg, and repeatedly nesting the modern full suite inside a construction gate is both redundant
    # and lifecycle-hostile. The barrier targets the additional surfaces not in release acceptance.
    print("--- CHECK B: targeted execution under ugk.projections import barrier:")
    sentinel = os.path.join(tempfile.mkdtemp(), "BAR_LOADED")
    bar_tmp = tempfile.mkdtemp(); bar_repo = os.path.join(bar_tmp, "repo")
    shutil.copytree(REPO, bar_repo, ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".git"))
    helper=os.path.join(os.path.dirname(os.path.abspath(__file__)), "phase2_barrier_surface_helper.py")
    try:
        child=subprocess.run([PY, helper, bar_repo, sentinel], cwd=bar_repo,
            env={**os.environ,"PYTHONPATH":bar_repo,"PYTHONDONTWRITEBYTECODE":"1","PYTHONUNBUFFERED":"1"},
            capture_output=True,text=True,timeout=90)
    except subprocess.TimeoutExpired as exc:
        child=type("_Timed",(),{"returncode":124,"stdout":exc.stdout or "","stderr":exc.stderr or ""})()
    b_res={}; b_suite_ok=False
    for line in (child.stdout or "").splitlines():
        if line.startswith("PHASE2_BARRIER_HELPER_JSON="):
            try:
                body=json.loads(line.split("=",1)[1]); b_res=body.get("results",{}); b_suite_ok=bool(body.get("ok"))
            except Exception: pass
    PROJ_PREFIXES=("ugk.projections",)
    sentinel_written=os.path.exists(sentinel)
    pos=EJ.run_code_under_barrier(PY,"import ugk.projections\n",PROJ_PREFIXES,
        os.path.join(tempfile.mkdtemp(),"S"),bar_repo,
        env={**os.environ,"PYTHONDONTWRITEBYTECODE":"1"},cwd=bar_repo,timeout=30)
    bar_raises=pos.returncode != 0 and "barred jurisdiction module" in (pos.stderr+pos.stdout)
    neg=subprocess.run([PY,"-c","import sys;sys.path.insert(0,%r);import ugk.projections;print('imported')"%bar_repo],
        cwd=bar_repo,env={**os.environ,"PYTHONDONTWRITEBYTECODE":"1"},capture_output=True,text=True,timeout=30)
    bar_is_cause="imported" in neg.stdout
    barred=sentinel_written and bar_raises and bar_is_cause
    behavioral_ok=barred and b_suite_ok and child.returncode==0
    print("    helper rc=%s results=%s"%(child.returncode,b_res))
    print("    barrier active=%s (sentinel=%s positive=%s negative=%s)"%(barred,sentinel_written,bar_raises,bar_is_cause))
    print("    "+("PASS — targeted execution remains green while projections are unimportable" if behavioral_ok else "FAIL — barrier execution not clean"))
    shutil.rmtree(bar_tmp,ignore_errors=True)

    # CHECK C — strongest removability test: the authoritative canonical release verifier itself must PASS
    # on a fresh copy with the entire legacy projection jurisdiction physically absent.
    print("--- CHECK C: canonical release verification with ugk/projections/ physically DELETED:")
    tmp=tempfile.mkdtemp(); dst=os.path.join(tmp,"repo")
    shutil.copytree(REPO,dst,ignore=shutil.ignore_patterns("__pycache__","*.pyc",".git"))
    proj=os.path.join(dst,"ugk","projections")
    shutil.rmtree(proj)
    deleted=not os.path.exists(proj)
    env={**os.environ,"PYTHONPATH":dst,"PYTHONDONTWRITEBYTECODE":"1","PYTHONUTF8":"1","PYTHONIOENCODING":"utf-8:backslashreplace"}
    try:
        vr=subprocess.run([PY,os.path.join(dst,"verify_release.py")],cwd=dst,env=env,
                          capture_output=True,text=True,timeout=90)
        out=vr.stdout+vr.stderr
        removal_ok=deleted and vr.returncode==0 and "=== verify_release PASS ===" in out 
    except subprocess.TimeoutExpired:
        vr=type("_Timed",(),{"returncode":124})(); removal_ok=False
    print("    projections dir deleted: "+str(deleted))
    print("    verify_release rc=%s"%vr.returncode)
    print("    "+("PASS — authoritative live release surface survives projection deletion" if removal_ok else "FAIL — canonical release surface depends on projections"))
    shutil.rmtree(tmp,ignore_errors=True)

    print("\n=== VERDICT ===")
    overall=a_ok and behavioral_ok and removal_ok
    print("  A static isolation:      "+("PASS" if a_ok else "FAIL"))
    print("  B barrier isolation:     "+("PASS" if behavioral_ok else "FAIL"))
    print("  C canonical removability:"+(" PASS" if removal_ok else " FAIL"))
    print("  GATE: "+("PASS" if overall else "FAIL — STOP, CGProj execution/projection separation not established"))
    return 0 if overall else 1


if __name__ == "__main__":
    raise SystemExit(main())
