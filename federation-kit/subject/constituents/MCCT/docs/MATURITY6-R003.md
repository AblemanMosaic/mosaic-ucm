# MCCT maturity 6 R003 — native obligation and constraint receivers

Standing INFORMATION_ONLY; authority effect NONE; g0 CLOSED. No live grants, no obligation discharge. This candidate descends from Turn 6 R002, leaving its eight-module I64 graph application intact. The R002 native backend request was only 67 bytes under the existing 524288-byte compiler input ceiling. R003 deliberately composes two separate executable receivers instead of appending more code to that image or increasing the compiler ceiling. This addresses this integration slice, not arbitrary large-scale separate linking.

## Computational contracts

- `constraint.hlir`: bounded typed RSC projection; checks all six donor predicates (EQUALS, NOT_EQUALS, IN, RANGE, REQUIRES, FORBIDS_COMBINATION), separates advisory/hard outcomes, computes before/after admissibility, changed axes, frozen-axis violations and configuration preservation according to the donor trace definition. Boolean, enum, signed integer, seed and root values use per-axis encodings; the pinned donor validates source domains and both configurations first. It also emits hard-obligation membership, not a proof.
- `obligation.hlir`: compiles AMCAS row descriptors into canonical JSON obligations, sorts full prefixed IDs lexicographically, excludes NOT_APPLICABLE rows, preserves conditional vs required and evidence flags, and computes SHA256 of canonical capability/effect/acceptance source rows using the existing HLIR SHA module. CM1 rows retain their declared root. The typed source adapter is trusted to bind row metadata to the source; the native wire validates its local spans, limits, categories and IDs, not the whole AMCAS contract.
- `model.py`: hosted source projection, independent wire reference and composition of the complete UCL/Tessera projection and AMCAS compiled IR from the validated source and actual native outputs. Full IR assembly and root computation remain hosted. The original donor's `validate_contract`, `validate_configuration`, `trace_preservation`, `project_to_ucl_tessera`, `compile_contract` are used separately as witnesses. No donor compiled IR is used as an assembly template.
- `ucl_witness.py`: translates actual source predicate terms to a pure UCL-SH module using original values (not the native integer wire encoding), compares the pinned donor's two compilers, and executes the checks with the pinned UCL-SH VM. This is a hosted adapter and actual UCL-SH execution witness, not native migration of the whole UCL-SH language.

A preservation result is only the configuration-level donor trace: admissible after-state and no change to frozen axes. It is not preservation of arbitrary computational behavior. The UCL/Tessera projection explicitly retains the donor's NOT_A_COMPILATION, NOT_A_PRESERVATION_PROOF and NOT_TARGET_EXECUTION limitations. AMCAS obligation generation does not satisfy those obligations. The native receiver cannot confer authority, including for the effect fixture whose ceiling is NONE.

## Reproduction

Use a clean Git export and output outside source. The supplementary archive is pinned; only its verified donor source subtree is extracted temporarily, not receipts. Do not execute archived binaries. `qualify` builds fresh direct, GCC, Clang and reconstructed-native executables, compares complete outputs against the reference/donor, and compiles both portable targets for selected instruction-model cases. Full parent AMCAS cases are native-host investigations; selected smaller cases also exercise both interpreters and models. `verify` regenerates source-bound host ELF and C sources, checks portable action/plan/ELF relationships, and replays donor, interpretation/model and composition results without launching archived ELF binaries. Physical targets, independent acceptance, full UCL-SH/AMCAS migration, CGRE search and UGK mediation remain held. No adversarial campaign.

```sh
python -B VERIFY.py
python -B -m unittest discover -s tests -v
python -B tools/hlir-substrate-obligations.py discover
python -B tools/hlir-substrate-obligations.py qualify --out ../t6r3-evidence \
  --supplementary /private/supplementary-r001.zip --authorize-fixture-execution
python -B tools/hlir-substrate-obligations.py verify --evidence ../t6r3-evidence \
  --supplementary /private/supplementary-r001.zip
```

`pack --lane obligation --contract contracts/amcas-contract.json --supplementary ... --out ../request.bin` uses the original donor validator before generating the typed packet. The constraint lane additionally takes `--before` and `--after` JSON configurations. `build --lane constraint|obligation --out ../build` emits only. `reference --lane ... --wire ...` evaluates the local wire reference. Exact source pins, layouts and ceilings: `spec/maturity6r3-abi.json`.
