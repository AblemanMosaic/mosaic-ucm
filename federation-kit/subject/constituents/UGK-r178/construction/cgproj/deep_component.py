#!/usr/bin/env python3
"""Bounded semantic components for maintained CGProj deep verification.

These components expose conjuncts already present in the historical Phase 2, Phase 4.5,
and Phase 6 aggregate courts. They do not weaken predicates; they make independently
terminal evidence possible under COMP-S-01. Destructive checks operate only on temporary
copies. Exit 0 means the named conjunct passed.
"""
from __future__ import annotations
import ast, dataclasses, hashlib, importlib.util, json, os, re, shutil, subprocess, sys, tempfile
from pathlib import Path

PY=sys.executable
COMP=sys.argv[1] if len(sys.argv)>1 else ""
REPO=Path(sys.argv[2] if len(sys.argv)>2 else ".").resolve()
CGP=REPO/"construction"/"cgproj"
sys.path.insert(0,str(REPO)); sys.path.insert(0,str(CGP))


def env(root:Path, genesis:Path|None=None):
    e=dict(os.environ); e.update({"PYTHONPATH":str(root),"PYTHONDONTWRITEBYTECODE":"1","PYTHONUTF8":"1","PYTHONIOENCODING":"utf-8:backslashreplace","PYTHONHASHSEED":"0"})
    if genesis is not None: e["UGK_GENESIS_DIR"]=str(genesis); e["UGK_STATE_DIR"]=str(genesis)
    return e

def run(cmd,cwd:Path,timeout=120,e=None):
    try: return subprocess.run(cmd,cwd=cwd,env=e or env(cwd),capture_output=True,text=True,timeout=timeout)
    except subprocess.TimeoutExpired as x:
        return subprocess.CompletedProcess(cmd,124,x.stdout or "",x.stderr or "")

def ok(name, cond, detail=""):
    print(("PASS" if cond else "FAIL")+": "+name+(" — "+detail if detail else ""))
    raise SystemExit(0 if cond else 1)

def temp_copy(*,delete_projections=False):
    td=tempfile.TemporaryDirectory(prefix="ugk-deep-component-"); dst=Path(td.name)/"repo"
    shutil.copytree(REPO,dst,ignore=shutil.ignore_patterns("__pycache__","*.pyc",".git",".ugk-deep"))
    if delete_projections: shutil.rmtree(dst/"ugk"/"projections")
    return td,dst

def canonical_deleted():
    td,dst=temp_copy(delete_projections=True)
    try:
        p=run([PY,str(dst/"verify_release.py")],dst,180,env(dst)); out=(p.stdout or "")+(p.stderr or "")
        m=re.search(r"(\d+)/(\d+)\s+passed",out)
        return p.returncode==0 and "=== verify_release PASS ===" in out and "0 failed" in out, (m.group(0) if m else "no-count")+f" posture-tolerant exit={p.returncode}"
    finally: td.cleanup()

def deleted_vectors():
    td,dst=temp_copy(delete_projections=True)
    try:
        p=run([PY,"-m","ugk.conformance.m2_vectors_runner"],dst,120,env(dst)); out=(p.stdout or "")+(p.stderr or "")
        return p.returncode==0 and bool(re.search(r"39\s*/\s*39",out)), "39/39" if re.search(r"39\s*/\s*39",out) else f"exit={p.returncode}"
    finally: td.cleanup()

def phase2_static():
    import execution_jurisdiction as EJ
    violations=[]; scanned=0
    for path in EJ.static_scan_files(str(REPO)):
        scanned+=1; rel=os.path.relpath(path,REPO); src=Path(path).read_text(encoding="utf-8")
        try:
            tree=ast.parse(src)
            for n in ast.walk(tree):
                if isinstance(n,ast.ImportFrom) and n.module and "projections" in n.module and "ugk" in n.module: violations.append(rel+": from "+n.module)
                if isinstance(n,ast.Import):
                    for a in n.names:
                        if "ugk.projections" in a.name: violations.append(rel+": import "+a.name)
        except SyntaxError as x: violations.append(rel+": parse "+str(x))
        for kw in ("import_module","__import__","importlib"):
            if kw in src and "projections" in src: violations.append(rel+": dynamic-pattern"); break
    return not violations and scanned>0, f"scanned={scanned} violations={violations[:3]}"

