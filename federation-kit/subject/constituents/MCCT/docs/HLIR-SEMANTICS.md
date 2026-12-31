# HLIR computational reference semantics — maturity Turn 1, candidate revision 1

Standing: INFORMATION_ONLY; authority_effect NONE; g0 CLOSED. **Proposed normative specification**, subject to owner and independent review. Not a new canonical MCIR/CEIR language, a constitutional amendment, or a claim that all compiler implementations conform. The source of obligations is this versioned specification, not the optimized compiler. `mcct_semantics/reference.py` is a separately implemented executable interpretation of the rules below. It does not import compiler modules. Historical syntax/semantics documents and the local review supplied the initial scope; common interpretation risks remain. This document plus the executable rules are the candidate, not a claim of mathematical formal verification.

## 1. Subjects and judgments

Four existing profiles (no new expressiveness): `mcct.hlir.u32.pure.v1` (scalar), `mcct.hlir.structured.pure.v1` (structured), `mcct.hlir.selfhost.arena.v1` (arena), `mcct.hlir.selfhost.arena.sh2.v1` (arena extended). The two arena variants share semantics, differ in ceilings. `profile sh2` is the explicit source marker. A profile is part of identity. A raw source hash binds exact bytes; the reference syntax root binds normalized syntax and selected profile, not arbitrary equivalence of programs, author intent, standing or canonical MCIR. The normative candidate digest and reference implementation digest are bound separately.

Judgments: `parse_profile(bytes) -> syntax | SOURCE_REFUSED`; `check(profile, syntax) -> typed syntax | SOURCE_REFUSED`; `eval(typed syntax, input) -> outcome | INPUT_REFUSED | HELD`. Source refusal has no computational result. An execution refusal is a defined, observable language outcome, not C-style undefined behavior. External resource/time limits, tool errors, IO failures and unsupported features are separate witness dispositions, not evidence of source refusal or equivalence. All exact value comparisons require the same selected profile and input. A finite outcome match is not proof of all inputs.

## 2. Scalar profile

ASCII, tab/space/LF/CRLF only; bare CR refused. Blank lines and whole-line `#` comments ignored, line-edge whitespace stripped. Header `computation ID`, `profile mcct.hlir.u32.pure.v1`, `effects NONE`; then zero to two `input ID: u32` declarations; then `let ID: u32 = OP(ARGS)` bindings; final `return ID`. Names start lowercase ASCII, then lowercase letters, decimal digits or underscore, at most 32 characters. Unique IDs; inputs precede bindings; operands name earlier bindings; return identifies an existing node. All non-input nodes must be reachable from return via operands. Each graph contains 1–24 nodes; source max 16 KiB. `const` takes one canonical nonnegative decimal ≤2^32−1, `not` one operand, `add sub mul and or xor shl lshr udiv urem` two. All operands/result are u32. All declared input values must exist and be integers in `[0,2^32)` (Boolean is not integer at the interface).

Evaluate each binding in source order, even if another legal mathematical representation could avoid it. Unsigned add/sub/mul and bitwise complement use modulus 2^32. AND/OR/XOR are bitwise. Shifts require count <32, division/remainder require divisor nonzero; quotient is floor for nonnegative operands. Return `DEFINED(value)` or `UNDEFINED(SHIFT_RANGE|DIVISION_BY_ZERO)` at the first invalid operation. The historical name UNDEFINED is an explicit outcome envelope; it does not license arbitrary behavior. No effects. A translation may not erase an undefinedness outcome merely because its value is unused by an alternative mathematical expression.

## 3. Structured functional profile

ASCII S-expression tree. Semicolon begins a comment through LF; tokens are lowercase identifiers (up to 32 lexical characters) or canonical naturals (up to ten decimal digits), and parentheses. Binding identifiers max 31 characters, not reserved words. Source max 65,536 bytes, 20,000 tokens, 40 list levels. No multiple roots. Grammar below uses `*` for zero or more and `+` for one or more, not literal syntax:

```
(module ID (entry ID) (effects none) FN+)
(fn ID ((ID TYPE)*) TYPE (requires EXPR) (ensures EXPR) (body EXPR))
TYPE ::= u8 | u16 | u32 | bool | BASE x N
BASE ::= u8 | u16 | u32 | bool ; 1 <= N <= 32, no intervening spaces
EXPR ::= ID | true | false | (UINT NAT) | (cast UINT EXPR)
       | (BIN EXPR EXPR) | (not EXPR) | (bnot EXPR)
       | (let ID EXPR EXPR) | (if EXPR EXPR EXPR)
       | (fold ID ID NAT EXPR EXPR) | (vec TYPE EXPR+)
       | (get EXPR EXPR) | (set EXPR EXPR EXPR) | (call ID EXPR*)
```

