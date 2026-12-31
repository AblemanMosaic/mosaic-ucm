# Turn 6 R001 — Environmental bootstrapping and realization sovereignty

This additive federation revision preserves the Turn 5 hybrid receiver and adds a bounded Python-standard-library hosted profile. It does not change the constituent editions, native compiler, or the ontology. Native federation migration remains held. Explicit capability declarations select a profile; no executable probes, automatic retry with another provider, or capability grants result. The hybrid decision hands off to the existing receiver, rather than launching it from the restricted profile.

## Start

Use the expanded distribution, not just the federation Git bundle. From `federation/`, on an authorized CPython environment (builder qualification on Linux):

```sh
python -I -S -B bootstrap.py discover
python -I -S -B bootstrap.py select --profile AUTO
python -I -S -B bootstrap.py plan --workload link-frame --ceiling 1413 --plan ../link-plan.json
python -I -S -B bootstrap.py run --plan ../link-plan.json --out ../link-run --authorize-fixture-execution
python -I -S -B bootstrap.py verify --plan ../link-plan.json --out ../link-run
```

A ceiling of 1412 is the ordinary pre-dispatch refusal control. The 1413 case has the same input and expected linked bytes as Turn 5. Both actual HLIR interpreters and the original hosted reference participate. `compare --left ... --right ...` compares distinct occurrences of the same plan. The command's explicit fixture authorization is not UGK or production authority.

For `recorded-lifecycle`, omit `--ceiling` and supply `--inputs /path/to/inputs` to plan, run, and verify. The hosted input directory contains just the three original pinned files (R004 evidence, R006 evidence and the supplementary workload); they are also available in the earlier 22-input archive. Treat them as private. Full native or live operation requires separate authorization. The full recorded journal is processed by the existing specialized Python reference; only the small journal specimens and seven substrate fixture requests execute the HLIR interpreters. Historical native outputs are comparison evidence, not freshly executed native witnesses. Actual UGK receipt replays read scratch copies; no fresh UGK effects, recovery or publication occur.

## In a Python-only AI session

Extract the trusted source and input archives with the host's allowed Python facilities. From a fresh dedicated interpreter/kernel, import `bootstrap` from the `federation` directory and use `bootstrap.main([...])` for discovery or a single CLI operation. For repeated execution use one `Hosted` instance, rather than loading multiple donor editions:

```python
from pathlib import Path
import sys
sys.path.insert(0, str(Path('/path/to/distribution/federation')))
import bootstrap as b
b.FENCE.install()
ctx = b.Hosted('/path/to/distribution', workload='link-frame')
plan = ctx.plan({'framed_input_bytes_max': 1413}, b.HOST_CAPS)
result = b.run_occurrence(ctx, plan, Path('/new/scratch/link-run'))
replay = b.verify_occurrence(ctx, plan, Path('/new/scratch/link-run'))
```

Use only trusted pinned code and scratch output. The permanent diagnostic audit fence refuses known process launch, dynamic native-library loads through ctypes, and network connection entrypoints. It is not an OS sandbox or comprehensive security boundary. Do not use it to defeat host policy. A particular AI platform may not provide the required filesystem, stdlib modules, memory, time or audit hooks. Qualification on the builder host does not establish acceptance on that platform. Standard-library Python itself contains native implementation modules (e.g. sqlite3); no separately compiled executables or added extension packages are required in the scoped hosted run. Provider modules must not already have been imported from another edition.

## Provider boundaries

Source pins verify 3,195 exact constituent files. The original r049 production gateway is unchanged: the separately derived read-only historical validator uses UGK's existing reference Ed25519 verifier and r049 key validation rather than the optional cryptography dependency. This is not hardened cryptography or new authority. The CGRE Reachability class is extracted unchanged with ACLab core graph validation, not a replacement general CGRE validator. The Ultra JSON payload is reconstructed at packaging from the original seekable Legend using the original reader: its exact length and SHA-256 match the previously published payload commitment. The registry/metadata validation subset is derived from pinned SemCrys and Ultra without importing the unrelated native integerization package. Ultra's original record and motif checks are retained. THR/CMBA bind new hosted observations, not production admission. Derivations are regenerated and compared before use.

Resource enforcement covers cumulative canonical request and enumerated provider-bound input bytes, canonical provider result rows before the invocation/accounting envelope, cooperative elapsed-time checks and existing HLIR interpreter limits. It does not enforce peak process memory, all filesystem reads/writes, preemptive wall time or arbitrary code isolation. The audit fence reports blocked attempts as holds, not success. Every external acceptance hold and the unresolved R004 effect remain held. This is a proposed research profile; not a public redistribution grant or production release.
