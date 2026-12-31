# Qualification orchestration

UCM v0.1 r037 provides one neutral protocol for applications that need to run a
bounded qualification campaign without giving UCM authority over the
application, host, resource, or release. It was generalized from a MARA/ReaEQ
candidate and is deliberately usable by unrelated applications.

## The six surfaces

1. `BUILD_QUALIFICATION_RUN_CONTRACT` fixes the lane and version, acceptance
   case, direct closure check, subject/fixture/runner roots, exact case
   denominator, dependency graph, validators, resource keys, effect budgets,
   and authority ceiling.
2. `BUILD_QUALIFICATION_RUN_LEASE` verifies a domain-separated Ed25519 lease
   acquisition receipt from the exact authority pinned by the contract. The
   lease covers the entire run through restoration and sealing.
3. `BUILD_QUALIFICATION_CASE_RESULT` accepts only a domain-separated,
   Ed25519-signed verdict from the validator key pinned for that case. Caller
   outcome labels are not accepted.
4. `EVALUATE_QUALIFICATION_RUN` recomputes coverage and dependency readiness.
   An `UNKNOWN mutation` requires reconciliation without redispatch; observations
   require fresh observation; pure cases may be recomputed.
5. `SEAL_QUALIFICATION_RESULT` requires the complete exact denominator, local
   PASS, an unexpired whole-run lease, source/environment/custody roots, and
   exact time evidence.
6. `PREPARE_QUALIFICATION_CAMPAIGN_ADVANCE` requires a signed lease-terminal
   receipt proving resource release and fixture restoration. It prepares a
   compare-predecessors/atomic-commit proposal; it does not write or authorize.

The library module is `ucm.qualification_orchestration`. The stable ABI uses
the same six uppercase surface names. The CLI projection is:

```text
ucm qualification-build contract REQUEST.json CONTRACT.json
ucm qualification-build lease REQUEST.json LEASE.json
ucm qualification-build case-result REQUEST.json RESULT.json
ucm qualification-build evaluate REQUEST.json EVALUATION.json
ucm qualification-build seal REQUEST.json SEAL.json
ucm qualification-build advance REQUEST.json PROPOSAL.json
```

All builders are pure computation. They do not acquire leases, run validators,
dispatch effects, restore fixtures, write campaign state, qualify a release,
or grant acceptance. Those actions remain with externally selected providers
and, where effectful, the UCM Operational Gateway G1/G2/G3 path.

## Evidence scope and requalification

Three additional pure surfaces connect the Dependency and Evidence Graph to a
qualification lane without creating another runner or cache:

1. `BUILD_EVIDENCE_SCOPE_PROFILE` binds the exact subject plus separate
   component commitments for runtime/effects, protocols/schemas, adapters,
   tests, validators, packaging/CI/docs, and external dependencies.  State,
   semantic, governance, and environment commitments remain separate.
2. `BUILD_CLAIM_DEPENDENCY_MAP` maps every claim in the fixed denominator to
   its transitive component closure, validator, environment, operation class,
   and any immutable raw evidence that may be revalidated.
3. `EVALUATE_REQUALIFICATION_IMPACT` compares two profiles and emits exactly
   one disposition per claim: retain, revalidate raw evidence, rerun a pure
   check, refresh an observation, hold an effectful case for a newly
   authorized lane, or require full qualification.

The impact request supplies exactly one current-freshness row for every claim
that declares freshness. `FRESH` and `STALE` bind an evidence root;
`UNKNOWN` is explicit and has no invented root. Stale or unknown evidence
cannot be retained or used for validator-only revalidation.

Every changed byte still creates a new artifact identity.  A subordinate claim
is invalidated only when its complete declared closure changes.  An incomplete
closure, changed component denominator, changed jurisdiction/policy, or changed
profile contract fails closed into full qualification.  The impact record never
executes a case or authorizes an effect.

The CLI projection is:

```text
ucm qualification-build scope-profile REQUEST.json PROFILE.json
ucm qualification-build claim-map REQUEST.json CLAIMS.json
ucm qualification-build impact REQUEST.json IMPACT.json
```

Impact-scoped development does not shrink the final release denominator.
Before an expensive final campaign, the candidate must be frozen and carry a
review-saturation root.  A release candidate still requires a complete fresh
qualification decision over every claim.  "Fresh" may mean revalidating
immutable raw evidence with the pinned current validator; it never means
blindly trusting a cache or redispatching an uncertain effect.

## Agent loop

At work selection, first search for an existing lane rather than authoring a
new runner. Bind the lane root and acceptance case in the P/PPI turn opening.
Build the contract and acquire the externally signed lease. Execute only the
next dependency-ready case through the application's authorized runner. Import
the pinned validator's signed verdict, build the case result, and reevaluate.
On `UNKNOWN` mutation, reconcile the original operation instance and never
redispatch. Seal only at complete local PASS. Release resources, restore the
fixture, import the signed terminal receipt, and only then prepare campaign
advance.

## Claim boundary

`PASS_LOCAL_SINGLE_HOST` means the exact cases supplied to this contract have
signed passing validator verdicts on one declared environment. It is not
independent review, cross-platform qualification, product acceptance,
publication permission, or authority. Every record remains
`INFORMATION_ONLY`, authority effect `NONE`, real A5 false, and G0 closed.