At most 16 functions, 8 parameters/function; unique names in each namespace. Calls only to previously declared functions; entry can be any declared function. Lexical `let` and fold bindings cannot shadow existing bindings; fold names distinct. `result` is reserved for postcondition only. All branches, including unreachable branches and zero-count fold body, are checked. Pre/postconditions bool; body type equals declared return type; argument types match parameter types exactly. Types are fixed-width unsigned scalars and Boolean; vectors are immutable values, not references; no aliasing effect. No implicit conversions. Inputs must have exactly the named entry parameters and matching types/lengths. Boolean JSON inputs are actual Boolean, not integers. The result of `vec` is a value vector of exact declared element type and length. `get` requires u32 index and returns one element, `set` requires u32 index and matching element type and returns a new vector, leaving original unchanged.

Arithmetic `add sub mul udiv urem band bor bxor` accepts equal unsigned scalar types; modular arithmetic at result width. `bnot` same unsigned type; `cast` truncates/zero-extends only unsigned numeric types. `shl/lshr` take numeric left operand and **u32** count; check count < width of left. `lt` equal unsigned numeric types, returns bool; `eq` equal types including vectors, structural value comparison; `and/or/not` Boolean only. Except for `if`, `let`, `fold`, evaluation of operands is eager, strictly left-to-right. In particular Boolean `and/or` **do not short circuit**. `if` evaluates condition then only selected arm. `let` evaluates its initializer once then body. `fold` evaluates initial accumulator once, then step with index u32 from 0 through count−1, max count 32. Zero iterations leave initial value. `get/set` evaluate all operands before the index check; an earlier operand's refusal wins. A function evaluates precondition, then body, then postcondition with result bound; false precondition yields `PRECONDITION_<name>` and false postcondition `POSTCONDITION_<name>`. Any evaluation refusal propagates without producing a result. A refusal raised during the predicate itself remains that refusal (not false predicate). Out-of-range vector index gives `INDEX_RANGE`; divide/remainder by zero `DIVISION_BY_ZERO`; shift out of range `SHIFT_RANGE`. No host effects. Success `OK(value)`; otherwise `REFUSED(reason)`.

Static size: 4,096 expression nodes in module including declarations' predicates and bodies; each expression cost is 1 plus child costs, except conditional 1+condition+max(arms), fold 1+initializer+count*step, call 1+arguments+callee (pre+body+post), let 1+initializer+body. Function cost ≤100,000. Semantic cost is an expression-visit upper bound, not elapsed time or memory. Native ABI validation is a separate boundary (no arbitrary pointer validity assertion).

## 4. Mutable arena profiles SH1 / SH2

ASCII S-expressions, semicolon comments through LF. Only tab, LF, CR and ASCII printable characters. Lexical name max 48 chars; canonical naturals max 20 digits. Source max 131,072 bytes, tokens ≤40,000, nesting ≤80, typed expression+statement nodes ≤20,000. Native compiler transport has narrower limits (64 KiB source, its own token/tree/code and stack ceilings); a valid reference program can be unrepresentable by that realization. No conflation of compiler capability limits with language semantics.

```
(module ID [(profile sh2)] (entry ID) (fuel NAT) (effects bounded_stream)
        (input NAT) (output NAT) ARENA* FN+)
(arena ID NAT (record (ID TYPE)+))
(fn ID (params (ID TYPE)*) (locals (ID TYPE)*) (returns TYPE) BLOCK)
BLOCK ::= (block STMT*)
STMT ::= (assign ID EXPR) | (put REGION FIELD EXPR EXPR)
       | (if EXPR BLOCK BLOCK) | (while NAT EXPR BLOCK)
       | (require EXPR) | (return EXPR)
EXPR ::= ID | true | false | (UINT NAT) | (cast UINT EXPR)
       | (BIN EXPR EXPR) | (not EXPR) | (bnot EXPR)
       | (len input) | (cap REGION) | (get REGION FIELD EXPR) | (call ID EXPR*)
TYPE ::= u8 | u32 | u64 | bool
```

`UINT` is any numeric type in profile. Exact fixed type, no implicit conversion. Reserved identifiers include syntax keywords, operators, type names and `input`/`output`. Regions and functions have their own namespaces; local and parameter bindings unique within a function. Each named record has 1–16 unique fields. Declarations of arenas precede functions. Positive capacities; distinct region names. Entry must take no parameters and return u64. Functions call earlier declarations only, no recursion/dynamic dispatch. Each function ends in explicit top-level return; earlier returns terminate that invocation. Parameters copied as values; locals initially zero/false each invocation. Assignment may update a parameter or local, with unchanged type. Regions are globally shared within the invocation, disjoint from locals; no arbitrary addresses or references.

