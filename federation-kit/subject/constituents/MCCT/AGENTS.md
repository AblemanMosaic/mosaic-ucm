# Agent contract

Use `python -B tools/mcct.py discover` and `spec/abi.json`. Start with `VERIFY.py`, keep output outside the source tree, and bind exact optional source inputs only for declared operations. Preserve `INFORMATION_ONLY`, `authority_effect NONE`, `g0 CLOSED`. Do not infer independent admission from passing tests, source pins, native RSC selection, or MCRM correspondence. Do not run adversarial campaigns without explicit operator direction. Pippi's independent CCP binding remains held. Preserve predecessor archive bytes and failed/held evidence. No publication, deployment, source patch application or dependency redistribution without separate authorization.

Structured profile: see `spec/structured-abi.json` and `docs/STRUCTURED-HLIR.md`. Use `hlir2-*` operations; do not silently reinterpret structured declarations as legacy DAG input. Canonical MCIR/CEIR and effectful execution remain held.

Turn 2: `docs/NATIVE-STRUCTURED.md` describes the new bounded stack/direct ELF profile. Use `hlir2-compile-direct` and `hlir2-emit-executable`; the latter creates a fixture executable but does not authorize external execution. UGK fixture-only evidence is not a live grant; no self-founding or production effects.

Turn 3: see `docs/PORTABLE-APPLICATIONS.md`. `hlir2-compile-portable` emits only by default; supplying values explicitly requests a local witness (actual x86 on Linux, modeled ARM). `hlir2-emit-upper-app` only writes executable bytes. No activation, live capability grant, or D8 replaceability. Do not execute historic binaries merely because archived.

Turn 4: see `docs/BOOTSTRAP.md` and `spec/bootstrap-abi.json`. Native encoder and chain compiler are closed record profiles. Emission does not authorize execution. Do not promote resolved instruction encoding into general self-hosting. Independent review remains held; use `docs/INDEPENDENT-REVIEW.md`.

SH1: use `sh1-*` and `spec/selfhost-abi.json`, `docs/SELFHOSTING.md`. Separate arena profile; not admitted MCIR/CEIR. Local emission only; no automatic execution. Native syntax tree/symbol/label components do not confer full self-hosting, semantic equivalence or authority. Live UGK and general UCL projection remain held. Preserve prior source and history bytes.

SH2: see `docs/NATIVE-SELFHOST-COMPILER.md` and `spec/selfhost2-abi.json`. Native compiler accepts actual single-module HLIR text and emits executable bytes or typed inspection records. `sh2-seed` only emits the initial compiler. Scope the observed native fixed point to the bounded arena compiler; full research ecosystem self-hosting, independent qualification, publication, MCIR/CEIR admission and live effects remain held. Never treat a compiler-generated binary or receipt as authorization to execute it.

SH3: use `sh3-seed --variant` only with an explicit variant. `docs/SH3-QUALIFICATION.md` and `spec/selfhost3-abi.json` define scoped native convergence, diverse seed and optimization boundaries. Actual UCM SIZE choice is local evidence, not adoption. See `docs/MOSAiCOS-RECEIVER.md`; no active MosaiCOS change, live grant, canonical admission, universal correctness or release authority. Keep private history separate.

SS1: see `docs/SUBSTRATE-SELFHOSTING.md`, `spec/substrate1-abi.json`, `spec/substrate1-source-surfaces.json`. Native SHA and canonical UCLN I64 receiver are bounded candidates. Expected result and independently established source/digest binding remain caller obligations; no native canonicalization, full UCL-SH or authority transfer. Execute only separately authorized newly generated scratch artifacts. Do not run archived binaries. Preserve no-live-UGK, MCIR/CEIR held and private dependency custody.

## SS2 migration boundary
Use exact donor validators and source pins. The native tools consume typed projections only; they do not grant authority. Do not imply full UCL-SH, CGRE runtime, canonical MCIR/CEIR, Tessera proof or live UGK. Replay fresh native tools, never archived executables. See docs/SUBSTRATE2-MODELING.md.

## SS3 integrated receiver
Use `substrate3-inventory`, `substrate3-plan`, `substrate3-preflight` and explicitly authorized `substrate3-replay`. Do not infer equivalence from concrete result correspondence or authority from the evidence fold. Actual UGK fixture checkpoints only; no production deployment. Use `docs/LOCAL-INTEGRATION.md`; no archived binary execution.

