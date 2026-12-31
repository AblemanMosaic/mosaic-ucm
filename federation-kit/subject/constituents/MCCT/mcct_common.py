"""Shared local infrastructure. No authority or trust transfer."""
import hashlib,json,os
from pathlib import Path
from mcct.model import Refused,BOUNDARY,need
ROOT=Path(__file__).resolve().parent
def digest(b):return hashlib.sha256(b).hexdigest()
def sha(p,alg="sha256"):
    h=hashlib.new(alg)
    with Path(p).open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
    return h.hexdigest()
def read(p):return json.loads(Path(p).read_bytes())
def dump(p,x):Path(p).write_text(json.dumps(x,sort_keys=True,indent=2,allow_nan=False)+'\n')

def file_identity(p):
    p=Path(p);r=p.resolve();need(r.is_file(),"TOOL_ABSENT");return {"path":str(p),"resolved":str(r),"bytes":r.stat().st_size,"sha256":sha(r)}
def env():return {"PATH":os.environ.get("PATH",os.defpath),"LC_ALL":"C","LANG":"C","TZ":"UTC","SOURCE_DATE_EPOCH":"0","PYTHONDONTWRITEBYTECODE":"1","PYTHONHASHSEED":"0","PYTHONNOUSERSITE":"1"}
