#!/usr/bin/env python3
"""One isolated matched sample. No input or output body written to disk."""
import json,resource,sys,time
from pathlib import Path
sys.dont_write_bytecode=True;sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from mcct_general5 import journal as j
from mcct_general3 import direct
from mcct_general2.campaign import normalize
lane,path=sys.argv[1:];raw=sys.stdin.buffer.read();start=time.perf_counter_ns()
if lane=='split_observe':result,calls=j.split_observe(path,raw)
else:result=direct.run(path,raw,'rec_ru');calls=1
observed=normalize(result);elapsed=time.perf_counter_ns()-start
print(json.dumps({'lane':lane,'elapsed_ns':elapsed,'calls':calls,'outcome':observed,'worker_maxrss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'child_maxrss_kib':resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss},sort_keys=True))
