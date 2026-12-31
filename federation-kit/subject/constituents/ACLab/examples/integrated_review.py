"""Python-only integrated demo. Trusted authored LLVM text, no binary loading."""
import hashlib,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from mosaic_aclab.cli import invoke
from mosaic_aclab.core import root
from mosaic_aclab.e_fixtures import HELPER_IR
from mosaic_aclab.system_fixtures import fixtures
ps=fixtures()[:4]
r=invoke('integrated-review',{'scenarios':ps,'expected_roots':[root(p) for p in ps], 'source':HELPER_IR,'source_sha256':hashlib.sha256(HELPER_IR.encode()).hexdigest()})
for c in r['cases']:print(c['id'],c['gate_verdict'],c['standing'])
print('Authority effect:',r['authority_effect'])
