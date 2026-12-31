from __future__ import annotations
import hashlib,json,re,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
T5=ROOT/'construction/goorrt_joint_admission/T5'
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def canon(o): return json.dumps(o,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()
def dcommit(domain,o): return hashlib.sha256(domain.encode()+b'\0'+canon(o)).hexdigest()
fail=[]
def ck(name,cond,detail=''):
    if not cond: fail.append(name+(':'+detail if detail else ''))
a=json.loads((T5/'GOVERNOR-AUTHORIZATION.json').read_text()); ab=dict(a); ac=ab.pop('commitment',None)
ck('authorization_commitment',dcommit('UGK.T5.GOVERNOR_IDENTITY_AUTHORIZATION.v1',ab)==ac)
ck('authorization_identity',a.get('authorized_release')=='r176' and a.get('authorized_version')=='0.2.0')
f=json.loads((T5/'IDENTITY-FREEZE.json').read_text()); fb=dict(f); fc=fb.pop('commitment',None)
ck('freeze_commitment',dcommit('UGK.T5.IDENTITY_FREEZE.v1',fb)==fc)
ck('freeze_authorization',f.get('authorization_commitment')==ac)
ck('freeze_identity',f.get('release')=='r176' and f.get('version')=='0.2.0')
ck('nonmonotone_explicit',f.get('version_label_nonmonotone') is True and f['predecessor'].get('version')=='0.2.1')
for rel,h in f.get('identity_surfaces',{}).items(): ck('identity_surface:'+rel,(ROOT/rel).is_file() and sha(ROOT/rel)==h)
rt=(ROOT/'RELEASE.txt').read_text(); ck('release_txt',bool(re.search(r'^UGK v0\.2\.0\b',rt,re.M) and re.search(r'^release:\s+r176\b',rt,re.M)))
pt=(ROOT/'pyproject.toml').read_text(); ck('pyproject',bool(re.search(r'^version = "0\.2\.0"$',pt,re.M)))
import importlib.util
spec=importlib.util.spec_from_file_location('_ugk_identity',ROOT/'ugk/__init__.py'); m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
ck('runtime_version',getattr(m,'__version__',None)=='0.2.0')
cs=json.loads((ROOT/'tools/grbsa/continuity_surfaces.json').read_text()); links=cs.get('links',cs)
ck('frontier_label','r175->r176' in links and 'r175->turn4' not in links)
if 'r175->r176' in links:
    x=links['r175->r176']; ck('frontier_baseline',x.get('baseline_sha256')=='b5430a200f91efb9c31e4cabb547a6fb30b03db8c32a1743f2b519740725afdc'); ck('frontier_terminal_null',x.get('candidate_sha256') is None); ck('frontier_candidate_name',x.get('candidate')=='ugk-v0.2.0-r176-GSOL-GOORRT-CONSTITUTIONAL-RELEASE-CANDIDATE.tar.gz')
print(json.dumps({'schema':'ugk.turn5.identity-verification.v1','pass':not fail,'failures':fail,'release':'r176','version':'0.2.0','authorization_commitment':ac,'identity_freeze_commitment':fc},indent=2,sort_keys=True))
raise SystemExit(1 if fail else 0)
