from __future__ import annotations
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def test_src0_gate_passes():
    cp = subprocess.run([sys.executable, str(ROOT / 'tools' / 'src0_gate.py')], cwd=ROOT, text=True, capture_output=True)
    assert cp.returncode == 0, cp.stdout + cp.stderr
    result = json.loads(cp.stdout)
    assert result['status'] == 'PASS'
    assert result['standing_increase'] == 0
    assert result['execution_capability'] == 'NONE'

def test_manifest_exact():
    manifest = json.loads((ROOT / 'MANIFEST.json').read_text(encoding='utf-8'))
    for record in manifest['files']:
        p = ROOT / record['path']
        assert p.is_file()
        import hashlib
        assert hashlib.sha256(p.read_bytes()).hexdigest() == record['sha256']
        assert p.stat().st_size == record['size_bytes']

def test_no_cache_artifacts():
    forbidden = [p for p in ROOT.rglob('*') if '__pycache__' in p.parts or p.name.endswith('.pyc') or '.pytest_cache' in p.parts]
    assert not forbidden
