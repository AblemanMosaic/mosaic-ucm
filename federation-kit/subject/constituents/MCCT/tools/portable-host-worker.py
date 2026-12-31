#!/usr/bin/env python3
"""Crash-isolated worker; only compile supplied typed HLIR, never execute arbitrary input bytes."""
import sys,json
from pathlib import Path
sys.dont_write_bytecode=True;sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from mosaic_mcct.hlir2.portable.host import Host,range_checks
from mosaic_mcct.hlir2.native.machine import flatten
from mcct_common import read,dump,need
raw=Path(sys.argv[1]).read_bytes();h=Host(raw);abi=h.artifact['abi'];vs=read(sys.argv[2]);need(len(vs)<=2048,'HOST_CASE_BUDGET');obs=[]
try:
 for v in vs:
  w=flatten(abi,v);obs.append(h.run(w,len(w),abi['output_words']))
 w=flatten(abi,vs[0]);controls=[h.run(w,len(w),abi['output_words'],input_length=len(w)+1),h.run(w,len(w),abi['output_words'],output_length=abi['output_words']+1)]
 dump(sys.argv[3],{'code_sha256':h.artifact['receipt']['code_sha256'],'observations':obs,'abi_controls':controls,'range_controls':range_checks(abi,w,h)})
finally:h.close()
