# Agent-facing quickstart — unified 0.3.0a1

The cognitive ABI is `src/mosaic_cgre/contracts/catalog.json` plus the named Draft 2020-12 schemas. Both CLI and Python API use the same dispatch/classification table. A catalogue declaration marked IMPLEMENTED means an interface exists, not that every request succeeds or a native integration is installed. `export` is reserved.

| Surface | Usage |
|---|---|
| CLI | `cgre describe plan --json`; `cgre schema search-request --json`; `cgre plan --input -` |
| Python | `from mosaic_cgre.api import invoke`; `invoke('describe', name='plan')` |
| Original native typed ABI | `cgrk_rel_version`, `cgrk_rel_rewrite`; caller-owned buffers, trusted operator loading |
| IR | Semantic, planning, authoring projection, executable and evidence records; separate roots |

```python
from pathlib import Path
import json
from mosaic_cgre.api import invoke
from mosaic_cgre.model import digest

def call(op, payload):
    r = invoke(op, payload)
    if r['standing'] != 'PASS':
        raise RuntimeError(r)
    return r['result']

m = json.loads(Path('examples/reflection.standalone.json').read_text())
p = call('compile', m)
e = call('lower', {'projection': p, 'guards': {}})
s = {'executable': e, 'expected_root': e['executable_root']}
plan = call('plan', dict(s, goal_type='C'))
if plan['standing'] != 'GOAL_FOUND':
    raise RuntimeError(plan)
q = dict(s, plan=plan['plan'], actions=plan['actions'])
o = call('execute', q)
v = {'request': q, 'occurrence': o, 'expected_root': s['expected_root'],
     'expected_request_root': digest(q), 'expected_head': o['head'],
     'expected_occurrence_root': o['occurrence_root']}
print(call('replay', v))
```

All example pins above are locally derived. Production users must not infer trust from this demonstration. `invoke` returns a JSON-shaped dictionary; use `api.EXIT_CODES` to map standings if a transport needs exit codes. Unexpected programming errors are not successful responses. File parsing and 4 MiB input cap belong to the CLI; the Python API assumes trusted in-process input and is not a sandbox.

See [skill](../skills/cgre/SKILL.md), [machine contract](../specifications/MACHINE_CONTRACT.md) and [runtime](../specifications/RUNTIME.md).

## Native and research workflows

Discover all realization profiles using `cgre realizations`; inspect `cgre native contract --contract cli` and `--contract r5-operations`. Native process calls return raw results, not the reference v0.1 envelope. Choose `cgre native plan`/`plan-specialized` and the other operations explicitly using a trusted binary path, separately expected binary hash and positional subject pins. `examples/native_demo.py` is the runnable combined SDK/CLI example; [native API](NATIVE_API.md) lists every operation and argument. The `native_runtime.invoke` SDK preserves raw records and raises on process refusal. No automatic fallback or production admission. M1–M6 optional research commands require `CGRE_STAGE_DIR` pointing outside the source; see [optimization guide](OPTIMIZATION_INTEGRATION.md).
