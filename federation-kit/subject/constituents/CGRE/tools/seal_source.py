"""Create an exact source inventory after review; not a signature or approval."""
import argparse, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from VERIFY import inventory


def main():
    p = argparse.ArgumentParser(description=__doc__); p.add_argument('--git-checkout', action='store_true'); a = p.parse_args()
    entries = inventory(ROOT, a.git_checkout)
    prohibited = {'.zip','.whl','.dll','.so','.dylib','.pyc','.pyo','.exe','.tar','.gz'}
    for name in entries:
        parts = Path(name).parts
        if Path(name).suffix.lower() in prohibited or any(x in parts for x in ('lineage','evidence','build','dist','__pycache__','.venv')) or any(x.endswith('.egg-info') for x in parts):
            raise SystemExit('Non-source material in candidate: '+name)
    manifest = ''.join(f'{digest}  {name}\n' for name,digest in sorted(entries.items()))
    (ROOT/'SHA256SUMS').write_bytes(manifest.encode('utf-8'))
    print(f'Sealed {len(entries)} source files. Review changes; no release authority.')
if __name__ == '__main__':
    main()
