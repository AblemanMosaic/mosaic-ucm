"""Regenerate the v0.1 contract corpus in dependency order; check mode is non-mutating."""
import argparse, shutil, subprocess, sys, tempfile
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
CONTRACTS = 'src/mosaic_cgre/contracts'
GENERATORS = ['specifications/generate_contracts.py', 'tools/generate_receiver_contracts.py',
              'tools/generate_optimization_contracts.py', 'tools/generate_infrastructure_contracts.py',
              'tools/generate_checkpoint_contracts.py', 'tools/generate_application_contracts.py']

def inventory(root):
    return {p.name: p.read_bytes() for p in (root/CONTRACTS).glob('*.json')}

def generate(root):
    for generator in GENERATORS:
        subprocess.run([sys.executable, '-B', str(root/generator)], cwd=root, check=True)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    if args.check:
        with tempfile.TemporaryDirectory(prefix='cgre-contracts-') as tmp:
            root = Path(tmp); (root/CONTRACTS).mkdir(parents=True)
            for generator in GENERATORS:
                (root/generator).parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(ROOT/generator, root/generator)
            generate(root)
            actual, expected = inventory(root), inventory(ROOT)
            changed = sorted(k for k in actual.keys() | expected.keys() if actual.get(k) != expected.get(k))
            if changed:
                print('Contract drift: ' + ', '.join(changed), file=sys.stderr); return 1
            print(f'PASS: {len(actual)-1} schemas and catalogue reproduced byte-for-byte')
    else:
        generate(ROOT)
        print('Contracts regenerated; inspect diff before sealing.')
    return 0
if __name__ == '__main__':
    sys.exit(main())
