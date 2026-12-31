# Substrate self-hosting program — SS1 of three (0.9.0a1)

Builder candidate, INFORMATION_ONLY, authority_effect NONE, g0 CLOSED. This is a bounded migration experiment, not a release or substitution of the upstream authority. The 0.8.0a1 arena compiler and its previous realization paths remain unchanged.

## Three delivery boundaries

1. **SS1 (this delivery):** bind exact representation/compute dependencies, identify reusable primitive boundaries, deliver SHA-256 and the complete *closed* UCM Native Core I64 opcode profile as HLIR-native candidates. Reproduce canonical UCLN projections and compare actual execution with exact source references. Record holds on canonical MCIR/CEIR and live effects.
2. **SS2:** investigate native canonical serialization for the separately pinned profiles, native UCL authoring/validation and execution beyond I64, bounded Tessera obligation preservation, RSC predicates, and CGRE graph operations. Bind authoritative MCIR/CEIR source when provided/recovered. Do not invent replacements. Choose tractable slices and test original/reference equivalence; retain explicit holds rather than claim all subsystems are ported.
3. **SS3:** compose the resulting substrate capabilities through explicit contracts; investigate UGK receipt/effect boundaries and actual native integration in fixture scopes, compiler/substrate reconstruction and local MosaiCOS receiver. Preserve independent admission and physical hardware gates. Local repository, current source pins, exact build environment, user-authorized activation and independent qualification are the enduring integration jurisdiction.

## Source and authority

`spec/substrate1-source-surfaces.json` binds exact files from the pinned UCM r036, CGRE 0.3.0a1, Jnana Stage D M6, UGK r178 and SemCrys snapshots. `tools/replay-substrate1.py` binds actual archive bytes from the exact Batch A private input archive and runs upstream integrity checks. UCM and CGRE complete manifests are checked. Jnana verifies declared manifest entries and imports only the existing scoped modules. UGK archive and invariants pins are checked; full conformance is not rerun. SemCrys archive matches the existing CGRE pin, and its actual package payload integrity verifier is invoked. Historical copies and current local deployments must not be confused. No new canonical MCIR/CEIR compiler source closure recovered; native Jnana readiness/gap evaluation retains the hold. `UCL-SH`, `UCL-OP`, CGRE, UGK, SemCrys have distinct encoding/domain contracts. The source inventory is a migration register, not a new authority.

## Implementations

* `sha256.hlir`: standard SHA-256 over raw input bytes, 128 KiB ceiling; native 32-byte digest output. Hashing only, **not** native JSON canonicalization, signature verification, authentication, or cryptographic module certification. Standard SHA-256 constants (also present in the Apache-2.0 pinned UCM native C source). The generated HLIR is the compilation input. `*.authoring` and `tools/render-substrate1.py` are development-only conveniences; `--check` reproduces exact source. No Python helper in native tool compilation/execution after native compiler exists.
* `ucl_native_i64.hlir`: consumes the canonical `.ucln` wire bytes produced by actual `ucm.native_core.lower_native_program`, preceded by the expected 32-byte projection digest, compares SHA256 commitments, parses header, registers, bounds, code, trailer and evaluates the 18 closed opcodes. Signed I64 is represented by two's complement u64 with explicit overflow guards and sign/magnitude division. This is a stricter canonical-wire candidate, not every noncanonical spelling accidentally accepted by the C text reader. Program-level effects are absent; the stream envelope is separately bounded. All declared instruction/register/stack/step ceilings retained. One-byte VM refusal and 49-byte success format are **receiver-local**, not upstream C JSON/stdout ABI. `decode_result` checks digest, step range and optional expected result. CLI requires expected result. Source expected-result metadata is not in upstream UCLN projection. Two valid program objects can lower to identical wire bytes while differing in expected result; do not allow wire execution alone to discharge the source claim. Do not derive an allegedly independent digest from untrusted input and treat that as authentication. External caller must bind the independently established expectation. No native signing, authorization, or production live UGK.

## Ordinary replay

```sh
python -B VERIFY.py
python -B tools/render-substrate1.py --check
python -B -m unittest discover -s tests -q
python -B tools/replay-substrate1.py --private "$PRIVATE" --parent-history "$HISTORY08" --work ../ss1-work --out ../ss1-evidence
python -B tools/verify-substrate1-evidence.py ../ss1-evidence --private "$PRIVATE" --parent-history "$HISTORY08" --work ../ss1-passive-work
```

Prepared Linux x86-64, sufficient stack, Python, GCC, Clang, GNU objdump, exact private Batch A input ZIP and 0.8.0a1 history. Witness compilers only compile the unmodified historical UCM C implementation for comparison. The actual self-hosted compact compiler is regenerated from its HLIR source, native stages 2 and 3 compared to exact parent, then both compile both substrate tools. Executed tools are locally generated, never executed from archived evidence. The candidate is compared to upstream Python and both C builds on the same fixture program roots, `.ucln` bytes, return values, exact step counts and refusal codes. Envelope controls check no output on refusal; exact upstream C reason preserved separately rather than inventing equivalent HLIR exit codes. MCRM observes serialized outcome transcripts. Actual AMCAS/RSC/Tessera projection creates requirements, not proof or admission. Passive verification replays pinned Python reference and canonical source projections without executing archived ELF. No adversarial campaign. No universal VM correctness, SHA formal proof or general resource-limit adequacy claim.

## Local receiver

```sh
python -B tools/mcct.py sh3-seed --variant compact --out ../seed
# Review locally generated seed before authorized scratch execution.
chmod u+x ../seed/compiler.elf
../seed/compiler.elf < fixtures/selfhost3/native_compiler.hlir > ../compiler.tmp && chmod u+x ../compiler.tmp
../compiler.tmp < fixtures/substrate1/sha256.hlir > ../sha.tmp && chmod u+x ../sha.tmp
../compiler.tmp < fixtures/substrate1/ucl_native_i64.hlir > ../vm.tmp && chmod u+x ../vm.tmp
```

`sha.tmp` reads raw bytes and writes binary digest. `vm.tmp` receives raw commitment + exact canonical UCLN text and emits the ABI in `spec/substrate1-abi.json`. The CLI can construct the bounded request given an externally pinned digest and decode/compare the result given expected source value; neither operation authorizes execution. Normal native compilation/execution can work without Python after compiler seed exists. Authoring/validation and canonicalization remain reference implementations; the Python convenience adapter is not part of the actual native VM execution. Use fresh output paths, check statuses and stage publication; OS output failure can leave partial data. No deployment or replacement of CGSOS, UGK or UCM.

**Predecessor preservation:** earlier archives stay immutable in the separate private history archive. Source delta binds exact predecessor manifest and all added/modified paths. No license choice or public redistribution authorization.

If only the cumulative archive is available, extract the exact `0.8.0a1` predecessor history member from the `0.9.0a1` history, verify its pin, then run `python -B tools/recover-substrate-inputs.py --parent-history "$HISTORY08" --out ../private-recovery`. This traverses only the expected nested predecessor members and verifies each exact ZIP against the core history lock. It recovers the original private inputs ZIP without executing any of its contents. Keep it private.

The one-byte VM refusal has no embedded digest; bind refusals to the exact executable/request/response occurrence externally, just as for the historical C process. A successful result's echoed digest is an association check, not proof of trusted execution or authentication. Production receivers must enforce their independent source and execution-authority contracts.

## SS2 successor
The bounded native canonical serializer, I64 lowerer, RSC evaluator and matched CGRE rewrite receiver are now delivered. See [SS2 modeling](SUBSTRATE2-MODELING.md) for exact boundaries and replay.
