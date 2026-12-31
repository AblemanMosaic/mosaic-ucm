# Turn 5 · A second workload and an effective resource ceiling

The private federation routes a recorded S4b journal and an ordinary single-object link through the same dependency scheduler, invocation binder, verifier and receipt format. The link subject is a newly authored HLIR function `qty.word`. Its 1,413-byte request contains one object. The pinned compiler's reference model derives the expected linked output. A separate parser verifies the 1,453-byte frame from the request bytes and exported entry.

## Repeat the controlled comparison

From the full source distribution's `federation/` directory, on Linux x86-64 with Python 3.9+ and Git, run the commands below in a new workspace. Relative output paths identify new files/directories. The link profile bundles its own exact source inputs.

```sh
python -B workloads.py discover
python -B workloads.py plan --profile link-frame --ceiling 1413 --out ../allow-plan.json
python -B workloads.py plan --profile link-frame --ceiling 1412 --out ../refuse-plan.json
python -B workloads.py run --plan ../allow-plan.json --out ../allow-run --authorize-fixture-execution
python -B workloads.py run --plan ../refuse-plan.json --out ../refuse-run --authorize-fixture-execution
python -B workloads.py compare --left ../allow-run --right ../refuse-run
```

At equality the federation adapter admits the exact request and invokes the freshly built T4 R003 native linker. At one byte over it records the measured length, CCO byte decision and refusal before the native process is launched. Both use the original CCO Turn F `resource-evaluate` interface. The linker's own hard ceiling remains 524,288 bytes. The local CLI's explicit fixture authorization supplies the invocation context. The CCO byte comparison has information-only standing. Its separate combined resource-and-authority verdict stays held at equality because external authority is unknown. The native execution is explicitly authorized as a local fixture only. The receipt retains the native process streams when a process actually runs.

The passive verifier reconstructs the plan from the current source manifest, checks the sealed directory and evaluates the original CCO resource case. It checks the successful result against the exact expected linked bytes and checks the capture is absent on pre-dispatch refusal. To bind a specific previously observed run, supply its published occurrence root with `--occurrence-root`. Each output directory carries a sealed `start.json`, `plan.json` and `occurrence.json`. All decisions on a repeated plan get new run-qualified identities; held scheduler slots carry no provider invocation.

## Replay the journal

The second input ZIP supplied with Turn 4 is the exact input set for the journal. Extract it and substitute the path to its `inputs/` folder below.

```sh
python -B workloads.py plan --profile s4b-journal --inputs /path/to/inputs --out ../journal-plan.json
python -B workloads.py run --plan ../journal-plan.json --inputs /path/to/inputs --out ../journal-run --authorize-fixture-execution
python -B workloads.py verify --plan ../journal-plan.json --inputs /path/to/inputs --out ../journal-run
```

The journal plan now binds each route to its federation adapter, implementing provider and versioned native contract or callable. The catalog checks the exact constituent files. Preference, graph and lineage each get one 120-second monotonic deadline shared across their worker invocations, together with cumulative worker request-byte and captured stdout/stderr allowances. The dispatcher checks the deadline around local work and uses its remaining time while waiting on provider processes. Local in-process work is checked cooperatively. Files opened by the donors and peak process memory are outside these byte counters. The other journal operations retain their route-specific limits and enforcement descriptions.

Current-use and live activation remain held. The integration preserves the fourteen external gates and retains the unresolved historical publication. A locally sealed run root supplies content identity. External acceptance requires the designated reviewer and evidence under separate custody.
