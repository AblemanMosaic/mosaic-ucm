# Constitutionally Governed Relational Computing

> Research predecessor manuscript, retained in adapted terminology for review. Results refer to the original bounded research profiles, not a new proof or release qualification. See the release support matrix and qualification report for the current engine.
## Admissibility, exact meaning, and the topology of reflective computational possibility

**Research manuscript — CRC R001, November 24, 2026**  
**Standing:** exploratory manuscript, unreviewed. Authorship and public-release decision reserved to the research owner. No claim of priority over other unpublished work.

### Abstract

A computational model specifies both what can be represented and what transformations can occur. We investigate a constitutional approach that separates the relational structure of a configuration, the available transformations, the authority governing their admission, and the evidence entitled to support an observation. A finite typed graph-rewriting reference model (R0) gives a constructive two-counter-machine simulation and induces an Alexandrov topology by reachability. A precision-governed numerical profile (R1) distinguishes exact algebraic values, certified rational enclosures, diagnostics, and held requests; verified sign evidence changes the admitted transition relation without changing the mathematical expression. A bounded reflective profile (R2) lets the active program evolve under an independently pinned ceiling, distinguishing program mutation from revision of that ceiling. Local experiments establish scoped correspondence and replay, not new computability results, speedup, physical emergence, or a new exact arithmetic method. The proposed contribution is an explicit, testable architecture linking relational semantics, evidence-conditioned admission, realization and governed reflection.

### 1. Question and scope

A computing system need not have an abstract tape, grid, or metric as a primitive. A graph transformation system already provides a clear example: configurations are relational objects and the operations can introduce or withdraw their entities and relationships. The abstract construction nevertheless presupposes a vocabulary, distinctions, matching and transition semantics. The meaningful question is not computation from nothing, but which structures are primitive and which are derived, how those choices are represented, and what they entitle us to claim.

The motivating conversation concerns a proposed pregeometric model whose operations define topology and whose programs may change during execution. No complete formal specification of that model was supplied. We neither reconstruct it nor infer physical properties from the description. The research below is an independently specified digital reference model, not a comparison of two implemented machines.

### 2. Related work and novelty boundary

Abstract State Machines (ASMs) specify algorithms on abstract mathematical structures. Interaction nets and graph rewriting already realize computation by local structural transformations. Reachability preorders and their upper-set topologies are classical order-theoretic constructions. Reflective ASMs explicitly represent algorithms in evolving states; the capacity to change a program at runtime is not new. Real-number machines in the Blum–Shub–Smale (BSS) tradition, symbolic algebra, computable analysis and robust computational geometry already address different kinds of exactness. These bodies of work supply the mathematical mechanisms used or compared here. Our narrower hypothesis is that a uniform constitution of semantic identity, admissibility, evidence, realization and revision authority makes their boundaries operationally inspectable. That hypothesis requires comparative evaluation against reflective and proof-carrying systems, not just demonstration of familiar mechanisms.

### 3. R0: finite relational computation

A configuration S is a finite directed typed simple graph (V, t, E). A signature declares types and allowed relation endpoint types. A rule L→R has shared variables as interface; an injective type-preserving match embeds the left side. Rewrite removes matched edges and L-only entities (only when no residual dangling edge exists), allocates fresh R-only entities, and inserts the right-side relationships. The admitted constitution pins the signature, rules, authorized subset, invariant and observation profile. Structural candidates are not necessarily admitted transitions; source and target validation plus authority and dangling conditions determine admission.

Type-preserving isomorphism preserves admitted transitions in the supported profiles: transport a match along an isomorphism, restrict the bijection to survivors, and extend it to corresponding new variables. The allocated host names may differ, as may byte digests; the abstract observations correspond. This statement is not a guarantee about choosing the first enumerated match.

For computational expressiveness, encode a two-counter machine with isolated control-label vertex, one root per counter, a top link and a chain of predecessor-linked cells. An increment allocates a new top cell; a decrement removes it; zero is the root-only configuration. The compiled rules distinguish zero, one, and multiple cells as required. A program label and unique chain invariant ensure a faithful instruction step. The induction over finite execution prefixes yields a hand proof of simulation and halting correspondence for the universal instruction set with increment/jump and conditional decrement with distinct destinations. Since finite states and rules are effectively encoded, an ordinary Turing machine can simulate the reference; unbounded abstract allocation is essential. This establishes a constructive equivalence argument, not hypercomputation. The unary representation is often inefficient.

### 4. Derived topology

