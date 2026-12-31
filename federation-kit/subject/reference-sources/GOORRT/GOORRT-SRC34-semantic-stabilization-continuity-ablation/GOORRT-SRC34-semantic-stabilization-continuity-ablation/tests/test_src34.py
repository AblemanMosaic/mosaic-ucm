from __future__ import annotations
import hashlib,json,subprocess,sys,zipfile,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]

def load(rel): return json.loads((ROOT/rel).read_text(encoding='utf-8'))

def test_gate_passes():
    cp=subprocess.run([sys.executable,str(ROOT/'tools/src34_gate.py')],cwd=ROOT,text=True,capture_output=True)
    assert cp.returncode==0,cp.stdout+cp.stderr
    r=json.loads(cp.stdout); assert r['status']=='PASS'; assert r['standing_increase']==0; assert r['execution_capability']=='NONE'

def test_identity_court():
    a=load('witnesses/SRC34_IDENTITY_ADJUDICATIONS.json')['adjudications']; assert len(a)==12; assert all(x['identity_status']=='PASS_DISTINCT_IDENTITY' for x in a)

def test_binding_quality_court():
    a=load('witnesses/SRC34_BINDING_QUALITY_ADJUDICATIONS.json')['adjudications']; assert len(a)>=15; assert all(x['status']=='PASS' for x in a)

def test_field_court(): assert load('witnesses/SRC34_FIELD_ADJUDICATION.json')['status']=='PASS_FIELD_PRESERVED'

def test_continuity_counts():
    a=load('witnesses/SRC34_CONTINUITY_ADJUDICATIONS.json')['adjudications']; assert len([x for x in a if x['continuity_class'].startswith('EXACT')])==65; assert len([x for x in a if x['projection_family']=='HUMAN_EXPLANATORY'])==13

def test_human_is_never_machine_source():
    a=load('data/SRC34_PROJECTION_RULINGS.json')['rulings']; h=next(x for x in a if x['projection_family']=='HUMAN_EXPLANATORY'); assert h['machine_source_allowed'] is False and h['canonical_authority'] is False

def test_default_compact_ruling():
    a=load('data/SRC34_PROJECTION_RULINGS.json')['rulings']; n=next(x for x in a if x['projection_family']=='NORMALIZED_SHARED_PACK'); assert n['status']=='PROMOTED_BOUNDED_DEFAULT_COMPACT_FOR_SRC_SAMPLE'

def test_mutation_court():
    cp=subprocess.run([sys.executable,str(ROOT/'tools/src34_mutation_court.py')],cwd=ROOT,text=True,capture_output=True); assert cp.returncode==0,cp.stdout+cp.stderr
    r=json.loads(cp.stdout); assert r['status']=='PASS'; assert r['case_count']>=150; assert r['pass_count']==r['case_count']

def test_upstream_replay():
    r=load('witnesses/SRC34_UPSTREAM_REPLAY.json'); assert r['src12_gate']['status']=='PASS'; assert r['src12_vectors']['pass_count']==44

def test_historical_replay_is_not_overclaimed():
    r=load('data/SRC34_CASE_AVAILABILITY_LEDGER.json'); assert r['historical_sr3_machine_cases_available'] is False; assert r['historical_sr3_machine_replay_claimed'] is False

def test_manifest_exact():
    m=load('MANIFEST.json')
    for r in m['files']:
        p=ROOT/r['path']; assert p.is_file(); assert hashlib.sha256(p.read_bytes()).hexdigest()==r['sha256']; assert p.stat().st_size==r['size_bytes']

def test_no_cache_artifacts():
    m=load('MANIFEST.json'); bad=[r['path'] for r in m['files'] if '__pycache__' in Path(r['path']).parts or r['path'].endswith('.pyc') or '.pytest_cache' in Path(r['path']).parts]; assert not bad

def test_nested_src12_hash_bound():
    b=load('data/SRC34_SOURCE_BINDINGS.json'); exp=next(x for x in b['sources'] if x['source_id']=='src12_candidate')['sha256']; assert hashlib.sha256((ROOT/'upstream/SRC12_CANDIDATE.zip').read_bytes()).hexdigest()==exp
