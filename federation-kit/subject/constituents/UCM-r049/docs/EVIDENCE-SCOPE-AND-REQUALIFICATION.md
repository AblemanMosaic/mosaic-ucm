# Evidence scope and requalification

`EVIDENCE_SCOPE_AND_REQUALIFICATION_DISCIPLINE` connects UCM's Dependency and
Evidence Graph to qualification orchestration. It prevents a small change from
causing unrelated expensive campaigns while refusing to preserve evidence when
the dependency closure is incomplete.

The governing rule is:

> Every byte change creates a new artifact identity. A prior claim may retain
> evidence only when its complete declared dependency closure is unchanged.

This is not a cache and does not weaken final qualification. A release candidate
still requires the full declared denominator. An impact record is a work plan,
not qualification, acceptance, authority, publication permission, or proof that
a check ran.

## Three records

1. **Evidence-scope profile** — partitions one exact subject into runtime and
   effects, protocols and schemas, adapters, tests, validators, packaging/CI/docs,
   and external dependencies. Every component carries separate exact-state,
   semantic, governance, and environment commitments.
2. **Claim-dependency map** — binds every qualification claim and case to its
   complete transitive component closure, environment, validator, retained raw
   evidence, operation class, and freshness policy.
3. **Requalification impact** — compares two profiles, preserves the claim
   denominator, and assigns a typed disposition to every claim.

The dispositions are `RETAIN`, `REVALIDATE_RAW_EVIDENCE`, `RERUN_PURE_CHECK`,
`REFRESH_OBSERVATION`, `EFFECTFUL_CASE_HELD_FOR_AUTHORIZED_LANE`, and
`FULL_QUALIFICATION`. A validator-only change can revalidate retained raw
evidence only when the claim explicitly allows it. A changed mutation dependency
never causes automatic replay. Unknown closure, denominator drift, or a changed
profile, policy, or jurisdiction fails closed to full qualification.

Every claim that requires freshness also has exactly one current freshness row.
`FRESH` and `STALE` bind an external freshness-evidence root; `UNKNOWN` carries
no invented root. A stale or unknown pure claim reruns, an observation refreshes,
and a mutation remains held for a fresh authorized lane. Closure equality alone
can therefore never preserve expired evidence.

## Ownership

- The Dependency and Evidence Graph supplies exact impact and closure semantics.
- P/PPI selects and explains lifecycle work and injects this rule at work,
  transition, and release-planning boundaries.
- An application adapter, such as MMC, maps its files and subsystems into the
  neutral component roles. The adapter does not change UCM semantics.
- Qualification orchestration fixes cases, validators, leases, and results.
- UGK and the Operational Gateway continue to govern capabilities and effects.
- THR keeps state, meaning, governance, locality, and receipt commitments
  separately addressable.

## Public use

The pure writer aids are available through the ABI and CLI:

```text
ucm qualification-build scope-profile REQUEST.json PROFILE.json
ucm qualification-build claim-map REQUEST.json CLAIMS.json
ucm qualification-build impact REQUEST.json IMPACT.json
```

The deterministic two-consumer examples under `examples/requalification-scope/`
show an MMC packaging-only change and a UCM validator-only change. The first
retains runtime and effect claims while rerunning packaging custody. The second
revalidates claims with retained raw evidence, reruns pure claims, and grants no
effect authority. Run `python tools/build_requalification_scope_r038_demo.py
--check` to verify the checked-in projections without executing application or
effect code.

Standing remains `INFORMATION_ONLY`; authority effect remains `NONE`; real A5 is
false; G0 is closed.
