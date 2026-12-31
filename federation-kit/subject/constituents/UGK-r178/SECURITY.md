# Security Policy

## What UGK is and is not

UGK is a constitutional computing substrate — it makes governance *constitutive*
of operations by enforcing receipt-before-effect at the kernel level. It is not
a security product, an access-control system, or a cryptographic library.

Understanding the distinction matters for security assessment:

- **What UGK enforces:** that governed operations produce a receipt before
  executing, that the receipt chain is tamper-evident, and that authority is
  derived from admissibility under declared governance rules rather than from
  the presence of evidence.

- **What UGK does not enforce:** OS-level process isolation, network access
  controls, secret management, or the correctness of application-supplied
  gate functions.

The honest limits of UGK's governance closure are declared in
`CLASSIFIED_REMAINDERS` within the kernel itself:

```
CR-01: OS layer — OS does not provide receipt infrastructure
CR-02: Python runtime internals — CPython bytecode not receipted
CR-03: SQLite WAL layer — filesystem ops below SQLite not receipted
CR-04: effect() callable internals — opaque unless it also calls kernel.execute()
```

These are architectural declarations, not defects.


## v0.2.x adversarial-profile claim boundary

UGK v0.2.x provides a fail-closed adversarial-profile contract. This release-level claim means the
substrate can bind and verify hardened-provider identity, governed verifier admission, signed
environment evidence, canonicalization/bypass courts, synchronization, and evidence freshness. It
does **not** mean every deployment is adversarial-grade. Process isolation, network confinement,
filesystem posture, runtime identity, and signer-key custody are deployment-specific external
evidence and must be established for the concrete deployment whose assurance is being claimed.

## Cryptographic scope

UGK uses:
- **SHA-256** (Python stdlib `hashlib`) — for receipt chain hashing, CHC
  semantic hash computation, DKN identity derivation, and constitutional
  frame binding (`law_hash`, `LEGEND_HASH`)
- **Ed25519** (vendored zero-dependency implementation in `ugk/vendor/ed25519.py`)
  — for governor key generation, genesis seal signing, and warrant signing

The Ed25519 implementation is vendored for zero-dependency deployment. It is
a standard implementation and has not been modified for UGK.

Security assumptions: SHA-256 collision resistance and Ed25519 unforgeability
under standard cryptographic assumptions. If either primitive is broken, the
receipt chain's tamper-evidence guarantees degrade accordingly.

## Reporting a vulnerability

If you discover a security issue in UGK — including implementation bugs in the
vendored Ed25519, incorrect hash computations, receipt chain bypass paths, or
authority escalation through the warrant or will systems — please report it
privately before disclosure.

**Contact:** ableman.research@gmail.com

**Include in your report:**
- A description of the vulnerability and its impact
- Which component is affected (`ugk/kernel.py`, `ugk/vendor/ed25519.py`, a
  specific gate, etc.)
- A minimal reproduction if possible
- Whether you believe this is exploitable in a deployed UGK instance

We will acknowledge receipt within 48 hours and aim to resolve confirmed
vulnerabilities within 14 days. We will credit researchers in the CHANGELOG
unless you prefer otherwise.

## Supported versions

UGK v0.2.0/r176 is the current constitutional successor release identity. The Governor intentionally retains the software-version label v0.2.0 even though the immediate predecessor was v0.2.1/r175; release-lineage ordering is therefore carried by the monotonically advancing rNNN release identity, not by numeric comparison of these two software-version strings. r176 preserves the r175 release-procedure corrections and activates the subject-fibered GSOL/GOORRT joint-admission constitution. UGK v0.1.0 remains the historical pre-adversarial-profile predecessor.

## Deployment security

UGK's Grundnorm layer files (`kernel.py`, `schema.py`, `store.py`,
`binding.py`, `broker.py`, `invariants.py`, `dimensions.py`) are installed
with `444` permissions (read-only). The `grundnorm_readonly_gate` verifies
this at runtime.

These permissions protect against non-admin modification of the kernel layer.
They do not protect against an attacker with write access to `site-packages`.
OS-level confinement of the Python process (containers, seccomp, VMs) provides
defense-in-depth beyond what UGK can supply at the software layer.

## Optional hardened signing provider (Turn 5 adversarial-grade construction)

UGK's zero-dependency default remains `ugk.vendor.ed25519`, which is a reference
implementation and is not an adversarial-grade signer.  The adversarial-grade construction
lane now includes an optional deployment-bound `cryptography.ed25519` provider routed through
`ugk.crypto`.  A hardened deployment profile commits the exact `cryptography` version and a
provider fingerprint derived from the Ed25519 wrapper, compiled native binding, and OpenSSL
version.  If that exact provider cannot be established, signing fails closed; UGK does not
silently fall back to the reference provider.

The optional provider is not a new mandatory dependency: deployments that do not select the
hardened profile continue to use the reference provider.  Selecting a hardened crypto provider
also does **not** prove process isolation or key custody.  Those remain separately evidenced
environment properties.

Independent environment-verifier standing is likewise not created by an assessor argument.
A verifier gains final assurance standing only through a content-addressed verifier-admission
record committed into the deployment manifest and therefore `manifest_hash`.  Historical/test
callers may still supply a verifier key directly to the assessor, but that path is explicitly
zero-standing for release/mint claims.
