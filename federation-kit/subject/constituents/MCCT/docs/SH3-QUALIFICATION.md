# SH3: diverse bootstrap, realization improvement and qualification

**MCCT 0.8.0a1 / R001 / builder candidate / INFORMATION_ONLY / authority_effect NONE / g0 CLOSED.** Independent disposition and release authority remain HELD. The three-turn program establishes scoped self-hosting of the single-module bounded arena compiler, not self-hosting of every MCCT research surface or MosaiCOS. The native ABI and resource profile remain the SH2 ABI. No profile expansion or inherited source-semantic change is intended.

## Native compiler variants

| Variant | Actual HLIR source | Selection posture |
|---|---|---|
| `baseline` | `fixtures/selfhost2/native_compiler.hlir` | Exact prior fixed point, rollback |
| `compact` | `fixtures/selfhost3/native_compiler.hlir` | Selected in the local compiler-ELF SIZE investigation, opt-in only |
| `prefix_eager` | `fixtures/selfhost3/prefix_eager.hlir` | Experimental, packs first eight bytes after scanning each atom |
| `prefix_scan` | `fixtures/selfhost3/prefix_scan.hlir` | Experimental, packs during scanning |

The compact change is confined to the `const` encoding rule in the native compiler. For an unsigned value no larger than 2^32-1, write a 32-bit register immediate (including the appropriate REX.B for high registers). On x86-64 this zero-extends to the full destination register. Otherwise retain the full 64-bit immediate encoding. The instruction form does not modify flags; the allocator and fixup machinery still uses actual emitted lengths. This is a manually derived candidate, not a new CGRE-discovered identity. The Z3 query is about zero-extension of the encoded value, not a full proof of machine-code emission or the compiler. The exact prefix candidates additionally retain the original length check and a byte-by-byte suffix comparison after byte eight; the packed prefix is an exact representation, not a hash. The 48 finite-length bit-vector queries verify that equality relation for lengths 1–48, conditional on encoding. They do not prove scanner validity. Long common-prefix locals, parameters, functions, regions and fields plus differing lengths are exercised in source fixtures. The primitive queries and negative/neutral timing measurements remain in private evidence. Neither cache variant is claimed faster. No production selection or universal performance claim follows from local RSC SIZE selection.

## Diverse bootstrap method

For each variant, the direct Python emitter compiles the actual HLIR compiler source into a native seed. It emits a second compiler from that same source; generations 2, 3, 4 must be identical complete ELF bytes. For BASELINE and COMPACT there is also a separately implemented typed-IR-to-C witness (`mosaic_mcct/selfhost3/diverse.py`). Its lowering sequences each expression through unsigned temporaries, preserves guard and statement evaluation order, and uses bounded static arenas and checked libc stream operations. GCC and Clang compile that C source; each resulting seed compiles the actual HLIR compiler source and must produce the exact native fixed point, as well as its typed projection. Neither seed contains the compiled native output as input data. Both compiler sources are also rebuilt by the other native compiler and converge on the respective self-compiled bytes on the next occurrence. All executed native artifacts are freshly generated from reviewed local fixtures, never run from archived evidence.

This is diversity of implementation/lowering and toolchain, **not** a complete diverse-double-compilation security proof: the diverse C emitter shares the Python reference parser, the two conventional witness compilers share host/OS and source assumptions, and all variants originate with the same HLIR design. C witness seeds may use libc/dynamic loading; the self-compiled native generations do not. A fixed point can preserve defects. The shared parser, conventional tool binary identities, execution environment, compilation command, source identities, actual outputs and nonclaims are retained. The diverse seed route is qualification-only; ordinary native rebuild uses no C, conventional compiler, assembler, linker, libc or Python once a native compiler exists.

## Ordinary campaign and replay

```sh
python -B VERIFY.py
python -B -m unittest discover -s tests -q
python -B tools/replay-sh3.py --private "$PRIVATE" --parent-history "$HISTORY07" --z3 "$Z3" --work ../sh3-work --out ../sh3-evidence
python -B tools/verify-sh3-evidence.py ../sh3-evidence --z3 "$Z3"
```

`PRIVATE` is exact Batch A private inputs ZIP (see dependency/history lock); `HISTORY07` is exact 0.7.0a1 history. Required prepared witnesses: Linux x86-64 host with sufficient stack, Python, GCC, Clang, GNU objdump, Z3 shared library, exact UCM/Jnana pins. Native tools are launched with PATH `/nonexistent`. The passive verifier does not execute stored ELF. The solver replay is optional but must be explicit to count; reconstructs formula not proof certificate. Full campaign stores compilation calls, artifact identities, type projection comparison, 59 exact parent application bytes, fresh fixtures, expected and observed outcomes, independent C witness translation, four variant outputs, bootstrap convergence, proof query results, MCRM and actual UCM AMCAS/RSC/Tessera contracts. `summary.json` excludes host timing; local timings include process launch and stream I/O, nine alternating repetitions per common source and variant. No claim of timing reproducibility. Do not interpret ordinary controls as adversarial qualification.

## Operator quick start (emission, then separately authorized execution)

```sh
python -B tools/mcct.py sh3-seed --variant compact --out ../seed
chmod u+x ../seed/compiler.elf
../seed/compiler.elf < fixtures/selfhost3/native_compiler.hlir > ../g2.tmp
chmod u+x ../g2.tmp
../g2.tmp < fixtures/selfhost3/native_compiler.hlir > ../g3.tmp
cmp ../g2.tmp ../g3.tmp
../g3.tmp < fixtures/selfhost3/ascii_upper_stream.hlir > ../upper.tmp
```

Check exit statuses before publishing generated files; these example steps are not an authorization. Emission commands never execute the artifact. Use fresh directories, stage output and explicitly authorize reviewed source/execution. A later I/O failure can leave partial output. Default `sh2-seed` remains exact predecessor. `sh3-seed` requires explicit variant. Keep the baseline and compiler sources for rollback.

## Independent review and release

Use `docs/SH3-INDEPENDENT-REVIEW.md`, `docs/MOSAiCOS-RECEIVER.md`, `docs/RELEASE-GATES.md`, `spec/selfhost3-abi.json`, `spec/sh3-qualification-gates.json`. Private history is not public distribution. No new workbench license has been selected. Canonical MCIR/CEIR admission, full multi-profile MCCT and substrate self-hosting, independent qualification, physical target execution, live UGK mediation, GCC source bootstrap and public release remain held.
