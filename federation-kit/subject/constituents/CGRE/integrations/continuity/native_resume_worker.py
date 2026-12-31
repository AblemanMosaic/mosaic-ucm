"""Operator-built native kernel continuation from an independently pinned prefix."""
import sys,json
from pathlib import Path
root=Path(sys.argv[1]);sys.path.insert(0,str(root/'src'))
from mosaic_cgre.checkpoint import resume
from mosaic_cgre.native_rel import NativeRewriter
from mosaic_cgre.model import need
from mosaic_cgre.runtime import execute

def main(q):
    native=NativeRewriter(sys.argv[2],sys.argv[3]);r=resume(q,rewriter=native);need(r['verified']['occurrence']==execute(r['verified']['request']),'NATIVE_SUFFIX_CORRESPONDENCE');need(native.calls==r['suffix_events'],'NATIVE_SUFFIX_CALL_COUNT');return {'schema':'mosaic.cgre.f.native-resume.v1','library_sha256':sys.argv[3],'abi':1,'bridge_calls':native.calls,'result':r,'standing':'HOST_CROSS_REALIZATION_CORRESPONDENCE','authority_effect':'NONE'}
if __name__=='__main__':print(json.dumps(main(json.load(sys.stdin)),sort_keys=True))