def phase2_barrier(module:str, expected:str):
    import execution_jurisdiction as EJ
    with tempfile.TemporaryDirectory(prefix="ugk-cgp-genesis-") as gd:
        g=Path(gd); e=env(REPO,g)
        pre=run([PY,"-c","from ugk.conformance._fixture import fixture_pubkey;from ugk.charter import DeploymentManifest,write_charter_artifacts;write_charter_artifacts(DeploymentManifest.create(fixture_pubkey(),'cgproj-component','deep-verification','trace_only'),force=False)"],REPO,30,e)
        if pre.returncode: return False,"prefund failed"
        sent=str(g/"BARRIER_LOADED")
        p=EJ.run_module_under_barrier(PY,module,EJ.PROJECTION_MODULE_PREFIXES if hasattr(EJ,"PROJECTION_MODULE_PREFIXES") else ("ugk.projections",),sent,str(REPO),env=e,cwd=str(REPO),timeout=120)
        # Historical Phase2 uses its local projection prefixes; recover if helper constant absent.
        out=(p.stdout or "")+(p.stderr or "")
        if p.returncode!=0: return False,f"exit={p.returncode} {out[-180:]}"
        return expected in out, expected if expected in out else out[-180:]

def phase2_barrier_exact(module:str, marker_re:str):
    # Use the historical Phase2 barrier definition exactly by importing the script module.
    import execution_jurisdiction as EJ
    with tempfile.TemporaryDirectory(prefix="ugk-cgp-genesis-") as gd:
        g=Path(gd); e=env(REPO,g)
        pre=run([PY,"-c","from ugk.conformance._fixture import fixture_pubkey;from ugk.charter import DeploymentManifest,write_charter_artifacts;write_charter_artifacts(DeploymentManifest.create(fixture_pubkey(),'cgproj-component','deep-verification','trace_only'),force=False)"],REPO,30,e)
        if pre.returncode: return False,"prefund failed"
        sent=str(g/"PROJECTION_BARRIER")
        p=EJ.run_module_under_barrier(PY,module,("ugk.projections",),sent,str(REPO),env=e,cwd=str(REPO),timeout=120)
        out=(p.stdout or "")+(p.stderr or "")
        return p.returncode==0 and re.search(marker_re,out,re.I|re.S) is not None, f"exit={p.returncode} marker={bool(re.search(marker_re,out,re.I|re.S))}"

def p45_metadata():
    from ugk.projections import generate as G, render as RND, hash as H, patterns as P
    def read(n): return (REPO/"ugk"/"projections"/"generated"/n).read_bytes()
    base_match=all(read(n)==G.generate_artifact(n).encode() for n in G.ARTIFACTS)
    orig=P.PATTERNS; m1="ZZMARKER_ONE_7f3a"; mut=list(orig); mut[0]=dataclasses.replace(mut[0],title=mut[0].title+" "+m1)
    base=RND.render_patterns(); one=RND.render_patterns(patterns=tuple(mut))
    a1=one!=base and m1 in one and m1 not in base
    ma,mb="ZZMARK_ALPHA_11aa","ZZMARK_BETA_22bb"; A=list(orig);B=list(orig);A[0]=dataclasses.replace(A[0],title=A[0].title+" "+ma);B[0]=dataclasses.replace(B[0],title=B[0].title+" "+mb)
    oa=RND.render_patterns(patterns=tuple(A)); ob=RND.render_patterns(patterns=tuple(B)); a2=oa!=ob and ma in oa and mb not in oa and mb in ob and ma not in ob
    a3=H.content_hash()!=H.content_hash(patterns=tuple(mut))
    return base_match and a1 and a2 and a3,f"baseline={base_match} A1={a1} A2={a2} A3={a3}"

