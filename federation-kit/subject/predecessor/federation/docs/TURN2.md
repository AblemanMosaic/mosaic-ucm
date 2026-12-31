# Turn 2 R001 — Unified constitutional orchestration

Status: bounded builder fixture qualification; `INFORMATION_ONLY`, authority effect `NONE`. Turn 2 of the four-turn UCM v0.2 integration program. This is an executable federation planner, not a replacement for any donor authority or an admitted GOORRT edition.

## Contracts

`spec/orchestration-registry.json` pins 10 routes, native profiles, source/contract identities, effect class, and evidence ceiling. CCO's source-qualified `B-GOML`, `B-GSOL`, `B-MCIR`, and `B-CAR` bridge addresses are retained verbatim; GOML terminology and canonical representation admission remain held. The local plan explicitly relates subject, operation, realization and criterion to those bridges. It is not a competing MCIR or a signed CAR. The exact 13 projection addresses come from the Turn 1 crosswalk. The same issuer does not thereby gain authority over any provider.

`fixtures/turn2-recipe.json` declares a finite, typed composition recipe. `plan` reconstructs Turn 1 from the exact inputs, binds the additional original UCM r049 kit, pins the exact R004 raw fixture request identities and archived expected results, validates donor contract identity, and produces a deterministic DAG. Each node has an issuer, subject, route, native profile, typed obligation, budget, effect scope, GOORRT links, and dependencies. The `attempt_id` identifies a planned invocation slot; actual runs distinguish their occurrence by environment/start/duration and occurrence root. The pair of occurrence root and planned slot identifies a recorded invocation. No signature or external attestation is claimed.

`run` first reconstructs the exact plan and refuses a different one. It uses only fixed allowlisted provider invocations, not arbitrary commands or effects. A deterministic topological scheduler blocks dependent nodes on anything other than `MATCHED`. `MATCHED` means the declared observation matches; for instance a native `REFUSED/REQUIRE` can match its obligation. A `COMPUTED` outcome need not establish eligibility. Eligibility, preference, correspondence, authorization, and compiled-obligation discharge remain distinct. Edges order work; they do not establish same-subject correspondence between different cases or joint admission.

## Actual routes

- Fresh queries of all 13 CCO projections and four GOORRT bridge objects, through the actual CCO CLI in an exact verified export.
- Fresh original UCM r049 source validation, lowering and reference VM via the original MCCT R004 source witness, using the pinned source kit. The native source witnesses are compared with the corresponding archived R004 records.
- Fresh direct MCCT builds of the three receivers from the final R006 source export, matched to the R004 direct executable identities. Seven fixed inputs from the R004 roster are evaluated both by the native process and the existing hosted reference CLI. The native exit/stdout/stderr are preserved and independently interpreted through the pinned direct-runtime stop table. No archived binaries are executed. Source choices include transformed candidate, retained baseline, no selection, and source refusal. The configuration lane includes preservation and frozen-axis failure; the obligation lane compiles 59 rows without discharging any obligation.
- Four archive readbacks: one published and one unresolved R004 output, R005 learning summary, R006 adoption plan. These are prior observations, not freshly invoked UGK, ACLab, Ultra, CMBA, or THR runtimes. The historical output register remains an informational observation; no new consumption permission is derived.
- Current-use route and dependent live activation explicitly held. No external effects, production grants, obligation discharge, or public release. The 14 original external holds remain intact. SemCrys, canonical representation admission, and Pippi/CCP current-use remain unbound.

## Run from a clean Git checkout

Use Python 3.9+, Git and Linux x86-64 for fresh native fixtures. Place the nine exact Turn 1 input files listed in `spec/source-lock.json` and the additional exact file `supplementary-r001(1).zip` in one input directory (the original uploaded name). No private donor archive is included in this repository. The code does not discover live deployments. Fresh fixture execution must be explicitly authorized. Do not treat execution as a sandbox.

```
python -B orchestrate.py discover
python -B -m unittest discover -s tests -v
python -B orchestrate.py plan --inputs /path/to/inputs --plan ../plan.json
python -B orchestrate.py run --inputs /path/to/inputs --plan ../plan.json --evidence ../evidence.json --authorize-fixture-execution
python -B orchestrate.py verify --inputs /path/to/inputs --plan ../plan.json --evidence ../evidence.json
python -B orchestrate.py explain --plan ../plan.json --evidence ../evidence.json compute/baseline
```

`verify` regenerates the plan and the fresh direct executable bytes, replays CCO and UCM read-only/pure source computations and hosted references, decodes recorded native captures, and recomputes correspondence and occurrence commitments. It does not reexecute native ELF or external effects, nor establish independent authenticity of the original execution. `explain` is unverified readback only. The new budgets include input bounds, provider runtime limits, subprocess timeouts and post-return capture size checks. They do not impose OS memory limits or provide process isolation/security. The run processes exact finite pinned inputs; arbitrary user payloads and external dispatch are not supported. Turn 3 is the fresh integrated journal lifecycle with actual governance and learning invocation. This turn is the routing foundation.
