#!/usr/bin/env python3
"""One isolated timing occurrence; input and output bodies never written to disk."""
import hashlib,json,resource,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from mcct_general4 import journal as j
from mcct_general3 import direct
from mcct_general2.campaign import normalize
lane,path=sys.argv[1:];raw=sys.stdin.buffer.read();start=time.perf_counter_ns()
if lane=='whole':result=direct.run(path,raw,'rec_ru');calls=1
elif lane=='split':result,calls=j.split_run(path,raw)
else:raise ValueError('LANE')
observed=normalize(result);elapsed=time.perf_counter_ns()-start
print(json.dumps({'lane':lane,'elapsed_ns':elapsed,'calls':calls,'outcome':observed,'worker_maxrss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'child_maxrss_kib':resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss},sort_keys=True))
