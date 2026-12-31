# UCM v0.3.0

[![CI](https://github.com/AblemanMosaic/mosaic-ucm/actions/workflows/ci.yml/badge.svg)](https://github.com/AblemanMosaic/mosaic-ucm/actions/workflows/ci.yml)

[Release notes and known limitations](RELEASE-NOTES.md) · Independent evidence ingestion and classification consistency fixes are scheduled for v0.3.1.

**Can this exact copy of Calculator open a window for this user, and what happens if the answer from the operating system gets lost?**

UCM is a substrate for constitutional computing. An application declares the operations it supports, the constraints each operation must satisfy, and the evidence a receiver can check. The host determines whether an operation may proceed. After dispatch, the system records what it can observe. If the outcome is uncertain, it can reconcile the original request before anyone tries again.

That distinction matters when an agent builds or operates software. An agent can propose an edit, reconstruct an executable and show the differences while the user retains control of which edition runs.

## Try Calculator in a minute

From the checkout root, use Python 3.12 or later. This exercise uses the standard library and runs offline.

On Windows, turn on long paths before cloning, because some file paths here exceed the default limit: `git config --global core.longpaths true`. Where the command is named `python3`, use that in place of `python`.

~~~sh
python -B examples/calculator/check.py
~~~

Look for **BYTES_MATCH**, **14 roles** and **0 dispatches**. The example reads a local MARLS offer assembled from Calculator r030-fix1 Hosted files and measures its executable, compiler source, application source, assets and contracts. It then simulates lifecycle events. A missing response after a claim produces UNCERTAIN. A reused process ID with a different creation time produces HELD. A new request can identify a fresh window.

Open the [offer](examples/calculator/offer.json), [application contract](examples/calculator/model/AMCAS-CONTRACT.json) and [lifecycle code](examples/calculator/lifecycle.py) together. The [walkthrough](examples/calculator/README.md) also includes a native Windows build.

## What changed

| Edition | Contribution |
| --- | --- |
| v0.1 | Application contracts, gateway, P/PPI, evidence and recovery machinery |
| [v0.2](federation-kit/docs/CCO-INTEGRATION.md) | Federated providers and the Constitutional Computing Ontology query, resource and receiver surfaces |
| v0.3 | MARLS application receiving and loading, a portable Calculator lifecycle example, native construction from owner models, and target-specific storage and recovery exercises |

These version labels identify the assembled distribution. The T10 provider remains available for discovery. The hosted R085 CLI retains its v0.1 identity. The upstream R001 gateway exercise used T9 as its compatibility reference. Full correspondence between those lifecycle implementations remains open.

## How the parts work together

1. **Describe the application.** AMCAS records application boundaries. CCO describes relationships and lets a receiver ask what a package means. Class 1 means Constitutionally Generative. Assess it per component and edition by tracing a modeled change through generation, independent observation and recovery.
2. **Plan and review.** P/PPI keeps a project journal. Its [program graph](ucm-r085/src/ucm/program_graph.py) connects goals to checks. [Typed Review](ucm-r085/src/ucm/typed_review.py) tracks which obligations received evidence. The [practice registry](ucm-r085/src/ucm/practice_registry.py) and [tool context](ucm-r085/src/ucm/pippi_tool_context.py) bring relevant experience back into an agent's work.
3. **Construct an edition.** [MoMeCom owner models](developer-kit/authoring/owner/seed/) drive the constructor. The [Mosaic Compiler](developer-kit/source/toolchain/) lowers selected programs. The [developer kit](developer-kit/README.md) explains the bootstrap, retained plans and independent comparisons.
4. **Receive and decide.** [MARLS](examples/calculator/MARLS.md) identifies an edition and operation. The receiver measures its artifacts. [CCP](ucm-r085/src/ucm/ccp_admissibility.py) evaluates admissibility. Current permission and executor selection remain separate decisions.
5. **Observe and recover.** The [operational gateway](ucm-r085/src/ucm/operation_gateway.py) tracks dispatch and terminal evidence. [Temporal State Systems](ucm-r085/src/ucm/temporal_state.py) models replay and snapshots. The [archive implementation](ucm-r085/src/ucm/transtemporal_archive.py) supports reconstruction.

## Choose a starting point

- **Inspect the hosted runtime** from the repository root with the commands below.
- **Build locally** on Windows x64 using the [native instructions](developer-kit/README.md). The kit includes an executable bootstrap. The portable Calculator check reads application bytes without launching them.
- **Explore other targets** in the [AArch64](developer-kit/AARCH64.md), [freestanding x86-64](developer-kit/FREESTANDING.md) and [scalar WASM](developer-kit/scalar-wasm/README.md) profiles.

~~~sh
cd ucm-r085/src
python -B -m ucm.cli orient
python -B -m ucm.cli --help
~~~

## Live Windows reference

See the [operator guide](acceptance/GUIDE.md). The portable check remains simulation-only.

## Scope of this release

The Calculator receiving exercise uses simulated host events. It issues no permit and makes no live Desktop, Android or Headless dispatch. Independent device qualification, Software Center signing and authenticated current-use bindings remain open. See the [remaining implementation work](developer-kit/profiles/REMAINING-MSS.md). Historical evidence applies to the exact editions named in each record.

## Source verification

Run python -B VERIFY.py at the repository root. CI repeats this on Linux and Windows for every push, together with the Calculator check and the two hosted CLI commands above. It shows that the listed files match their checksums and that those commands run; it does not run the native builds, the live Windows reference or any device qualification. See [public export scope](PUBLIC-EXPORT.md) for omitted historical material and the scope of upstream checksums.
