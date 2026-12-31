# Turn 8 R001 — Native composition, obligation routing and measured-byte accounting

Turn 7 migrated scheduling. Turn 8 adds a separate, HLIR-authored composition kernel with 16 closed operation routes (including the two CCO query subroutes), exact projection masks, typed-observation versus external-decision routing, a cumulative unsigned input/output byte ledger, and a link-frame ceiling predicate. All 13 source-qualified CCO projection addresses are checked by the adapter before numeric projection. Exact source identities, JSON serialization, provider measurement and cryptographic hashing remain hosted. The kernel checks equality of length and digest words; the adapter separately checks exact typed canonical bytes. This is not proof discharge or authenticated evidence. The fixed plan is reconstructed from pinned inputs; arbitrary foreign plans are not admitted.

Every operation is preflighted before any provider is dispatched. Provider-side `GuardedDispatcher` interprets the same HLIR ledger before each admitted measured input, then checks the returned row charge. The native supervisor executes the compiled composition kernel for preflight, link ceiling, settlement replay and observation comparisons; its provider worker uses the interpreted ledger. The inherited dispatcher still performs its own input, output and cooperative deadline checks. Output construction happens before its length can be checked; uninstrumented allocation, filesystem I/O and wall-clock preemption are not established. The kernel does not create an effect grant. The two external operations remain held by the Turn 7 scheduler. This is not a security sandbox or full native federation closure.

From `federation/` of the full distribution, in fresh processes and with scratch directories outside the sealed distribution:

```sh
python -I -S -B composition_federation.py discover
python -I -S -B composition_federation.py run --kernel hosted --workload link-frame --ceiling 1412 --out ../scratch/low --authorize-fixture-execution
python -I -S -B composition_federation.py run --kernel hosted --workload link-frame --ceiling 1413 --out ../scratch/high --authorize-fixture-execution
python -I -S -B composition_federation.py verify --out ../scratch/high
python -I -S -B composition_federation.py run --kernel hosted --workload recorded-lifecycle --inputs /private/hosted-inputs --out ../scratch/hosted --authorize-fixture-execution
python -B composition_federation.py run --kernel native --workload recorded-lifecycle --inputs /private/hosted-inputs --build ../scratch/build --out ../scratch/native --authorize-fixture-execution
python -I -S -B composition_federation.py verify --inputs /private/hosted-inputs --out ../scratch/native
```

The native lane needs authorized Linux x86-64, shell tools, GCC and Clang for fresh construction and witnesses. The hosted lane needs no subprocesses or third-party modules. No automatic fallback. The unchanged Turn 6 hosted-input archive is required only for the recorded lifecycle. Private review only; all 14 external holds and historical unresolved effect remain. Actual AI-platform acceptance, full native provider migration and independent release acceptance are not established.
