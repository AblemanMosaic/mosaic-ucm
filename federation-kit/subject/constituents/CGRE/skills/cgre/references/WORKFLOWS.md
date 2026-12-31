# Runnable workflows

From the installed source checkout:

```sh
cgre discover --json
cgre describe execute --json
cgre schema execute-request --json
python -B examples/agent_demo.py
python -B examples/checkpoint_demo.py
cgre net-analyze --input examples/chip-relaxed.net.json
cgre net-witness --input examples/chip-relaxed.witness.json
cgre app-run --input examples/geometry-positive-high.application.json
```

`examples/agent_demo.py` is the canonical CLI-only composition example: it transfers the inner `result` (not the envelope), retains the executable and explicit matches, and separately provides the verification request. Its roots are demonstration-local, not authenticated approvals. The `schema` operation returns the schema in `result`.

The in-process equivalent is `mosaic_cgre.api.invoke`; it accepts trusted Python JSON values, not strings of code. For `describe` and `schema`, use `name=...`; `check-plan` takes `model=...`. Do not treat in-process dispatch as a hostile-code isolation boundary.

## Native procedure

Build from the root with `cmake -S . -B ../cgre-build -DCMAKE_BUILD_TYPE=Release`, `cmake --build ../cgre-build`, `ctest --test-dir ../cgre-build`. Discover `cgre realizations`, `cgre native contract --contract cli` and `--contract r5-operations`. Run `python -B examples/native_demo.py --binary ../cgre-build/native/engine/cg4 --checker ../cgre-build/native/engine/cg5_numeric_check`. Native raw results must not be unwrapped as reference envelopes. Demo pins are local. Actual operations require separately expected roots and operator-approved binary paths. See [native guide](../../../docs/NATIVE_API.md). For optional stage reproduction set `CGRE_STAGE_DIR` to the extracted lineage research-stages directory, then `cgre optimize m6 discover`; other external inputs may be required.
