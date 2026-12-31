# MCCT maturity 6 R004 — UGK-mediated native substrate fixture

Standing INFORMATION_ONLY; authority effect NONE; g0 CLOSED. No live grants, no real A5, no production effect or external publication. This is the next Git successor to Turn 6 R003. It integrates rather than duplicates the existing native source/graph, constraint and obligation receivers. All previously established source and runtime ceilings remain unchanged.

## Jurisdictions and actual integration

- Computational source: R002 source validator, I64 VM and matched deletion, plus the R003 native constraint and AMCAS obligation-row receivers. Each is compiled afresh through the hosted direct emitter and the reconstructed native compiler. The source reference, pinned UCM r049 validator/projection/VM, and R003 donor constraint and obligation checks remain witnesses. An obligation row is not a discharged obligation.
- Authority: **actual pinned UGK r178** is recovered from the original private input archive with the existing `bind` source-pin workflow. A disposable charter is created using UGK's public development fixture key, in a new temporary directory. The fixture issuer records actual `AuthorityGrant` and `AuthorityDefeater` records through UGK's `joint_admission.ops`, and uses `reconstruct_authority` over the actual receipt prefix. The fixture runner is not a production authority. The roster is fixed in source, with predeclared finite grant parameters; it does not accept arbitrary code, paths, requests, grants, effects, current epochs, or caller-supplied success claims. The public fixture issuance surface and external caller gate are hosted and in-process; this is not a protected-op joint admission or a general UGK runtime replacement.
- Computation: a scoped `PURE` `test_checkpoint` calls the fresh native receivers only when actual receipt-backed authority is sufficient. A separate read-only SQLite connection observes the durable admission receipt before the callbacks. Native output must correspond to the declared expectation. Resource or source refusal is not equivalent to authority refusal. No native application can publish its own result.
- Publication: a separate authority position is reconstructed for a subject that commits exact request, expected output and native image identities. The publication gate also requires the native computational/configuration eligibility result and binds the prior compute success receipt. The local file creation is declared `EXTERNAL_REVERSIBLE`, not PURE or store-local; actual UGK `gate_admit` and `prepare` receipts are independently observed before writing. The fixed fixture provider exclusively creates a file in the new evidence directory, fsyncs the file and directory, and checks byte readback. Nothing is published outside that directory. The provider never repeats a forward effect. `output-register.json` distinguishes committed, recorded-reconciled and in-doubt bytes; only receipt-terminal-backed rows are fixture-consumable. This is not a proof of filesystem power-loss guarantees or an OS sandbox.
- Recovery: one ordinary confirmed-nonperformance fixture aborts before creation. Two controlled post-write exceptions produce orphan PREPAREs. The original orphan census is preserved, the receipt store is closed and reopened, then one case is observed under a separately recorded grant and a `PURE` checkpoint. The actual donor `reconcile_external_reversible_forward(... verified=False)` records the performed determination and external readback evidence reference. This is **recorded-grade**, not warrant-backed verified reconciliation, not a crash/reboot experiment, and not compensation or rollback. The second orphan remains held intentionally. No automatic retry, inference, or reexecution. A pure computation callback failure separately produces a structural abort. All controls are ordinary finite outcome tests, not an adversarial campaign.

The subject, correspondence and occurrence commitments are separate local hashes, not CMBA notarizations or THR lineage. The read-only replay regenerates the exact six application images without executing archived ELF files, reruns the pinned UCM source witnesses, copies the SQLite database to temporary storage and uses the donor receipt linkage and body verifiers. It reconstructs each gate's authority from its prior receipt prefix, checks its expected grant/defeater roster and stage references, checks admission/prepare observation records and terminal linkage, and verifies actual output bytes and unresolved orphans. The recorded visibility observations are builder evidence, not an independent execution replay of the historical callback. The one retained orphan is an expected control, not an overall claim of terminal completeness.

## Reproduction / custody

Use a clean Git export and a **new** evidence directory outside it. Private inputs are separately held and must match their inherited exact pins. Only the pinned donor source subtrees are used; private historical receipt bodies and original production keys are not executed or included. The development fixture genesis, including the public development private key file, remains temporary and is not packaged. Never use an existing deployment, live grant or archive executable. No physical alternative-target qualification in this revision.

```sh
python -B VERIFY.py
python -B -m unittest discover -s tests -v
python -B tools/hlir-governed-substrate.py discover
python -B tools/hlir-governed-substrate.py qualify \
  --out ../t6r4-evidence --supplementary /private/supplementary-r001.zip \
  --private /private/MCCT-BATCH-A-R001-PRIVATE-INPUTS.zip \
  --authorize-fixture-execution
python -B tools/hlir-governed-substrate.py verify \
  --evidence ../t6r4-evidence --supplementary /private/supplementary-r001.zip \
  --private /private/MCCT-BATCH-A-R001-PRIVATE-INPUTS.zip
```

A successful return is `PASS_WITH_RETAINED_FIXTURE_HOLD`, not clean production standing. Preserve `ugk.sqlite`, receipt JSON, case rows, output register and both orphan censuses together. No live admission, Pippi/CCP binding, native full UCL-SH/CGRE/UGK migration, independent trust-root disposition, physical target acceptance, or deployment permission. The next revision should receive the output register and exact occurrence commitments into actual Ultra/ACLab and CMBA/THR pathways rather than reclassify local hashes as authoritative lineage.

## Development disclosure

The first development occurrence completed native and UGK cases, including recovery; its passive verification failed `GRANT_ROSTER` because the verifier expected the recovery grant in per-case rather than occurrence order. The fix compares the exact grant roster by grant ID while independently replaying each authority position from the ordered prefix. The final receiver additionally binds antecedent receipts, uses a distinct read-only SQLite connection for before-callback observations, fsyncs the directory and emits the output register. The development occurrence is not part of the final qualification; it is not represented as a passing final replay. The sealed campaign must rebuild afresh and verify all cases.