## Maturity Turn 1
The proposed normative HLIR semantics is `docs/HLIR-SEMANTICS.md`; the independent source-tree interpreter `mcct_semantics/reference.py` must not import the inherited parser/evaluator or compiler. Use `tools/hlir-witness.py discover` and `spec/witness-abi.json`. Disagreements are holds, never majority decisions or automatic admission. SH3 evidence v2 separates stable subject and correspondence roots from host occurrence evidence; preserve v1 records. No adversarial campaigns. Git clean export is the source manifest boundary. Companion archives are separately pinned, not source payload. Keep reviewer and supplementary host-identifying input private and outside Git. No live S4b access or execution.

## Maturity Turn 2
Read `docs/MATURITY2-RECEIPT-SHADOW.md` and `spec/maturity2-abi.json`. Use `tools/receipt-shadow.py discover` and explicitly authorized `tools/replay-maturity2.py`. Never include raw host receipts or supplementary archive in Git or public releases. The native commitment/stream/linkage receivers are bounded computational candidates. Preserve distinct root profiles, the held consumed-permit join, historical trust anchors and recorded-candidate claim ceiling. No live host access or key use, no new grants or Atlas admission. The native RSC preference is for component call count, not a deployment decision.

## Maturity Turn 3 R001 starter
Read `docs/MATURITY3-GENERAL-HLIR.md` and `spec/maturity3-abi.json`; use `python -B tools/hlir-general.py discover`. New profile is separate from all historical HLIR profiles. Checked source objects, linker, bounded region refs/recursion and transitional C compilation are proposals. Tree witness shares the frontend; no independent source semantics, direct general ISA lowering, full receipt migration, live effects, canonical admission or expanded self-hosting asserted. Only fresh explicitly authorized scratch executions; no raw private receipts in evidence/source. Preserve all prior manifests and source exports externally for exact historical replay.

## Maturity Turn 3 R002
Read `docs/MATURITY3-R002.md` and `spec/maturity3r2-abi.json`. Use `python -B tools/hlir-general-v2.py discover`. Separate v2 profile with structural records, bounded while, staged byte output, separate source oracle and raw ASCII JSON application. Conventional native C compilation is transitional, not direct general lowering. Preserve private input custody and prior holds, run only fresh scratch artifacts with opt-in; no adversarial campaigns, no live effects, publication or admission. Use exact older exports for historical verification.

## Maturity Turn 3 R004
Read `docs/MATURITY3-R004.md` and `spec/maturity3r4-abi.json`; use `python -B tools/hlir-whole-journal.py discover`. Explicit larger v2 resource envelope; default limits unchanged. Whole-journal native bounded canonical validation and commitment only; no incremental streaming, full schema validation, authority, activation or independent admission. Preserve split and source witnesses, O024 UNKNOWN and open obligations, host performance tradeoffs and private inputs. Fresh scratch only, no adversarial campaigns, no archive binary execution.

## Maturity Turn 4 R003
Use `python -B tools/hlir-object-bootstrap.py discover` and `spec/maturity4r3-abi.json`; see `docs/MATURITY4-R003.md`. Native source-complete local binary objects and cross-module links, not canonical MCIR or self-hosted native lowering. Native linking trusts exact fresh object-builder output; use hosted `receive` for external object correspondence. Frame is byte transport only, not authority. Preserve the aggregate input refusal, resource findings, historical source/evidence and separate private custody. Use clean Git exports for inventory verification. No adversarial campaign, live effects, remote publication, arbitrary archived binary execution or independent admission.

## Maturity Turn 4 R005
Use `python -B tools/hlir-trust-root.py discover`, `spec/maturity4r5-abi.json` and `docs/MATURITY4-R005.md`. Keep the separate source-seed import boundary and the R004 fixed-point pins. Reproduce using fresh authorized fixtures only, never archived binaries. The independent source oracle and C runtime are diverse implementation witnesses, not independent organizational acceptance. The native template remains shared. Static runtime inspection does not confer sandbox or effect authority. Preserve independent trusted-parent assessment, local acceptance, canonical admission and Turn 5 admission holds. No adversarial campaign, private input redistribution, live effects or remote publication.

## Maturity Turn 6 R001
Use `python -B tools/hlir-native-substrate.py discover`, `spec/maturity6r1-abi.json` and `docs/MATURITY6-R001.md`. Local binary I64 VM and fixed SS3 fixture coordinator, no native full CGRE/UGK, arbitrary foreign object admission, real grant or publication. Compare exact r049 donor source and unchanged legacy native VM/RSC. Do not conflate the output digest with CMBA/THR or governance receipt. Preserve original source/occurrence boundaries, independent review and portability holds. Private supplementary archive outside source/evidence; only source donor and public fixed fixtures used. Fresh scratch execution opt-in only; no adversarial campaigns.
