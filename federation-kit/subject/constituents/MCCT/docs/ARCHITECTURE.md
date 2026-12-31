# Consolidated architecture and boundaries

The original per-batch source archives are immutable history. Their active computational engines have been promoted into one import tree, retaining module names for compatibility but eliminating the chain of source ZIP extraction from the compiler. The B semantic graph and oracle are single-source. The D duplicate vendor copy is absent. Shared source contracts and profiles are installed once, common hashing/JSON helpers replace historical bind helpers, and one external dependency loader binds exact native dependencies. The `mosaic_mcct` package is the public facade. Historical replay campaign scripts, reports, repeated contract copies, diagnostic logs, raw compiler artifacts and raw proof transcripts are retained only in the evidence/history archive. Not all historical CLI aliases are ported: exact historical commands remain available from the original archives.

| Active module | Responsibility |
|---|---|
| mcct | Pure graph semantics, dual evaluator, seed catalogue |
| mcct_d | HLIR grammar and UCL/LLVM projections |
| mcct_e | Rewrite proposals, exact CGRE projection/recovery, Z3 interface |
| mcct_f | GCC GIMPLE lowering |
| mcct_g | Direct baseline ISA, independent local interpreter, ELF emitter, external encoding witnesses |
| mcct_h | COMPACT/FAST variants, actual UCM RSC selection |
| mcct_i | Reverse lift, symbolic comparison, ELF lineage and MCRM adapter |
| mcct_j | Actual MLIR canonicalize/CSE and restricted translator; Wasm region reader |
| mosaic_mcct | Unified ABI/CLI, dependency binding, workload catalogue, cache, native/conventional drivers, new K campaign |

The local graph is not renamed MCIR; the execution lowering is not admitted CEIR. UCM/AMCAS obligations remain unmodified, with 27 requirements and 59 emitted obligations unqualified by this builder. CM1 checks apply to the encoded graph contract, not universal source/binary correspondence. CM2 uses exact bytes and observed instruction counts, not predicted hardware latency. The native RSC contract is extended locally for each target and evidence-only axis, with no authority effect. Baseline remains available. Native GCC uses a distinct size-only local selector. Proof identity and cache identity are separate: the LRU caches only deterministic lowering bytes and private metadata copies, keyed by backend source fingerprint, graph bytes, target and variant; never caches proofs, measurements, admission or runtime observations.

Refactor compatibility is checked against exact J evidence: 89 graph rows × four direct targets, four whole objects, and two text projections. New workload experiments are separately identified. The new signed-digit candidate generator is bounded and not novel mathematics. CGRE agreement, symbolic equivalence in the encoded domain and measured preference are distinct gates; a solver result alone does not bypass a CGRE hold. All user-effectful operations are outside the pure profile; a memory-only line-count oracle and inherited effect design remain held for actual capability mediation.

Turn 2 adds `mosaic_mcct.hlir2.native`: bounded stack value slots, static function inlining, direct RISC-V encoding and ELF executable envelopes, explicit local memory and effect contracts, actual UGK fixture checkpoints and Jnana readiness/gap evidence. It preserves all prior pure and structured profiles; see `NATIVE-STRUCTURED.md`.

Turn 4 adds `mosaic_mcct.bootstrap`, two typed HLIR compiler kernels, a native stream envelope and a machine-operable record profile. The Python compiler remains stage 0; the actual x86 encoder reproduces its own RV64 region from resolved records and that region re-encodes itself in the local RV64 machine model. The native chain compiler selects fixed instruction templates from a finite semantic language. No native general parser, register allocator, assembler/linker replacement or full self-hosting claim.
