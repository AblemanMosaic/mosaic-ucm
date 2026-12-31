# Turn 6 R001 — Native bounded computational substrate coordinator

`INFORMATION_ONLY`; authority effect `NONE`; `g0 CLOSED`. R008 is the predecessor. Turn 4 independent acceptance and physical target acceptance remain held. No adversarial campaign or live effects.

## Actual computational closure

The `i64vm` module implements all 18 instructions of the closed UCM Native Core I64 profile over a local binary request. It uses unsigned bit patterns to represent signed values, checks overflow before accepting results, implements signed quotient/remainder with bounded unsigned long division, enforces stack/register/control-flow bounds, and distinguishes VM refusals from HLIR execution holds. The VM's `run` assumes its code was checked by `valid` or built by the fixed coordinator; no arbitrary foreign-object admission. Registers are request-local and may be mutated; there is no external effect. A legal million-step source contract does not imply enough HLIR fuel for every legal program. The existing arena UCLN receiver remains intact.

The `coord` module composes the I64 engine with the unchanged HLIR SHA module. Its `MCCTCO01` request is precisely the original SS3 fixture domain. It constructs the baseline and fixed deletion candidate itself, evaluates both under the same declared step ceiling, records raw outcomes separately from expectation mismatch, computes the actual UCLN projection lengths for this domain, applies baseline-success and expectation preservation before preference, and emits a staged diagnostic record. The `compute` and `publish` fixture flags are fixture controls only, not authority. The domain-separated output digest binds the exact request and result words. This is not an UGK receipt, CMBA commitment, signature, THR revision, or actual publication. No new MCIR/CEIR claim.

The original SS3 CGRE occurrence used a closed chain graph, an original donor runtime, actual native matched rewrite, and a receiver that reconstructed a program from the resulting graph. Here the native coordinator specializes only that fixed proposed deletion. The original runtime is not invoked, and no general CGRE search/guard/occurrence or authority is inferred. The real r049 UCM validator/reference VM, RSC selector, and Tessera projection are independent-of-this-implementation donor witnesses. The earlier arena VM and RSC are freshly compiled through the historical compact fixed point. The donor expectation mismatch is distinct from VM refusal. The Tessera projection is not proof or independent discharge. No actual UGK occurrence in this revision. Original SS3 path remains available.

## Qualification

The fixed corpus is the inherited 1,163 VM fixtures (including the one-million-step boundary), 43 SS3 cases, and 11 ordinary wire refusal controls. The builder uses four fresh x64 lanes: the reconstructed native compiler, historical direct emitter, GCC and Clang. The separately implemented source and checked-IR interpreters and portable instruction models cover the selected cases specified by `model.roster`; this is not full physical target coverage. Portable images are constructed through the R007 five-stage compilation route. R008's accelerated model shares the byte decoder and is a model, not an ISA or hardware proof. The pinned supplementary kit's source is extracted into a temporary location and verified against its manifest; only donor source is used, not private receipts or live state. Donor output is computed exclusively from the public fixed fixtures. Evidence keeps a separate subject, correspondence, occurrence and inventory. The passive verifier rechecks the donor source, expected values, actual recorded result comparisons, interpreter/model replay, and compilation wire relationships without launching archived executables. Conventional and native execution records are recorded builder observations, not independently established by passive inspection. Reviewers must rerun fresh qualification.

```sh
python -B VERIFY.py
python -B -m unittest discover -s tests -v
python -B tools/hlir-native-substrate.py discover
python -B tools/hlir-native-substrate.py qualify --out ../t6r1-evidence --supplementary /private/supplementary-r001.zip --authorize-fixture-execution
python -B tools/hlir-native-substrate.py verify --evidence ../t6r1-evidence --supplementary /private/supplementary-r001.zip
```

`build` is emission only. `pack-vm` and `pack-co` construct local typed byte requests; `reference` executes the independent pure Python computational reference. See `spec/maturity6r1-abi.json`. Outputs must be outside source. Qualification requires Linux x86-64, Python, GCC, Clang and the R008 model build dependency libcrypto. No archived ELF or library is executed. Qualification and native seed construction are distinct from ordinary native runtime execution. The new coordinator needs only its emitted executable and the bounded binary request in ordinary execution.

## Next integration milestones

1. **R002 — source-to-VM and rewrite generalization:** native source validator and full UCLN projection/binding, migrate actual CGRE bounded occurrence matching and graph validation with pinned donor, retain search and guards as explicit obligations; widen RSC selection only with exact correspondence.
2. **R003 — UCL/Tessera/AMCAS:** native UCL-SH compiler and VM receiver slices, checked constraint projection and explicit obligations, compare actual donor contracts and source-qualified MCIR/CEIR correspondences; no local self-admission.
3. **R004 — UGK-governed integration:** actual pinned UGK conformance fixture operations, receipt-before-effect, refusal/recovery and staged publication. Separate computational result, capability grant, occurrence and evidence. No live deployment without separate operator and external approval.
4. **R005 — learning and lineage:** actual Ultra/ACLab query/feedback, bind CMBA/THR or retain explicit holds, navigable lineage and negative observations. No authoritative Legend mutation.
5. **R006 — MosaiCOS receiver and release gate:** run the bounded workload with actual current local receiver/source identities, rollback and version sovereignty, independent target and trust-root acceptance, license/public evidence review. No automatic activation or public release.

These stages are proposed work sequencing, not discharged gates. Where possible batch related implementation and evidence work into substantial increments. Retain the R005/008 portability and C-subset holds; no need to repeat their completed builder experiments without a new dependency requirement.
