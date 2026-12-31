from __future__ import annotations
import hashlib, json, tempfile, zipfile, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]

def canonical_bytes(obj): return json.dumps(obj,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode('utf-8')
def sha_bytes(data): return hashlib.sha256(data).hexdigest()
def load_json(rel): return json.loads((ROOT/rel).read_text(encoding='utf-8'))

def extract_src12():
    zpath=ROOT/'upstream/SRC12_CANDIDATE.zip'
    td=tempfile.TemporaryDirectory(prefix='src34-src12-')
    with zipfile.ZipFile(zpath) as z: z.extractall(td.name)
    base=next(Path(td.name).iterdir())
    return td,base

def load_records():
    td,base=extract_src12()
    try: return [json.loads(p.read_text(encoding='utf-8')) for p in sorted((base/'samples/expanded').glob('*.json'))]
    finally: td.cleanup()

def upstream_gate():
    import subprocess
    td,base=extract_src12()
    try:
        cp=subprocess.run([sys.executable,str(base/'tools/src12_gate.py')],cwd=base,text=True,capture_output=True,env={**__import__('os').environ,'PYTHONDONTWRITEBYTECODE':'1'})
        return cp.returncode,json.loads(cp.stdout),cp.stderr
    finally: td.cleanup()

def upstream_vectors():
    import subprocess
    td,base=extract_src12()
    try:
        cp=subprocess.run([sys.executable,str(base/'tools/src12_vector_court.py')],cwd=base,text=True,capture_output=True,env={**__import__('os').environ,'PYTHONDONTWRITEBYTECODE':'1'})
        return cp.returncode,json.loads(cp.stdout),cp.stderr
    finally: td.cleanup()
