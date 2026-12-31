from pathlib import Path
import hashlib
ROOT=Path(__file__).resolve().parent
def verify(root=ROOT,expected_manifest=None):
    root=Path(root); manifest=root/'SHA256SUMS'; h=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
    if expected_manifest is not None and h(manifest)!=expected_manifest:raise ValueError('MANIFEST_PIN')
    rows={}
    for line in manifest.read_text().splitlines():
        sha,n=line.split('  ',1)
        if n in rows or n=='SHA256SUMS':raise ValueError('MANIFEST_ENTRY')
        rows[n]=sha
    actual={}
    for p in root.rglob('*'):
        if p.is_symlink():raise ValueError('SYMLINK')
        if p.is_file() and p!=manifest:actual[p.relative_to(root).as_posix()]=h(p)
    if rows!=actual:raise ValueError('INVENTORY_MISMATCH')
    return len(rows)
if __name__=='__main__':print('PASS:',verify(),'exact files; integrity only')
