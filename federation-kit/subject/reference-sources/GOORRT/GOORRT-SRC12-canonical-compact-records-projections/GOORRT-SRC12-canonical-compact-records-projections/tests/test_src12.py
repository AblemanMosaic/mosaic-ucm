from __future__ import annotations
import hashlib, json, subprocess, sys, zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from src_compact.codec import canonical_bytes, sha_bytes, validate_record, reconstruct_file

def test_gate_passes():
    cp=subprocess.run([sys.executable,str(ROOT/'tools/src12_gate.py')],cwd=ROOT,text=True,capture_output=True)
    assert cp.returncode==0,cp.stdout+cp.stderr
    r=json.loads(cp.stdout); assert r['status']=='PASS'; assert r['standing_increase']==0; assert r['execution_capability']=='NONE'

def test_all_exact_projection_families_reconstruct():
    for p in sorted((ROOT/'samples/expanded').glob('*.json')):
        source=json.loads(p.read_text(encoding='utf-8')); h=sha_bytes(canonical_bytes(source)); stem=p.stem
        for q in [ROOT/'samples/normalized'/f'{stem}.json',ROOT/'samples/csil_bound'/f'{stem}.json',ROOT/'samples/semcrys_rpz'/f'{stem}.json',ROOT/'samples/archive'/f'{stem}.srca.zip']:
            assert sha_bytes(canonical_bytes(reconstruct_file(q)))==h

def test_shared_corpus_packs_reconstruct():
    source=json.loads((ROOT/'samples/corpus/SRC12_EXPANDED_SHARED_CORPUS.json').read_text(encoding='utf-8')); h=sha_bytes(canonical_bytes(source))
    for q in [ROOT/'samples/corpus/SRC12_NORMALIZED_SHARED_PACK.json',ROOT/'samples/corpus/SRC12_CSIL_BOUND_SHARED_PACK.json',ROOT/'samples/corpus/SRC12_SEMCRYS_RPZ_SHARED_PACK.json',ROOT/'samples/corpus/SRC12_ARCHIVE_SHARED_CORPUS.srca.zip']:
        assert sha_bytes(canonical_bytes(reconstruct_file(q)))==h

def test_human_projection_is_not_accepted_for_reconstruction():
    p=next((ROOT/'samples/human').glob('*.txt'))
    try: reconstruct_file(p)
    except Exception as e: assert 'DISPLAY_ONLY' in str(e) or 'UNKNOWN_PROJECTION' in str(e)
    else: raise AssertionError('human projection reconstructed unexpectedly')

def test_record_family_coverage():
    registry=json.loads((ROOT/'data/SRC12_RECORD_FAMILY_REGISTRY.json').read_text())
    seen={json.loads(p.read_text())['record_family'] for p in (ROOT/'samples/expanded').glob('*.json')}
    assert seen=={x['family'] for x in registry['record_families']}

def test_refusal_witnesses_pass():
    d=json.loads((ROOT/'witnesses/SRC12_REFUSAL_WITNESSES.json').read_text()); assert all(x['status']=='PASS' for x in d['witnesses'])

def test_vector_court_passes():
    cp=subprocess.run([sys.executable,str(ROOT/'tools/src12_vector_court.py')],cwd=ROOT,text=True,capture_output=True)
    assert cp.returncode==0,cp.stdout+cp.stderr
    r=json.loads(cp.stdout); assert r['status']=='PASS'; assert r['case_count']==44; assert r['pass_count']==44

def test_manifest_exact():
    m=json.loads((ROOT/'MANIFEST.json').read_text())
    for r in m['files']:
        p=ROOT/r['path']; assert p.is_file(); assert hashlib.sha256(p.read_bytes()).hexdigest()==r['sha256']; assert p.stat().st_size==r['size_bytes']

def test_no_cache_artifacts():
    bad=[p for p in ROOT.rglob('*') if '__pycache__' in p.parts or p.name.endswith('.pyc') or '.pytest_cache' in p.parts]; assert not bad

def test_archive_bundles_are_deterministic_custody_objects():
    for p in (ROOT/'samples/archive').glob('*.srca.zip'):
        with zipfile.ZipFile(p) as z:
            assert all(i.date_time==(1980,1,1,0,0,0) for i in z.infolist())
            assert 'manifest.json' in z.namelist() and 'canonical.json' in z.namelist()