| Bound | SH1 | SH2 |
|---|---:|---:|
| Functions | 48 | 96 |
| Params per function | 6 | 6 |
| Locals per function | 64 | 64 |
| Capacity per region | 65,536 | 262,144 |
| Total cells (capacity × field count incl. input/output) | 131,072 | 600,000 |
| Declared fuel and per-loop limit | 1–5,000,000 | 1–150,000,000 |

`input` and `output` have the sole byte field u8. Input length may be less than capacity. Reject oversized input before computation (status 2, fuel 0). Input reads require index < logical length. Scratch/output reads and writes require index < region capacity; zero-initialized. All indices u64. Input never written. Bounds check on `put` occurs after evaluating index and **before evaluating value**, unlike structured functional `set`. Calls share all arenas and the global fuel, but not function-local variables. Arguments are eager left to right. Numeric/Boolean operations as above except shifts require count of **same type** as left operand; no vectors. Arithmetic results modular at width, explicit checks for division by zero and shift range. Unsigned ordering. Boolean `and/or` eager. `if` chooses one block. `while N cond body` evaluates condition before checking iteration limit, so a false condition after exactly N iterations succeeds. Each statement consumes 1 fuel unit before action; each while condition evaluation consumes another unit, including final false condition. If fuel is exhausted before the action/condition, refuse FUEL. The N+1st true loop condition refuses LOOP_LIMIT before executing body. `require` false refuses ASSERTION. Return from entry denotes output length; length > capacity refuses OUTPUT_LENGTH. Success publishes prefix of staged output, including untouched zero bytes; on computational refusal no output published. IO failure is a separate environmental occurrence; write failure may leave a prefix. Effect declaration models the two stream transfers and exit only, not a capability grant, production UGK mediation, process sandbox or arbitrary syscalls.

| Status | Reason |
|---:|---|
| 0 | OK |
| 2 | INPUT_LIMIT |
| 3 | IO_ERROR (external, never synthesized by pure interpreter) |
| 4 | BOUNDS |
| 6 | DIVISION_BY_ZERO |
| 7 | SHIFT_RANGE |
| 8 | FUEL |
| 9 | LOOP_LIMIT |
| 10 | ASSERTION (native compiler also uses 10 for source rejection: phase must be recorded) |
| 11 | OUTPUT_LENGTH |

The interpreter uses sparse zero-default field stores and explicit type checks; the inherited compiler uses physically allocated word cells. Those are different realizations of the same value model. Native stack limitations, process timeout, external instruction decoding, and CPU resource limits are not language fuel. The interpreter's independent host visit budget returns HELD, not fabricated FUEL. No general allocation, recursion, cross-module linking, floating point, concurrency or live effect semantics yet.

## 5. Decisions and open issues

- S1: Preserve existing per-profile evaluation order and definedness. Do not unify structured shifts and arena shifts, or functional set and arena put. No silent promotion of pure-u32 UNDEFINED to C undefined behavior.
- S2: Preserve the distinctions between source refusal, input refusal, computational refusal, host failure and witness hold. Native compiler resource/lexical differences are separate qualification issues. Native `inspect` is a compiler protocol, not a new expression form.
- S3: This reference is independently implemented, but derived from historical specifications and developer review; another reviewer must ratify meaning and construct a fresh corpus from this document. It is not a trust root by decree. Any new discrepancy creates a decision request. No adjustment of semantics merely to make native results agree.
- S4: Lexical acceptance at malformed ASCII control characters, exact native tokenizer ceilings and external stack bounds are explicit cross-implementation qualification gaps outside the ordinary tested corpus. Normalize only declared whitespace/comments, never rewrite source hash. Unicode identifiers are unsupported.
- S5: Authoritative MCIR/CEIR source closure remains held. UCM r049 is a separately pinned candidate. Neither the local tree syntax commitment nor the witness record is a canonical MCIR or CEIR artifact.

## 6. Witness governance

Every case binds exact source/profile, specification digest, reference implementation digest, input, typed observation and comparison. Each native lane binds its actual compiler/projection/artifact and its execution occurrence separately. Reference disagreement with any required witness is `WITNESS_DISAGREEMENT`; a missing required lane is HELD/UNSUPPORTED/environment failure, never PASS. Neither majority voting, lower cost, nor historical standing can waive a discrepancy. Keep exact evidence, minimize in a separate revision, assign the affected semantic rule, obtain a reviewed resolution, replay the original and minimized cases; only then propose revised standing. An undefined/refused outcome matching exactly is a legitimate bounded correspondence. An external C-subset lift must eventually classify C undefined, unspecified, implementation-defined, environmental and actual defined-domain divergence. Today the comparison service accepts such *externally supplied classification evidence* and holds; it is not a C UB detector. See `docs/WITNESS-SERVICE.md`.
