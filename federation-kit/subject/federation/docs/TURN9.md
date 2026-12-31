# Turn 9 R001 · Federation bootstrap closure

Turn 9 qualifies a common bootstrap for the two federation kernels and the fixed workloads introduced in Turns 6–8. A receiver can reconstruct the pair, identify the managed inputs it used, run the same plan under either profile, and replay an occurrence using Python. The inherited providers retain their own semantics. The recorded lifecycle exercises their existing hosted implementations.

## First occurrence

From the root of the extracted full source archive, run these commands with a trusted local Python interpreter. Use fresh occurrence directories outside the archive. They work without the external input pack. On Windows, `py -3` can replace `python` if that is how Python is installed. The qualified execution host is Linux x86-64.

```sh
python -I -S -B VERIFY-DISTRIBUTION.py
python -I -S -B federation/federation_bootstrap.py discover
python -I -S -B federation/federation_bootstrap.py run --profile hosted --workload link-frame --ceiling 1413 --out ../t9-work/link --authorize-fixture-execution
python -I -S -B federation/federation_bootstrap.py verify --out ../t9-work/link
```

The linker fixture contains exactly 1,413 input bytes. The 1,413-byte ceiling admits them. At 1,412 bytes the adapter records the expected resource refusal and invokes the hosted linker zero times. Both conditions constitute a matching observation. Read the provider's result in `occurrence.json` to distinguish the dispositions. A Python-only session can invoke the same entry point without starting another interpreter. In a **fresh** kernel, disable bytecode writes before importing from the sealed source. Adjust both paths to the local extraction and scratch directories.

```python
from pathlib import Path
import sys

sys.dont_write_bytecode = True
distribution = Path("/path/to/UCM-v0.2-T9-R001-FULL-SOURCE").resolve()
sys.path.insert(0, str(distribution / "federation"))
import federation_bootstrap

result = federation_bootstrap.main([
    "run", "--profile", "hosted", "--workload", "link-frame", "--ceiling", "1413",
    "--out", str(distribution.parent / "t9-link-run"), "--authorize-fixture-execution",
])
assert result == 0
```

Use a fresh session for the next occurrence or verification so prior donor modules cannot be mistaken for a new edition. The hosted audit hook persists for the life of its interpreter.

## Construction and execution

| Step | Python-hosted profile | Native-control profile |
|---|---|---|
| Identify kernel subjects | Verify source hashes, entry points, resource limits and both linked checked-IR roots | Same source/configuration roots |
| Reconstruct | Load source and checked-IR interpreters from the pinned MCCT source | Build object, linker and backend seeds with MCCT's Python direct emitter. Check the three seed identities before execution. Use these tools to build generation 1. Use generation 1 to build generation 2. Compare each stage with its predecessor and its published MCCT fixed-point identity. |
| Realize the kernel pair | Evaluate each decision with both interpreters and compare the Python oracle | Use generation 2 to compile both HLIR modules. Check object, link frame, linked bytes, backend request and ELF identity for each. Each invoked ELF is also checked against its computational oracle. |
| Dispatch | Run the existing local providers in the same fenced process | The Python supervisor runs the two ELFs and exchanges messages with a separate fenced Python provider process. The worker checks the plan prefix before each local dispatch. |
| Settle the occurrence | Track measured input/output charges, scheduler decisions and typed observations | The native composition kernel validates the routes and settlement. The provider-side pre-admission ledger remains interpreted. |

The pair root commits to the two named kernel sources, configurations and checked-IR images. The native reconstruction receipt additionally identifies all seed and generation outputs and the compilation stages for the pair. A completed build has a `reconstruction.json` marker. A build reused by the native runner must supply both executable kernels with the expected identities. Use a new build path if construction was interrupted.

The following commands use a POSIX shell and a trusted Linux x86-64 host with executable scratch and the declared shell utilities. Set `INPUTS` to the extracted Turn 6 `inputs` directory. Each command runs in a fresh interpreter.

