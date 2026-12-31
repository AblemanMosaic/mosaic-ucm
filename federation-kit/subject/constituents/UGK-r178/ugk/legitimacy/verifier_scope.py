"""Subject-bound predecessor verifier replay protocol (TC-F2/TC-F3 hardening)."""
from __future__ import annotations
import hashlib, os, subprocess, sys
from pathlib import Path

def file_inventory(root: Path, excluded=()) -> dict[str,str]:
    ex=set(excluded); out={}
    for p in sorted(root.rglob('*')):
        if not p.is_file(): continue
        rel=p.relative_to(root).as_posix()
        if rel in ex or '__pycache__' in p.parts or p.suffix=='.pyc': continue
        out[rel]=hashlib.sha256(p.read_bytes()).hexdigest()
    return out

def adjudicate_subject(expected: dict[str,str], observed_root: str|Path):
    obs=file_inventory(Path(observed_root))
    missing=sorted(set(expected)-set(obs)); changed=sorted(k for k in expected.keys() & obs.keys() if expected[k]!=obs[k]); extra=sorted(set(obs)-set(expected))
    if missing or changed:
        return {"disposition":"VERIFIER_SUBJECT_BYTES_MISMATCH_REFUSED","missing":missing,"changed":changed,"extra":extra,"standing_effect":"NONE"}
    if extra:
        return {"disposition":"VERIFIER_SUBJECT_SCOPE_REFUSED","missing":[],"changed":[],"extra":extra,"standing_effect":"NONE"}
    return {"disposition":"SUBJECT_MATCH","missing":[],"changed":[],"extra":[],"standing_effect":"NONE"}

def run_no_bytecode(command:list[str], cwd:str|Path):
    env=dict(os.environ); env['PYTHONDONTWRITEBYTECODE']='1'; env['PYTHONHASHSEED']='0'
    cmd=list(command)
    if cmd and Path(cmd[0]).name.startswith('python') and '-B' not in cmd[1:]: cmd.insert(1,'-B')
    return subprocess.run(cmd,cwd=str(cwd),env=env,capture_output=True,text=True)
