# Turn 3 R005 — reusable journal workspace and selectable observation

Standing INFORMATION_ONLY, authority_effect NONE, g0 CLOSED. Research source-export successor to R004, not a live upgrade. No external effects or adversarial campaign authorized.

## Computational contract

The established HLIR region v2 frontend, independent source oracle, checked-IR evaluator, C lowering, direct x86-64 backend and runtime are unchanged. Five new HLIR modules in `fixtures/maturity3r5` realize the journal application. A row-local raw-byte buffer (8194 cells), node table (49158 cells), decoded-string table (8193 cells), and serialization scratch (8192 cells) are reused. Only the current row's node slots are cleared; parser access is bounded by the current row length. The SHA-256 work vectors are reused, with separate body and whole-journal hash states and a 64-byte incremental block buffer. Packed traversal state replaces per-iteration record allocation. Both entry points use a fixed 17 allocations, including the staged output and record handles. The plain heap ceiling is 600000 cells; the observe ceiling is 1130000 cells. Neither is a resident-memory measurement.

The input domain remains R004's bounded ASCII canonical LF journal, zero-root genesis, maximum 524288 bytes, 8192 bytes per row, 256 rows. Plain output is the exact validated input followed by LE64 row count, 32-byte SHA-256 of the entire input, 32-byte terminal root. Observe output appends one frame per row, in sequence order: LE64 canonical event-body length, exact canonical event-body bytes (event_root excluded). No extra frame is emitted in plain mode. Semantic refusal stages no output; OS partial write remains an environmental failure. The stdin/stdout ABI still buffers the complete request and staged response. Incremental hash computation is not true incremental I/O, nor a general free/ownership system. UTF-8 expansion, UCL-OP validation, signatures, permit-namespace relation and UGK admission remain held.

## Qualification

Run from a freshly extracted core, with output paths outside it. Python -B prevents cache changes. GCC and Clang are conventional witnesses, not dependencies of direct ELF generation. Exact supplementary and Ultra archives are optional; absence holds recorded-journal qualification/selection or Atlas investigation. No private journal or event-body bytes are saved in evidence; the recorded observations contain only lengths, digests and comparison outcomes. Keep derived private evidence under private custody.

```sh
python -B VERIFY.py
python -B -m unittest discover -s tests -v
python -B tools/hlir-reusable-journal.py discover
python -B tools/hlir-reusable-journal.py build --mode plain --out ../plain-build
python -B tools/hlir-reusable-journal.py build --mode observe --out ../observe-build
python -B tools/hlir-reusable-journal.py qualify --out ../r005-local --supplementary /private/supplementary-r001.zip --ultra /approved/Mosaic_Computational_Ultra_Core_0.1.0a1.zip --authorize-fixture-execution
python -B tools/hlir-reusable-journal.py verify --evidence ../r005-local --supplementary /private/supplementary-r001.zip --ultra /approved/Mosaic_Computational_Ultra_Core_0.1.0a1.zip
```

Fixed ordinary roster: inherited 17 synthetic cases and optional recorded S4b journal plus 7 added fixtures (5 final SHA-block boundary lengths, mixed row shapes, near-input-limit journal). Each case runs in both output modes, with direct native/GCC/Clang; selected cases additionally run independent source oracle and checked IR. Full private source-oracle execution is not claimed. R004 is compared in the plain mode except the new near-input-ceiling fixture (its different memory envelope has not been qualified for that case). Retained split R003 is rebuilt, not executed from the historical archive; successful common-domain cases use both full and projected event-body entry points. Observe traces are verified byte-for-byte before reduction to row lengths/digests. Evidence has subject, correspondence, occurrence commitments; passive replay validates input pins, expected outcomes, semantic subset, comparisons, direct fragments and ELF bytes, C source, measurement reductions and donor records. It does not rerun archived binaries or independently establish the historical execution event. No admissibility by builder assertion.

Measurements use three alternating four-lane rounds, separate worker for each sample, fresh native process invocation plus normalization, excluding compilation and worker startup. Plain R004/R005 pair shares an output ABI; observation pair compares split versus fused under the extended ABI. Memory reserve is not RSS. RSC compares only same plain ABI, using actual r049 donor and freshly built inherited native RSC; process count, elapsed time and reservation are separate preferences. O024 screen can be evaluated with the scoped intermediate-observation fact only if the recorded comparisons pass. Screen TRUE is not discharge of O024.P01 or O024.P02, independent admission, release mutation or a guarantee about all possible observations. The Ultra Legend remains read-only.

## Next gate

Complete native bounded streaming I/O with explicit effect/refusal/commit semantics, or declare the staged bounded ABI sufficient for the scoped general-purpose compiler bootstrap. Turn 4 must retain the old compiler and C witnesses while implementing an independently checkable general-HLIR compiler in HLIR. R005 does not imply full Turn 3 closure or Turn 4 completion.