def p45_barrier():
    import execution_jurisdiction as EJ
    from ugk.projections import generate as G
    sent=str(Path(tempfile.mkdtemp())/"BAR")
    code="from ugk.projections import generate as G\nimport json\nprint(json.dumps({n:G.generate_artifact(n) for n in G.ARTIFACTS}))\n"
    p=EJ.run_code_under_barrier(PY,code,EJ.EXECUTION_MODULE_PREFIXES,sent,str(REPO),env=dict(os.environ),cwd=str(REPO))
    pos=EJ.run_code_under_barrier(PY,"import ugk.kernel\n",EJ.EXECUTION_MODULE_PREFIXES,str(Path(tempfile.mkdtemp())/"S"),str(REPO),env=dict(os.environ),cwd=str(REPO))
    neg=run([PY,"-c",f"import sys;sys.path.insert(0,{str(REPO)!r});import ugk.kernel;print('ok')"],REPO,30,dict(os.environ))
    good=False
    if p.returncode==0:
        try: good=json.loads(p.stdout)=={n:G.generate_artifact(n) for n in G.ARTIFACTS}
        except Exception: pass
    active=Path(sent).exists() and pos.returncode!=0 and "barred jurisdiction module" in ((pos.stderr or "")+(pos.stdout or "")) and "ok" in (neg.stdout or "")
    return active and good,f"barrier_active={active} identical={good}"

def p45_deleted_execution():
    import execution_jurisdiction as EJ
    from ugk.projections import generate as G
    td,dst=temp_copy()
    try:
        removed=0
        for rel in EJ.EXECUTION_MODULE_FILES:
            p=dst/rel
            if p.exists(): p.unlink(); removed+=1
        for d in (dst/"ugk"/"conformance",dst/"ugk"/"scale"):
            if d.is_dir(): shutil.rmtree(d); removed+=1
        code=f"import sys;sys.path.insert(0,{str(dst)!r});from ugk.projections import generate as G;import json;print(json.dumps({{n:G.generate_artifact(n) for n in G.ARTIFACTS}}))"
        p=run([PY,"-c",code],dst,60,env(dst)); good=False
        if p.returncode==0:
            try: good=json.loads(p.stdout)=={n:G.generate_artifact(n) for n in G.ARTIFACTS}
            except Exception: pass
        return good and removed>0,f"removed={removed} identical={good}"
    finally: td.cleanup()

def p45_static():
    bad=[]
    for fn in ("render.py","hash.py","generate.py"):
        src=(REPO/"ugk"/"projections"/fn).read_text()
        for n in ast.walk(ast.parse(src)):
            ms=[a.name for a in n.names] if isinstance(n,ast.Import) else ([n.module] if isinstance(n,ast.ImportFrom) and n.module else [])
            for m in ms:
                if m.startswith("ugk") and not m.startswith("ugk.projections"): bad.append((fn,m))
    return not bad,str(bad) if bad else "clean"

def phase6_cmd(kind):
    e=env(REPO,Path(tempfile.mkdtemp(prefix="ugk-p6-genesis-")))
    if kind=="m2": cmd=[PY,"-m","ugk.conformance.m2_vectors_runner"]; rx=r"39\s*/\s*39"
    elif kind=="a1": cmd=[PY,"-c","from ugk.conformance import a1_conservativity_gate as g;r=g.run_gate();print('A1',bool(r.passed),len(r.checks))"]; rx=r"A1 True 7"
    elif kind=="rho": cmd=[PY,"-c","from ugk.conformance import rho_fixtures as g;r=g.run_fixtures();print('RHO',all(v for (_,v,*_) in r),len(r))"]; rx=r"RHO True"
    elif kind=="scale": cmd=[PY,"-m","ugk.scale.conformance"]; rx=r"7\s*/\s*7"
    elif kind=="scale-al": cmd=[PY,"-m","ugk.scale.al_conformance"]; rx=r"AL CLEAN|22\s*/\s*22"
    else: raise KeyError(kind)
    p=run(cmd,REPO,120,e); out=(p.stdout or "")+(p.stderr or "")
    return p.returncode==0 and bool(re.search(rx,out)), f"exit={p.returncode} marker={bool(re.search(rx,out))}"

