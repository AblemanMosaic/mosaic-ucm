# Maturity Turn 5 R007 — Native portable semantic-to-action lowering

Standing INFORMATION_ONLY; authority effect NONE; g0 CLOSED; Turn 4 independent acceptance HELD. No adversarial campaign, live effects, publication or foreign object admission.

## Computational boundary

The five HLIR modules under `fixtures/maturity5r7` consume the source-complete native linked-object representation of Turn 4 R003. `pwire` retains the R004 checked wire reader with a second target magic; `pdriver` measures stack frames and generates functions, entry and layout; `plower` traverses typed token-indexed expressions, including all 31 opcode families; `prt` generates the bounded Linux runtime as symbolic machine actions; `paout` assigns target registers, records and resolves symbolic action coordinates and stages the R006 action tape. The entire computational pipeline may run as five native stages (object, link, lowerer, encoder, finalizer), with opaque framing between stages. The existing x86-64 compiler builds the initial lowerer; the alternative emitters can still serve as seed builders and witnesses. The Python authoring helper deterministically generates the HLIR modules, using the historical runtime policy to generate dynamic action-producing HLIR source rather than encoded instruction words. It is not an ordinary compilation dependency. Its origin and shared runtime policy are common-mode dependencies.

The new lowerer uses token-relative slots and a separate 16-argument scratch area per frame, not the historical compact allocation strategy. Functions are emitted in source declaration order within the canonical module order. The resulting machine code and resource reservation need not match the older hosted emitter. Definedness, observable output and refusal are the bounded computational comparison. Frame sizes are measured before runtime generation; the stack allocation is explicitly bounded at 4 MiB and the total RW segment below 64 MiB. The runtime retains the R004 private stack argument ABI, zero-fill data, bounded staged I/O, memory accounting and three Linux syscall templates. This is not a native platform ABI for arbitrary foreign calls, or a security sandbox.

## Wire and custody

`MCCTGEN1` chooses AArch64; `MCCTGEN2` chooses RV64IM. Following the eight-byte magic, six little-endian u64 limits and the exact Turn 4 linked wire are unchanged. Only freshly constructed source-bound objects with external correspondence evidence are eligible. A syntactically valid foreign object is not authorized and is not fully rechecked by this lowerer. The output is the existing R006 `MCCTPA01` action tape; no instruction words in the input to the encoder. Ordinary I/O limits, computational resource holds, unsupported input and semantic refusals remain separate. No partial action tape on semantic refusal.

## Reproduction

Use a clean Git source export, Python 3.10+, GCC and Clang, Linux x86-64. Output paths must be outside the source tree. The campaign uses no private MosaiCOS input or archived executable execution.

```sh
python -B VERIFY.py
python -B -m unittest discover -s tests -v
python -B tools/hlir-portable-lower.py discover
python -B tools/hlir-portable-lower.py qualify --out ../r007-evidence --authorize-fixture-execution
python -B tools/hlir-portable-lower.py verify --evidence ../r007-evidence
```

Fresh x86-64 native object/link/backend reconstruct the lowerer and the encoder/finalizer, with exact historical x86 fixed-point comparisons. The fixed roster compiles the inherited application set, the portable encoder/finalizer and the lowerer itself. Actual outputs from the fresh native stages feed the next stage. The same lowerer source is realized through historical direct, GCC and Clang as additional witnesses; these share a checked frontend. The alternative target models execute the inherited R004 bounded ordinary application roster and attempt a complete source-to-same-target specimen through freshly generated target compiler stages. A model step ceiling is a model-resource hold, not semantic rejection. Passive replay checks source bindings and model execution, and independently reconstructs encoded plans and ELF bytes from recorded action bytes; it does not reexecute archived host binaries or independently rederive every action byte from source. Independent local review should repeat the fresh campaign.

`build-lowerer` emits a seed for a specified host without running it. `request` creates a reference source-bound input packet; native production framing uses the fresh object and linker outputs and the target magic. Only execute reviewed fixture inputs under separate explicit authorization. `tools/render-portable-lowerer-source.py OUTDIR` regenerates the five HLIR modules for byte comparison, not installation.

## Remaining gates

Physical ARM/RISC-V target execution and independent acceptance remain outstanding. The new HLIR lowering is not a proof of general source-to-machine equivalence. The compiler's target-native self-reconstruction must be exercised across all stage source sets, with actual target execution and independently witnessed convergence. Full Windows runtime, broader C migration, general streaming effects, arbitrary foreign object trust and live UGK mediation remain open. R007 does not admit MCIR or supersede prior evidence. No transition to Turn 6 solely on the basis of builder qualification.
