# SS2 — Native constitutional modeling primitives

Release candidate 0.10.0a1; INFORMATION_ONLY, authority effect NONE. This turn extends the exact 0.9.0a1 core. It does not admit canonical MCIR or CEIR, discharge AMCAS obligations, replace donor governance, authorize live effects, or license public distribution. All predecessor archives remain separate evidence/history.

## Computational migration

| Native component | Pinned reference | Retained boundary |
|---|---|---|
| canonical.hlir | UCL-SH/UCL-OP canonical bytes; CGRE canonical; SemCrys legend canonical; UGK canonical_json | typed tree transport, shared signed-I64/Unicode subset, not raw JSON parsing or a common semantic authority |
| ucl_lower.hlir | UCM native_core.py validation/lowering | upstream complete source validation; expected-result predicate separate from lowered UCLN; not full UCL-SH |
| rsc.hlir | UCM realization.py validation, selection, trace and projection | upstream schema and canonical hash ranking, supported typed axes and validated normalized rows only |
| graph.hlir | CGRE runtime.py rewrite and native_rel.py/cgrk_rel.c | caller supplies validated explicit match; upstream runtime owns guard/authority/search/receipt semantics |

The native RSC result includes hard obligation membership, changed and frozen-axis masks. The receiver reassembles the upstream Tessera projection and checks its canonical bytes and digest. This is not a general preservation proof. Four large I64 source records fall outside the serializer's per-container bound; their exact lowering and execution nevertheless pass. No widening of the old compiler profile or silent replacement of semantic identity.

The tools are HLIR sources under `fixtures/substrate2/`. The optional development-only `.authoring` files and renderer produce those exact sources. Neither the renderer nor Python participates in compiling those HLIR sources after the native seed has been established. The compiled tools are static Linux x86-64 executables using the inherited bounded stream runtime. Typed projection adapters remain Python; this is not complete substrate self-hosting. A process's output is untrusted until bound and evaluated; CLI decoders are not independent proof or receipt admission.

## Local build and receiver operation

Extract the core in its own directory. Verify before use. Keep outputs outside the source tree. Explicitly authorize local execution of freshly generated executables; do not run archived witness binaries.

```sh
python -B VERIFY.py
python -B tools/mcct.py substrate2-inventory
python -B tools/mcct.py sh3-seed --variant compact --out ../seed
chmod +x ../seed/compiler.elf
../seed/compiler.elf < ../seed/compiler.hlir > ../compiler.elf
chmod +x ../compiler.elf
for name in canonical ucl_lower rsc graph; do
  ../compiler.elf < fixtures/substrate2/$name.hlir > ../$name.elf || exit 1
  chmod +x ../$name.elf
done
```

Example canonical source request (`request.json`): `{"profile":"CGRE","value":{"z":"café","a":1}}`. Then:

```sh
python -B tools/mcct.py substrate2-pack --kind canonical --request request.json --out ../request
../canonical.elf < ../request/request.bin > ../canonical.bin
```

The `pack` command never runs the native tool. It records the raw request hash, typed wire hash and binding hash. Keep these together with the emitted bytes and process status. For `ucl_lower` submit `{"program": <upstream validated Native Core program>}`; for `rsc` submit `{"contract": ..., "candidates": [...]}`. Both require the pinned private archive and an unused dependency work directory (`--private ... --work ...`). For `graph` submit `{"graph": ..., "instructions": ..., "match": ...}` derived from a validated upstream occurrence; the packer does not grant authority to perform a rewrite. Use `substrate2-decode --kind rsc|graph --binding ../request/binding.json --result result.bin` for the bounded decoded value. Verify the receipt and binding against the authorized source before interpreting the result. UGK's domain-separated commitments require the original domain prefix and separator; do not use a plain canonical digest as an orchestration commitment.

For UCLN execution, carry the upstream source root, expected result, exact projection and external expected projection digest. Native code/body hash checks do not replace authorization. Use SS1 `substrate1-pack` and `substrate1-decode` with the expected result. The native tool does not infer that predicate from the projection.

## Exact replay and passive verification

`PRIVATE` is the original MCCT-BATCH-A-R001-PRIVATE-INPUTS.zip (reconstructed with the SS1 recovery tool from the exact nested predecessor history if needed), `PARENT` is the exact 0.9.0a1 evidence/history zip, `GRAPH` is the exact Batch E staged replay zip contained in older nested history. All three are pinned; no automatic downloads. On Linux x86-64 with Python, gcc, clang and objdump installed:

```sh
python -B tools/render-substrate2.py --check
python -B -m unittest discover -s tests -q
python -B tools/replay-substrate2.py --private "$PRIVATE" --parent-history "$PARENT" --graph-evidence "$GRAPH" --work ../fresh-work --out ../fresh-out
python -B tools/verify-substrate2-evidence.py ../fresh-out --private "$PRIVATE" --parent-history "$PARENT" --graph-evidence "$GRAPH" --work ../passive-work
```

The fresh run builds two native compiler generations, both new and SS1 native components, and fresh CGRE C witness libraries. The historical Batch E occurrence requests are evaluated through the actual pinned CGRE runtime with the new rewrite callback. The passive tool reconstructs reference results, bindings, projection bytes, case denominators, typed compiler traces and correspondence roots; it does not execute archived native artifacts or C witness libraries. Stored witness outputs are evidence, not fresh execution. Keep history private.

## Turn 3 handoff

Integrate the scoped tools through explicit receivers, retain original validators and kernel authority, and independently qualify the exact contracts on the persistent local MosaiCOS installation. Recover the full authoritative MCIR/CEIR source closure before any representation admission; current Jnana readiness remains blocked. General UCL-SH compilation/VM, full CGRE search/runtime, full native canonical source parsing, AMCAS governance, production UGK mediation and full substrate self-hosting remain outstanding. Preserve rollback by pinning predecessor realizations. No active MosaiCOS changes in SS2.
