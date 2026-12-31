# Batch C — deterministic agent reasoning

## Hypothesis and boundary

An agent can delegate a finite, explicitly authored reasoning problem to a deterministic service, receive proof and closure evidence, and distinguish positive support, explicit refutation, conflict, missing support and budget exhaustion. Neither a checked result nor a digest establishes the truth of the authored premises, real-world completeness, authorization, or correctness of an LLM's interpretation of natural language. No external effects. No automatic translation from prose, no admission to UCM/CEIR, no upstream CGRE changes. The program's directions 2, 4, 6 remain deferred.

## Signed Horn IR

The problem schema is `contracts/reasoning-problem.schema.json`; the certificate schema is `contracts/reasoning-certificate.schema.json`. Runtime checks add canonical order, distinct identifiers, membership and exact integer requirements beyond JSON Schema. Atom names are ASCII identifiers. Each atom `p` has two independent signed literals `p` and `!p`. Rules are monotone conjunctions `if -> then`; an empty premise is unconditional. There is no negation-as-failure, disjunctive head, classical explosion, retraction or arbitrary first-order reasoning. Facts and rules are supplied by the caller. Query atoms are declared before execution. Limits: 16 atoms (32 signed literals), 64 rules, 8 premises per rule, 8 queries, 1–4096 scans. A complete result is the least fixed point of the declared monotone system, not the truth of its atoms in the world.

The producer scans rules in lexical ID order, charges every inspected rule, adds each newly enabled conclusion once, and terminates only after a whole unchanged pass (or immediately for an empty rule roster). At cutoff the partial proof is retained; all verdicts are HELD_BUDGET even if the currently observed signs would seem decisive. More scans require a new pinned problem. The separate CGRE search budget must not be substituted to bypass that boundary.

| Positive derived | Negative derived | Complete verdict |
|---|---|---|
| yes | no | SUPPORTED |
| no | yes | REFUTED |
| yes | yes | CONFLICT |
| no | no | UNDETERMINED |

These are local derivability verdicts. A complete UNDETERMINED is not an external fact of ignorance or a proof of negation. REFUTED means explicit negative derivability without positive derivability in this particular closure. A contradictory pair does not imply unrelated claims. Budget exhaustion is operational, not an additional truth value.

## Evidence and checks

`reason-solve` emits a canonical problem-bound proof ledger: rule, signed conclusion, scan number, known set, work counter, completion and answers. `reason-verify` independently checks every derivation, closure of the final set, exact schedule and all verdicts. For completeness: induction on valid proof steps shows the known set is contained in the least closed set; containment of facts and closure under every rule shows the opposite inclusion. Exact work replay is a distinct cost from checking the mathematical proof and closure. Held proofs establish only their checked prefix. SHA-256 pins use the existing ACLab canonical JSON serialization; they are content identifiers, not signatures or grants.

`reason-compile` lowers the signed Horn IR into **actual pinned CGRE standalone graph rewrite** executable semantics. For every signed literal, a unique marker is either absent or present; each enabled rule preserves all present premise markers and replaces its conclusion's absent marker with a present marker. Self-premise rules that cannot add a new literal are omitted. A separate constant anchor is an execution protocol goal sentinel, not proof of the query. The decoder checks the final full marker multiset and applied event roster. `reason-execute` compiles a checked proof into matched actions, runs and replays the actual reference or explicit pinned native CGRE engine, and checks exact final correspondence. `reason-plan` conducts a separate CGRE search for a named signed literal; GOAL_FOUND requires execution and replay, NO_PATH_IN_DECLARED_GRAPH requires complete search, INCOMPLETE is held. The CGRE bounds are distinct (512 states, 100000 matches, at most 33 steps). A successful plan is not a scan-budget verdict. Local Python compilation and replay are still used; no claim of fully native end-to-end agent reasoning.

`reason-session` is a deterministic, hash-chained finite command sequence. Commands: derive once, verify once, ask a declared query after verification. A call budget 1–16 bounds the processed prefix (maximum 32 submitted commands); an unprocessed suffix is explicitly held. This is a finite dialogue protocol, not an autonomous LLM or durable cross-process session. Repeated queries reuse the checked closure, not fresh deductions. A checked held answer remains held. Unknown operations and out-of-scope queries are refused. All results use authority_effect NONE.

## Qualification design (predeclared roster)

36 authored synthetic cases: four domains (compiler, systems, agent, optimization) each with eight logical shapes, plus four boundary cases. Label variants are related, not independent real-world observations. Complete closure compared with exhaustive enumeration of all Boolean valuations of independent signed literals; the intersection of satisfying models is the least model. Partial known sets must be subsets of that unbounded oracle; the scan-budget hold remains the required answer. The conventional solver uses the same sorted scan budget without proof construction. All 36 certificates, executions, and bounded dialogues are checked. Native plans are compared against Python on every positive/negative query for conjunctive, explicit-negative and conflict cases (48 signed goals per compiler). Exact results, not just final verdicts, must match. Rebuild both compilers from the pinned archive; CTest and source tests remain separate. No timing comparison proves general superiority.

## Model comparison protocol

`tools/run_reason_models.py` fixes a three-arm paired schedule before calls:

- A_DIRECT: same problem, no tool output.
- B_CONVENTIONAL_TOOL: same problem + conventional bounded forward-chaining result.
- C_VERIFIED_TOOL: same problem + checked certificate and verification result.

All arms get the same instruction, output shape, generation cap, seed and context configuration. Tool arms differ in context, so input tokens are **not** matched and must be measured. The model is asked for exact verdicts plus a certificate root for arm C only. Root copying is a reference-link test, not evidence that the model verified a proof. Score exact query counts, full-case correctness, unsupported definitive answers, format validity and evidence references separately. Record failures, missing cells, latency and observed prompt/completion token counters; never impute tokens from prompt bytes. Tool construction and verification times are separately measured. No response-dependent retries or hidden arm substitution. This is a one-shot controlled context comparison, not an interactive tool-calling or fine-tuning trial. The bounded session protocol is exercised separately.

The host court runs scripted pipeline controls (fact lookup, conventional tool copy, checked tool copy), not language models. They establish plumbing and scoring only. A real model experiment requires the operator's explicitly configured local Ollama endpoint and installed model, and remains unrun until actual provider records are returned. Use an isolated offline local server under operator control, disable cloud use, record exact model digest, runtime, configuration and hardware separately; the API's response fields are local observations, not independent attestation. Schedule and responses belong outside source.

```sh
python -B tools/run_batch_c.py --cgre-zip /path/Mosaic_CGRE_0.3.0a1_Core_Source.zip --work ../cgre-c-gcc --output ../c-evidence-gcc --cc gcc
python -B tools/run_batch_c.py --cgre-zip /path/Mosaic_CGRE_0.3.0a1_Core_Source.zip --work ../cgre-c-clang --output ../c-evidence-clang --cc clang
python -B tools/run_reason_models.py --model qwen3-coder:30b --output ../c-dry --dry-run
# Explicit operator action on a local model server; remove --dry-run and choose a fresh directory.
python -B tools/run_reason_models.py --model qwen3-coder:30b --output ../c-model-results
python -B tools/summarize_reason_models.py ../c-model-results --manifest-root <root-printed-by-runner>
```

All commands use out-of-source directories. CGRE must come from the exact pinned archive. Standalone Python reasoning/verification requires no CGRE, model server or network. For native execution via CLI provide `--engine` and `--engine-sha256`; expected pins must come from trusted custody. Standalone lowering is not canonical CEIR. Integration, cross-platform acceptance, real systems cases, real LLM comparison and independent external admission remain held.
