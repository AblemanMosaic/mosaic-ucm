#!/usr/bin/env python3
"""r175 corrective release court: attacks the defects identified in independent r174 review."""
from __future__ import annotations
import hashlib, json, os, subprocess, sys, tempfile, shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
ENV=dict(os.environ,PYTHONDONTWRITEBYTECODE='1',PYTHONPATH=str(ROOT)+os.pathsep+os.environ.get('PYTHONPATH',''))
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def gate(name):
    m=__import__('ugk.conformance.'+name,fromlist=['run']); ok,detail=m.run(); return ok is True,detail

def main():
    failures=[]; checks={}
    for name in ['release_tree_admissibility_gate','live_doc_freshness_gate','mint_provenance_contract_gate']:
        ok,detail=gate(name); checks[name]={'pass':ok,'detail':detail};
        if not ok: failures.append(name)
    # Negative F1 attack: an unexpected --prefixed top-level entry must refuse.
    sys.path.insert(0,str(ROOT/'tools/release')); import release_tree_admissibility as rta
    td=Path(tempfile.mkdtemp(prefix='ugk-r175-tree-'))
    try:
        for name in json.loads((ROOT/'tools/release/release_tree_policy.json').read_text())['allowed_top_level']:
            src=ROOT/name; dst=td/name
            if src.is_dir(): dst.mkdir(parents=True,exist_ok=True)
            else: dst.write_bytes(b'x')
        (td/'--check').mkdir()
        ok,ff,_=rta.check_tree(td); checks['synthetic_stray_root_refused']={'pass':not ok,'failures':ff}
        if ok: failures.append('synthetic_stray_root_accepted')
    finally: shutil.rmtree(td,ignore_errors=True)
    # codex --check is read-only and no --check directory exists.
    proc=subprocess.run([sys.executable,str(ROOT/'codex_gen.py'),'--check'],cwd=ROOT,env=ENV,capture_output=True,text=True)
    ok=proc.returncode==0 and 'CODEX CHECK PASS' in proc.stdout and not (ROOT/'--check').exists()
    checks['codex_check_readonly']={'pass':ok,'returncode':proc.returncode}
    if not ok: failures.append('codex_check_not_readonly_or_failed')
    # Full Apache license.
    lic=(ROOT/'LICENSE').read_text(encoding='utf-8',errors='replace'); ok=len(lic)>10000 and 'TERMS AND CONDITIONS FOR USE, REPRODUCTION, AND DISTRIBUTION' in lic
    checks['full_apache_2_license']={'pass':ok,'bytes':len(lic.encode())}
    if not ok: failures.append('license_not_full_apache_2')
    # Turn-4 historical record verifies its incorporated evidence and explicitly denies retroactive embedding.
    rec=json.loads((ROOT/'construction/adversarial_grade/T4/T4-HISTORICAL-DISPOSITION.json').read_text())
    bad=[]
    for name,exp in rec.get('incorporated_artifact_sha256',{}).items():
        p=ROOT/'construction/adversarial_grade/T4'/name
        if not p.is_file() or sha(p)!=exp: bad.append(name)
    ok=not bad and rec.get('mint_refused') is True and 'does not claim' in rec.get('retroactivity_nonclaim','')
    checks['turn4_refusal_first_class']={'pass':ok,'bad_hashes':bad}
    if not ok: failures.append('turn4_historical_disposition_invalid')
    # Shim + roadmap corrections.
    stale=[]
    for p in [ROOT/'ugk/a1_verifier.py',ROOT/'ugk/authority_graph.py',ROOT/'ugk/authority_keys.py',ROOT/'ugk/authority_model.py',ROOT/'ugk/capabilities.py',ROOT/'ugk/capability_evidence.py']:
        if 'through v0.1.x' in p.read_text(): stale.append(str(p.relative_to(ROOT)))
    checks['shim_lifecycle']={'pass':not stale,'stale':stale};
    if stale: failures.append('stale_shim_lifecycle')
    ok='HISTORICAL / SUPERSEDED PROVENANCE' in (ROOT/'ROADMAP_G6.md').read_text()
    checks['roadmap_status']={'pass':ok};
    if not ok: failures.append('roadmap_not_marked_historical')
    # Smoke must clean state and not leave repo genesis.
    if shutil.which('bash'):
        before=(ROOT/'genesis').exists(); pr=subprocess.run(['bash',str(ROOT/'tests/cli_smoke.sh')],cwd=ROOT,env=ENV,capture_output=True,text=True)
        after=(ROOT/'genesis').exists(); ok=pr.returncode==0 and not after
        checks['cli_smoke_no_residue']={'pass':ok,'returncode':pr.returncode,'before_genesis':before,'after_genesis':after}
        if not ok: failures.append('cli_smoke_residue_or_failure')
    out={'schema':'ugk.r175.corrective-release-court.v1','pass':not failures,'failures':failures,'checks':checks,'claim':'CORRECTIVE_RELEASE_SURFACES_ESTABLISHED' if not failures else 'NOT_ESTABLISHED'}
    print(json.dumps(out,indent=2,sort_keys=True)); return 0 if not failures else 1
if __name__=='__main__': raise SystemExit(main())
