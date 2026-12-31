"""Compatibility utilities for the unchanged E retrieval module, without historical Session."""
import json,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def need(ok,code):
    if not ok:raise ValueError(code)
def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode('utf8')
def read(p):return json.loads(Path(p).read_bytes())
def now():return time.perf_counter_ns()
