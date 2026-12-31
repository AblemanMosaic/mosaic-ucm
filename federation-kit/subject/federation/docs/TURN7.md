# Turn 7 R001 — Native federation migration: scheduling kernel

The Turn 6 hosted and Turn 5 hybrid profiles remain unchanged. A new additive entry point, `native_federation.py`, migrates dependency-wave ordering, local dispatch eligibility and held-dependency propagation into a bounded HLIR kernel. It implements the existing hosted scheduling policy, not the general fresh-effect scheduler. It neither produces grants nor replaces UGK. This is the first native federation control component, not a self-hosted federation.

## Execution

From `federation/` of the full source distribution, use scratch paths outside the sealed distribution. For the recorded lifecycle supply the unchanged Turn 6 hosted inputs directory. The small linker workload needs no private inputs.

```sh
python -I -S -B native_federation.py discover
python -I -S -B native_federation.py run --kernel hosted --workload link-frame --ceiling 1413 --out ../scratch/link-hosted --authorize-fixture-execution
python -I -S -B native_federation.py verify --out ../scratch/link-hosted
```

The hosted mode uses both pinned HLIR interpreters, an independent Python scheduling oracle and the original fenced in-process providers. It needs no executable dispatch, Git or third-party Python packages. A separate interpreter/kernel is needed to avoid mixing donor editions. As before, the fence is diagnostic, not an OS security boundary.

For the explicitly authorized local Linux x86-64 fixture environment with `sh`, GCC and Clang available:

```sh
python -B native_federation.py run --kernel native --workload recorded-lifecycle --inputs /private/inputs --build ../scratch/fresh-build --out ../scratch/native-run --authorize-fixture-execution
python -I -S -B native_federation.py verify --inputs /private/inputs --out ../scratch/native-run
```

Native mode verifies the pinned source, emits fresh seed executables, reconstructs the three-stage compiler, then compiles the scheduler using that compiler. Each actual native scheduling decision is compared against the Python oracle before dispatch. The native supervisor communicates with one separately fenced Python worker for the original hosted providers. The worker verifies the reconstructed plan and preceding decisions and cannot use the supervisor to dispatch executables. No implicit profile fallback. The selected provider rows and scheduler trace are separately bound into an occurrence record. Passive verification reconstructs the plan, independently interprets the kernel, replays read-only providers with the original run ID and checks deterministic direct and reconstructed ELF identities; it does not certify historical native execution or replay archived binaries. Conventional build hashes remain occurrence evidence.

## Limits

The local binary wire contract supports at most 64 operations and dependencies, deterministic dependency waves sorted by node ID, and five terminal dependency states. The adapter validates identifiers and dependency lists. External authority, external effects and all unsupported effects stay held; a blocked dependency takes precedence. The gate receives adapter-projected observed statuses, not cryptographically authenticated receipts; native dispatch is not UGK authority. A disagreement or malformed kernel result stops scheduling, without retrying a different lane. No untrusted code sandbox, comprehensive process resource cap or unrestricted graph scheduler is established. Existing provider accounting and cooperative deadlines remain. The full recorded journal still uses the specialized Python reference; governance replay, CCO, ACLab, Ultra, CMBA and THR remain hosted. The independent acceptance gates and unresolved R004 effect remain held. Actual restricted AI-platform acceptance remains outstanding.