For a fixed admissibility relation → on a declared domain Ω, write x ≼ y when y is reachable from x in zero or more steps. This is a preorder. Define T={U⊆Ω | x∈U and x≼y imply y∈U}. Empty and full sets belong to T, and arbitrary unions and intersections preserve upward closure; therefore T is an Alexandrov topology. Mutual reachability gives equivalence classes, whose quotient is partially ordered.

This standard construction distinguishes graph incidence inside a configuration from reachability between configurations. Authorization can change the latter without changing the vocabulary. In R0, the same three one-node representatives and rule inventory yield 3 or 4 opens when a transition is admitted or withheld. The domain is explicit; a bounded exploration is not automatically a closed global state space. No continuous metric, spacetime, or physical geometry follows from this result.

### 5. R1: preserving meaning across numerical realization

Expression identities are canonical syntax DAG roots, not claims of general mathematical equivalence. The exact profile represents a+b√2 with a,b rational. Irrationality ensures uniqueness; multiplication reduces (√2)²=2 and division uses the algebraic conjugate with nonzero norm. A matrix representation independently checks the result. A rational interval profile encloses square roots using integer square comparisons; it uses alternating series via Machin's identity for π and Taylor bounds for exp(q), |q|≤1. Arithmetic propagates interval containment by induction; division requires the denominator enclosure to exclude zero. Finite budgets and unsupported expressions produce HELD. Binary64 is diagnostic only, and physical realization is unimplemented.

A quantity may be exact as a mathematical object yet lack a terminating decision procedure for an arbitrary question. Equality of general computable reals is not uniformly decidable. For example, a real equal to 2^(-t) if a program halts at step t and zero otherwise is computable to arbitrary finite precision; deciding zero uniformly would decide non-halting. Holding a decision is consequently different from proving it false. R1 does not purport to implement general computable analysis.

In an executed example, √2 − 1.414213562373095 is positive. At an 8-bit budget the interval profile cannot certify the sign; under a 128-bit ceiling it succeeds at 64 bits. An external checker and fixed authorization-selection wrapper gate the transition from Pending to Positive. The four-observation domain has 16 opens without this edge and 12 with it. These are two policy-bound occurrences, not a self-amendment. This is evidence-conditioned topology, not a change to the number or to universal physical reality.

The orientation determinant of A=(10^16,10^16), B=(10^16+1,10^16), C=(10^16,10^16+1) is +1. Converting all coordinates to binary64 first erases the unit differences, yielding zero. The failure is a loss at input realization, not a universal flaw of floating-point geometry. Exact and certified implementations run on ordinary digital computers. An analog device would require a distinct contract for units, scale, calibration, drift, uncertainty, readback, costs, and provenance; neither exact mathematics nor overlapping measurements suffice for physical equivalence.

### 6. R2: reflection under authority

Fix an envelope M containing the R0 rule catalogue R, a program-edit mapping E, and the revision scope. Augmented states X=(S,P,C,e) include active program P, ceiling C, revision epoch e. Require P⊆C⊆R. An ordinary step uses r∈P, computes S' under R0, and uses E(r) to replace P when defined. Admit only if P'⊆C. An out-of-ceiling edit holds atomically. Ordinary steps cannot change C or e. A distinct revision operation checks a separately supplied exact proposal pin bound to M, X, event head and next epoch. It may change C, but not M, S, or P, and requires P⊆C'⊆R. The operator in this experiment is simulated; a digest is not a signature or real authority.

The separation invariant follows by induction: ordinary accepted steps preserve C and e and check P'⊆C; a hold preserves X; approved revision validates P⊆C' and increments e. In the supported API, changing the ceiling requires a distinct revision event. This is narrower than arbitrary self-modifying rule bodies, concurrent reflection or changing the meta-law itself. The host language is not an isolation mechanism.

A four-observation example begins at A with active adapt, which moves to B and replaces the program. The new active program returns B to A and then permits A→C. At C an attempted edit would activate C→D but exceeds the original ceiling; it holds without changing X. A separately pinned simulated revision expands C, then another ordinary step activates the extra rule and the final step reaches D. Reaching A again does not recover the old augmented state. Snapshot topologies on the four fixed observation types contain 12 opens initially, 8 after the program change, and 12 after the final activation. Snapshot reachability freezes P and C; its transitive closure should not be mistaken for actual future reachability under evolving P. The global evolutionary topology is derived from augmented-state transitions; history-dependent revision also requires the journal head and trusted decision context in the state. A fixed meta-law can generate a family of evolving local topologies.

### 7. Evidence and comparisons