```sh
INPUTS=/path/to/expanded/inputs
python -I -S -B federation/federation_bootstrap.py closure --profile native --workload recorded-lifecycle --inputs "$INPUTS"
python -I -S -B federation/federation_bootstrap.py reconstruct --profile native --build ../t9-work/native-build --authorize-fixture-execution
python -I -S -B federation/federation_bootstrap.py run --profile native --build ../t9-work/native-build --workload recorded-lifecycle --inputs "$INPUTS" --out ../t9-work/native --authorize-fixture-execution
python -I -S -B federation/federation_bootstrap.py run --profile hosted --workload recorded-lifecycle --inputs "$INPUTS" --out ../t9-work/hosted --authorize-fixture-execution
python -I -S -B federation/federation_bootstrap.py compare --left ../t9-work/hosted --right ../t9-work/native --inputs "$INPUTS"
```

## Dependency closure

`spec/federation-bootstrap-closure.json` names the kernel sources, compiler stages, trusts and environment capabilities for each profile. To enumerate each managed source path, length and SHA-256, run the command below from the distribution root. The external lifecycle inputs are listed separately by original filename, length and SHA-256. The outer `SHA256SUMS` file supplies the control index. Its selected entries are cross-checked against the integration manifest and the pinned eight-tree provider inventory.

```sh
python -I -S -B federation/federation_bootstrap.py closure --profile native --workload recorded-lifecycle --inputs "$INPUTS" --inventory
```

Two editions of the same source tree can include different historical bundles while binding the same selected runtime dependencies. Verify the outer ZIP against the separately delivered SHA-256, then run the full distribution verifier. The scope of a CLI occurrence includes all federation files covered by its source manifest and all 3,195 provider files in eight checked trees. Source verification reads documents and tests in addition to computational modules. The hosted profile requires trusted CPython facilities, including filesystem, audit hooks, hashing, compression and standard-library implementation modules. On the tested host the native build uses `sh`, `dirname`, `basename`, `mkdir`, `wc`, `cat` and `chmod`, the emitted MCCT executables, and the current Python interpreter. The shell utilities, Python installation and operating system are separately supplied dependencies.

The lower-level kernel constructor has a smaller input set. `spec/kernel-construction-files.json` lists 14 managed files for hosted reconstruction and 82 for native reconstruction. The qualification below copies only the selected files into a fresh directory, reconstructs the two kernels there, and uses them to answer one scheduler request and one byte-ceiling request. These rosters demonstrate sufficiency for construction on the tested host. The public occurrence path also verifies the wider inventory and loads providers.

```sh
python -I -S -B federation/qualify_kernel_closure.py --profile hosted --authorize-fixture-execution
python -I -S -B federation/qualify_kernel_closure.py --profile native --authorize-fixture-execution
```

## Qualification and replay

```sh
python -I -S -B federation/qualify_bootstrap.py --inputs "$INPUTS" --out ../t9-qualification --authorize-fixture-execution
```

The driver stages two independent copies of the selected source envelope, reconstructs each profile twice in fresh isolated processes, and compares the file inventories, receipts and pair root. It runs the 1,412-byte refusal, the 1,413-byte admission and the recorded lifecycle in both profiles. Child processes have only the declared shell utilities on their native command search path and an empty command search path for hosted runs and passive comparisons. The qualification driver itself coordinates multiple processes and targets Linux x86-64. Individual hosted operations run in one interpreter.

For each case, `compare` replays both sealed occurrences, checks that they used different run IDs and the same plan, verifies both decision traces, and compares the operation IDs, statuses, values and hold reasons. The scheduler and composition trace files can also be compared byte for byte. Occurrence roots include run identities, provider evidence and profile-specific provenance. To replay one delivered occurrence, point `verify --out` at its directory and pass `--inputs` for a recorded lifecycle. Passive replay regenerates expected native kernel outputs from source. Evidence that an executable actually ran comes from the active occurrence on the named host.

## Standing and remaining boundaries

The builder's exit gate is reconstruction and comparative execution of the bounded federation control layer. The 34 local lifecycle observations are computational matches. The current-use decision remains `HELD`. Live activation remains `DEPENDENCY_HELD`. All 14 external acceptance gates retain their identities, and the R004 historical publication stays `IN_DOUBT_HELD`. Fresh grants and discharged obligations are both zero.

The native path still uses Python for its seed, supervisor, provider process, hashing, byte measurements and cooperative deadline checks. Independent trust-root review, separately controlled host acceptance, physical targets, current-use decisions and migration of additional providers stay with their competent reviewers. The hosted diagnostic fence covers known process, network and dynamic-library audit events. The workload runs trusted pinned code and assumes trusted scratch and host facilities.
