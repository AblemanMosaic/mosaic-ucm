# LLVM carry-addition review target (not a patch)

Proposed identity: `(x xor y) + ((x and y) << 1)` → `x+y` for defined scalar modular i32 values. Bind to CGRE occurrence `carry_add_1` and actual solver query in the transfer atlas. The three carry-family paths are one underlying opportunity, not three discoveries.

Source review target: `llvm/lib/Transforms/InstCombine/InstCombineAddSub.cpp`, notably `visitAdd`; see https://github.com/llvm/llvm-project/blob/main/llvm/lib/Transforms/InstCombine/InstCombineAddSub.cpp . This is an upstream source **locator**, not an authenticated checkout or a verified insertion location. No native patch is supplied/applied. The installed LLVM 20.1.8 InstCombine pass can be observed on `carry-add.ll`; Clang 17 is another independent tool-version observation, not a current LLVM source qualification.

A candidate matcher would match scalar `i32`, plain add, XOR of the same two SSA values in either order, and shift by constant one of AND of those same operands in either order. Start with a conservative restriction to proven defined, non-poison input values and unflagged add/shift, and one-use intermediates for profitability. Construct an unflagged modular add. The input-domain proof does **not** establish LLVM refinement under poison/undef, freeze, overflow flags, vectors, or nontrivial dominance. Investigate those with Alive2 and source-native regression machinery before changing LLVM. No assumption that InstCombine currently lacks the rule in main or all releases.

Potential source qualification: obtain exact official LLVM source archive/commit; authenticate it; inspect existing InstCombine and target combines; reproduce with that rebuilt `opt`; develop actual matcher against exact APIs; run `llvm-lit` focused tests and full relevant regression suites; perform Alive2 checks for the supported LLVM domain; measure compile and execution impact and inspect regressions. Only then prepare independently reviewed upstream submission.

References: MLIR arithmetic semantics https://mlir.llvm.org/docs/Dialects/ArithOps/ ; LLVM source locator above. These are current public documentation references, not pinned source bytes.