def phase6_prior():
    names=["phase1_structural_validity_gate.py","phase2_execution_removability_gate.py","phase3_determinism_gate.py","phase4_fidelity_gate.py","phase4_5_jurisdiction_gate.py","phase5a_docs_integration_gate.py","phase5b_explain_gate.py"]
    missing=[n for n in names if not (CGP/n).is_file()]; return not missing,"7/7 present" if not missing else repr(missing)

def phase6_canonical():
    td,dst=temp_copy()
    try:
        p=run([PY,str(dst/"verify_release.py")],dst,180,env(dst)); out=(p.stdout or "")+(p.stderr or ""); m=re.search(r"(\d+)/(\d+)\s+passed",out)
        return p.returncode==0 and "=== verify_release PASS ===" in out and bool(m) and m.group(1)==m.group(2),(m.group(0) if m else "no-count")+f" exit={p.returncode}"
    finally: td.cleanup()

def phase6_law():
    law=hashlib.sha256((REPO/"ugk"/"invariants.py").read_bytes()).hexdigest(); ledger=json.loads((REPO/"ugk"/"amendment_ledger.json").read_text())
    expected=ledger[-1].get("successor_law_hash")
    return law==expected,f"law={law[:12]} expected={str(expected)[:12]}"

def phase6_hygiene():
    junk=[]
    for p in REPO.rglob("*"):
        if "__pycache__" in p.parts or p.name==".pytest_cache" or p.name.endswith(".egg-info") or p.suffix==".pyc": junk.append(p.relative_to(REPO).as_posix())
    return not junk,"clean" if not junk else repr(junk[:8])

handlers={
 "phase2.static":phase2_static,
 "phase2.barrier.m2":lambda:phase2_barrier_exact("ugk.conformance.m2_vectors_runner",r"39\s*/\s*39"),
 "phase2.barrier.a1":lambda:phase2_barrier_exact("ugk.conformance.a1_conservativity_gate",r"PASS|7\s*/\s*7"),
 "phase2.barrier.rho":lambda:phase2_barrier_exact("ugk.conformance.rho_fixtures",r"PASS|ALL"),
 "phase2.barrier.scale":lambda:phase2_barrier_exact("ugk.scale.conformance",r"7\s*/\s*7"),
 "phase2.barrier.scale-al":lambda:phase2_barrier_exact("ugk.scale.al_conformance",r"AL CLEAN|22\s*/\s*22"),
 "phase2.deleted-canonical":canonical_deleted,
 "phase45.deleted-canonical":canonical_deleted,
 "phase45.deleted-vectors":deleted_vectors,
 "phase45.metadata":p45_metadata,
 "phase45.execution-barrier":p45_barrier,
 "phase45.execution-deleted":p45_deleted_execution,
 "phase45.static":p45_static,
 "phase6.prior-sources":phase6_prior,
 "phase6.canonical":phase6_canonical,
 "phase6.m2":lambda:phase6_cmd("m2"),
 "phase6.a1":lambda:phase6_cmd("a1"),
 "phase6.rho":lambda:phase6_cmd("rho"),
 "phase6.scale":lambda:phase6_cmd("scale"),
 "phase6.scale-al":lambda:phase6_cmd("scale-al"),
 "phase6.law":phase6_law,
 "phase6.hygiene":phase6_hygiene,
}
if COMP not in handlers:
    print("unknown component",COMP,file=sys.stderr); raise SystemExit(2)
good,detail=handlers[COMP](); ok(COMP,good,detail)