The preserved Batch B experiments report 21 tests, 512 finite three-vertex graph topology cases, and 271 experimental transitions replayed; its frozen verifier checks 100 linear receipts and topology witnesses. Batch C includes the inherited tests and reports 51 total, 2,500 cross-language field cases (2,475 supported values, 25 held zero divisions), 169 persisted numerical occurrences and two evidence-gated R0 occurrences. Its stored field grid is checked by a separate matrix evaluator; the live JS grid is included in tests. Batch D reproduced the predecessor verification and all 51 tests, then added 10 reflection and 2 bridge tests: 63/63 local tests pass. Seven R2 events (five APPLIED, one HELD, one REVISED) were independently reconstructed along a separate implementation path. These are builder-side results, not independent review.

The B plain/governed comparison holds the rewrite kernel fixed. Both agree on valid computations, while a counter-orphan case is accepted by the plain kernel and refused by the governed one. Validation, serialization and evidence generation cost additional work. This demonstrates an explicit admission boundary, not a novel computational primitive or favorable complexity bound. Exact real arithmetic incurs coefficient and certificate growth; unary counters and naive graph matching are costly. A sound comparative study should hold workload, accuracy, evidence and assurance obligations constant and report bit operations, memory, wall-clock, energy and verification cost. Physical benchmarks are a separate research jurisdiction.

### 8. Proposed architecture and falsification

The general research target is a model in which identity, possible transformation, admitted transformation, evidence and realization are explicitly distinct. The topological view is a derived projection: relational incidence, computational reachability, constitutional admission, and evidence-conditioned accessibility. The same rule inventory can produce different authorized spaces; the same semantic expression can support different claims at different precision budgets. Changing a program can change its snapshot topology under fixed authority, whereas changing the ceiling requires a separate revision event.

Claims should fail if renamed configurations change meaning, admitted operations violate invariants, unchecked precision creates an entitlement, a held edit partially changes state, unapproved revision is accepted, or the replayed state differs from the asserted result. The reference demonstrates bounded cases, not exhaustive security or soundness. The next comparative work should evaluate reflective ASMs and typed graph transformation with equivalent admission and audit controls, design a richer reflective grammar, mechanize the simulation and invariant proofs, and evaluate precision strategy selection. Physical experiments require explicit measurement contracts and external review. No novelty or priority determination is supplied by this paper.

### 9. Conclusion

Constitutional relational computation provides a candidate common representation for studying how transformations constitute a space of possibilities and how evidence, program and authority alter access to that space. The research distinguishes exact meaning from exact realization, and self-modification from self-authorization. The most valuable next step is comparative scrutiny of formal models, not a premature claim about computation without logic or physical space. The accompanying code and frozen lineage enable reproducible inspection.

### References and further reading

1. Gurevich, Y. *Sequential Abstract State Machines Capture Sequential Algorithms* (2000). https://www.microsoft.com/en-us/research/publication/sequential-abstract-state-machines-capture-sequential-algorithms/
2. Lafont, Y. *Interaction Nets* (1990). https://doi.org/10.1145/96709.96718
3. Blum, L., Shub, M., Smale, S. *On a theory of computation and complexity over the real numbers* (1989). https://doi.org/10.1090/S0273-0979-1989-15750-9
4. Dudenhefner, A. *Certified Decision Procedures for Two-Counter Machines* (2022). https://doi.org/10.4230/LIPIcs.FSCD.2022.16
5. Schewe, K.-D., Ferrarotti, F. *Behavioural theory of reflective algorithms I: Reflective sequential algorithms* (2022). https://doi.org/10.1016/j.scico.2022.102864
6. Schewe, K.-D., Ferrarotti, F. *Behavioural theory of reflective algorithms II: Reflective parallel algorithms* (2026). https://doi.org/10.1016/j.scico.2026.103505
7. Schewe, K.-D., Ferrarotti, F., González, S. *A logic for reflective ASMs* (2021). https://doi.org/10.1016/j.scico.2021.102691
8. Shewchuk, J. R. *Adaptive Precision Floating-Point Arithmetic and Fast Robust Geometric Predicates* (1997). https://www.cs.cmu.edu/~quake/robust.html
9. CGAL, FAQ on exact computation. https://www.cgal.org/FAQ.html
10. iRRAM, exact real arithmetic. https://irram.uni-trier.de/
11. Weihrauch, Wu, Ding, *Absolutely noncomputable predicates and functions in analysis* (2009). https://www.cambridge.org/core/journals/mathematical-structures-in-computer-science/article/abs/absolutely-noncomputable-predicates-and-functions-in-analysis/635322003116C1575614BB2D36B777B4

The bibliography is selective, not a comprehensive novelty search. References 1–4 and 8–11 are inherited literature leads from A–C; the reflective ASM abstracts were inspected in D. See the predecessor formal-model documents and D receiver contract for more detail.
