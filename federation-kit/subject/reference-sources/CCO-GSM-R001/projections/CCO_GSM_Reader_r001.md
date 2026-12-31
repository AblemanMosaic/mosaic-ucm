# Governed Semantic Model of the Constitutional Computing Ontology

**Reader’s edition · r001 · 26 November 2026**  
Local conceptual candidate for review. The structured topic consists of typed, individually addressed objects. This document is a reading projection of those objects. Its section order carries no authority over their standing.

## The question that gives the topic its shape

What would we need to know before accepting the claim that a program did what its constitution permits? Consider a build service that receives an input module, stages a candidate and produces a receipt. What did “stage” mean under the active vocabulary? Which bytes were used? Who could write them? Could another writer use the same slot? Did staging finish? What may the receipt establish about release? The questions concern one act. Their answers can vary independently enough to change a decision.

This model gives those distinctions addresses. A **projection** selects one jurisdiction of questions about an entity. A **representation family** offers a language or form for expressing particular answers. A **correspondence** relates answers under a criterion. A **governance decision** can give a named answer standing within a jurisdiction. All four have different roles in the proposed unification. A claim of equivalence is strongest when someone can name the observation that would make it fail.

Start at the topic map `TOPIC-CCO`, examine project evidence at `C-T2`, `C-T4`, and `C-T6`, or work backward from a refused inference such as `N-RCP`. `X-BUILD` ties the abstract terms to one case. The included `indexes/CURRENT_OBJECT_INDEX.json` resolves each stable key to an exact-addressed record.

## Representation families and the scope of unification

The July GOML draft names a **Governed Operational Modeling Layer** upstream of a **Governed Operational Model Representation** (GOMR). The GOORRT technical brief uses **Governed Object/Model Language** for the object/model family, **Governed Semantic Operation Language** (GSOL) for the operation family and **Meta-Compilation Intermediate Representation** (MCIR) for the computational realization pivot. Both GOML senses survive with distinct source coordinates. Using the family name in a GOORRT crosswalk leaves the relation to the earlier layer sense open for a scoped decision. See `C-GOML`, `C-GOML-JULY`, `C-GSOL`, `C-MCIR`, and `Q-GOML-NAME`.

Adam’s November 4 formulation places GOML and GSOL together on the model side and MCIR on the realization side. This lets an investigator ask three different correspondence questions. The triad also allows the native home of a particular fact to vary. A compiler fixture can own a numerical behavior, while a standing rule belongs to the governed model and an explicit agreement binds co-canonical representations. The scope of a correspondence determines what travels with it.

| Native-home case in GOORRT | Rule for reading it | Example in this edition |
|---|---|---|
| GOML/GSOL as Source of Truth | GOML/GSOL carry standing for the named semantic decision. A realization supplies a bounded illustration or checking projection. | A model-owned standing rule can be checked on a computational fixture. The fixture’s successful result cannot enlarge its jurisdiction. |
| MCIR as Source of Truth | MCIR carries the realization-native detail for the named computational object. Governed object and operation projections bind its boundary and meaning. | A compiled fixture can own the computational detail while a GSOL operation specifies who may invoke it and how its output is interpreted. |
| Co-Canonical Representations | A scoped CAR binds explicitly named representations with their own homes, correspondence criterion, authority envelope and revision. | Two views can be co-canonical for one agreed observation while timing, resource caps or policy authority remain outside that agreement. |

| Correspondence obligation | What would support it | Limit |
|---|---|---|
| Model ↔ source | A scoped mapping of definitions and operations, with divergences and unsupported constructs named. | A source-side reading leaves compiler and runtime assumptions open. |
| Source ↔ binary | Inputs, compiler/toolchain, options, environment, artifact identity and a justified correspondence criterion. | Reproducible bytes and semantic preservation are different judgments. |
| Model ↔ executing realization | An occurrence, loaded artifact binding, effective environment and observations that discriminate the modeled behavior. | Corpus-level agreement concerns the tested observation set. Runtime mediation has a separate evidence obligation. |

The reduced-GSM account distinguishes the profile, reusable conceptual model, situation instance and evaluation receipt. In this edition the local profile defines how to address records, the topic defines the reusable conceptual model, and the build case supplies an explicitly hypothetical instance. The archive-validation report evaluates structural integrity. It has no standing as an evaluation of an actual build. See `S-REDUCED`, `S-FAAC`, and `X-BUILD`.

## The twelve projections and the governance of their standing

### Constitutional Semantic Model · `M-SEM`

**What does this expression denote in this scope?** Binds terms to concepts and use contexts. Records a distinction when changing the referent changes an admissible reading.

“Release” can denote relinquishing a claim or publishing a candidate. Resolve the term before either action is evaluated. The underlying state transition is represented in the behavioral projection.

### Constitutional Structural Model · `M-STR`

**Which parts, interfaces and dependencies constitute this entity?** Describes part–whole, boundary, interface and dependency relations at a chosen scale.

A module imports an interface for emitting an artifact. The interface remains part of the structure even if the emitter is never called. A declared dependency says little about whether a particular pairing satisfies it.

### Constitutional Behavioral Model · `M-BEH`

**Which transition is licensed from a given state under these guards?** Specifies allowed state changes, preconditions, postconditions, failure alternatives and invariants.

A candidate may move from checked to staged only while its input commitment still matches. One legal path in the specification supplies no occurrence of that path.

### Constitutional Computational Model · `M-CMP`

**What result or abstract step does this expression define?** Gives typed operations a meaning through evaluation rules, including exceptions, divergence and declared numerical behavior.

An n-bit addition can wrap or trap. The operation definition fixes the chosen outcome at the boundary. Whether a backend preserves that outcome requires a correspondence argument.

### Constitutional Compositional Model · `M-COM`

**Under which assumptions do these components work together?** Connects offers to requirements. Records interaction, interference, dependency discharge and invariants that must survive composition.

Two writers each pass in isolation. Together their shared output slot violates the live-access condition. Individual admission and signature compatibility each leave joint conditions open.

### Constitutional Authority Model · `M-AUT`

**Who can exercise which effect on which subject under which grant?** Binds principals, target identity, permissible effects, jurisdiction, time, revocation and delegation bounds.

A writer has authority to stage an artifact under a named prefix during a session. Ratification has its own issuer and scope. A valid grant alone cannot reserve an output slot or validate an information destination.

### Constitutional Resource Model · `M-RES`

**Which uses of this resource can coexist and what has been committed?** Specifies resource identity, units, access modes, compatibility, capacity, lifetime, accounting, release and recovery.

Readers retain a sealed snapshot while a writer acquires the candidate slot. A second writer requests the same slot and must wait or be refused under the stated policy. Capacity, custody and usage each require a named authority, scope and time of observation.

### Constitutional Realization Model · `M-REA`

**Which implementation can preserve the required observations?** Relates a specification to candidate artifacts, execution models, target substrates and admissibility assumptions. Declares which differences count.

Two backends agree on a finite corpus while one uses more memory. Equivalence and preference have different premises. A candidate may pass a correspondence test and still lack ratification.

### Constitutional Execution Model · `M-EXE`

**Which invocation reached what runtime condition?** Identifies a concrete invocation, its sequencing, effective context, causal order, interruption, completion and recovery.

Cancellation arrives after bytes were staged but before promotion. A run can complete cleanup after cancellation. A projected trace depends on coverage and observer placement.

### Constitutional Information Flow Model · `M-FLO`

**Which information may reach a sink through this transformation?** Relates input labels, permitted destinations and release conditions across direct or derived outputs, under an explicit observation model.

A diagnostic includes an input path. A public sink requires a permitted release of that path even when local reads and local writes are authorized. Content identity and permission to call a sink do not derive a disclosure judgment.

### Constitutional Evidentiary Model · `M-EVI`

**What observation was recorded, by whom, with which bindings?** Binds occurrences, witnesses, artifacts, time, commitments and coverage to a claimable observation.

A receipt covers the staging tool’s exit status. A separate readback binds the bytes that actually reached storage. Custody and integrity constrain possible readings; the strength of an inference needs separate evaluation.

### Constitutional Epistemic Model · `M-EPI`

**What may be concluded from these grounds and assumptions?** Attaches a proposition to evidence, warrants, scope, defeaters, uncertainty and revision criteria.

Two matching digests on independent builds support reproducibility for the bound inputs and environments. Program equivalence over every input requires a different warrant. A warranted belief and a governance decision have distinct issuers and consequences.

### Constitutional Governance Model · `M-GOV`

**Which rule has standing here, who can change it and how is conflict heard?** Makes rule standing, jurisdiction, revision, ratification, appeal and supersession explicit for the other models and for governance rules themselves.

A customer pins a rule edition. A successor may publish a revised rule while the pinned deployment uses its accepted edition until authorized migration. Governance requires an explicit trust and authority anchor. A self-description cannot supply the founding mandate.

Each domain can address an existing computational object. Governance recurs when someone changes a projection’s vocabulary, revises a warrant or asks a receiver to accept a new edition. The cross-cutting governance model includes its own authority anchors, amendment and appeal. The ontology itself can be examined under those rules.

## Distinctions shared across the projections

| Dimension | Question | Discriminating case |
|---|---|---|
| Identity | Which entity, revision, occurrence or content commitment is the subject? | A stable module name survives two revisions. Its exact artifact address changes. |
| Time | Which interval, order, clock or revision establishes this temporal claim? | A receipt may arrive after a grant expires even though the effect happened during its validity. |
| Jurisdiction | Where and for whom can this rule decide? | A staging policy covers a local repository. Public release requires another mandate. |
| Modality | Is this possible, admissible, required, prohibited, preferred, reported or observed? | The lower-latency backend is a preference among admissible choices. |
| Quantity | Which units, aggregation rule, scope and interval apply? | Peak live bytes can be reused after release. CPU core-seconds accumulate. |
| Uncertainty | Which fact is unknown, qualified or disputed and what could resolve it? | A crash leaves output commitment unknown until provider reconciliation. |
| Trust | Which party, operation or environment must be trusted for this judgment? | Two logs produced by the same service share a failure mode. |
| Lineage | Which entity was derived, revised or superseded, by what process? | The next closure may replace a definition while preserving the predecessor address. |
| Observability | Which observer sees which property with what coverage? | A passive readback of staged bytes addresses an observation missing from an exit-code witness. |
| Failure | What was refused, interrupted or left indeterminate, and how does recovery work? | A provider may accept a write while the caller times out. Reconciliation precedes a claim of absence. |

### Four different claims about a resource

| Judgment | Example | Required basis |
|---|---|---|
| Declared | An operation author declares at most 512 MiB. | An accountable declaration record with model revision, units and scope. |
| Established under assumptions | A proof establishes a 512 MiB peak for bounded inputs under named allocator assumptions. | A checked argument or explicitly scoped validation record. |
| Committed | A provider reserves 512 MiB through the operation window. | A current provider commitment, interval, resource and precise guarantee. |
| Observed | A particular execution reaches a recorded 384 MiB peak in its accounting scope. | An occurrence-bound instrument record with measurement semantics. |

A borrow checker becomes one source of conditional resource judgments. A resource kind supplies its access modes, compatibility relation and lifetime semantics. A provider may add a reservation or a current-epoch check. A witness can establish what happened in one invocation. Another source of quantitative judgments is the recorded frontend input ceiling in `C-T4`. The units and scope distinguish it from a memory bound.

## Typed relations and the case that exercises them

| Relation | Domain → range | Qualification to carry |
|---|---|---|
| denotes | Bound term → Concept | Vocabulary edition, sense and context |
| contains | Module → Operation | Module revision and membership criterion |
| transitions_to | State → State | Trigger, guard and modeled transition |
| computes_under | Operation → Specification | Input domain, result semantics and termination conditions |
| requires | Operation → Resource | Mode, unit, quantity, interval and qualifier |
| authorizes | Grant → Effect specification | Issuer, holder, target, scope, validity and revocation view |
| issued_to | Grant → Principal | Issuer and principal identity, including any delegation chain |
| reserves | Resource claim → Resource | Provider, interval, identity, units, exclusivity and recovery policy |
| constrains | Norm or rule → Operation | Jurisdiction, revision, authority and applicability |
| composes_with | Composition contract → Composition contract | Direction of dependency, assumptions, guarantees and shared invariants |
| candidate_realization_of | Artifact → Specification | Target semantics, observations, assumptions and proposed correspondence |
| instantiates | Occurrence → Artifact | Exact artifact, invocation, loader and binding method |
| consumes | Occurrence → Resource | Units, measurement scope, interval, aggregation and observer |
| may_propagate_to | Information item → Destination | Source, sink, dependence, release and threat/observer assumptions |
| witnesses | Witness → Occurrence | Observation boundary, coverage, precision and provenance |
| records | Evidence record → Occurrence | Emitter, occurrence binding, mechanism and inclusion guarantees |
| supports | Evidence record → Proposition | Inferential warrant, assumptions, defeaters and scope |
| ratifies | Governance decision → Specification | Mandate, target edition, jurisdiction, decision and effective interval |
| supersedes | Norm or rule → Norm or rule | Direction newer to older, effective scope and migration policy |

The typed subgraph attached to `X-BUILD` instantiates the proposed vocabulary. Ada holds g, whose permitted effect is staging version v. The operation requires a slot, and the separate provider reservation covers that slot. The candidate realization relation carries an open correspondence obligation. The observer saw a staging acknowledgment. The final edge supports the narrow proposition that the provider accepted b for staging.

| Case subject | Relation | Case object | Qualification |
|---|---|---|---|
| Staging grant g | authorizes | Stage version v | Scoped to Ada, v and the current session. |
| Staging grant g | issued_to | Agent Ada | Subject is the holder specified in g. |
| Stage candidate | requires | Candidate slot v | Requires exclusive staging access for this invocation. |
| Provider reservation r | reserves | Candidate slot v | Provider checks a fresh claim at the effect boundary. |
| Candidate artifact b | candidate_realization_of | Module meaning s | Illustrative proposed relation only; finite corpus could support a narrower criterion. |
| Store observer w | witnesses | Build-tool occurrence e | Observes provider acceptance of staged bytes only. |
| Store receipt k | records | Build-tool occurrence e | Record carries the case occurrence and artifact binding. |
| Store receipt k | supports | The provider accepted b for staging | Under the stated observer and acknowledgment assumptions. Durability and release are separate claims. |

## Where a neighboring judgment needs additional grounds

| Invalid inference in isolation | Counterexample | Missing warrant |
|---|---|---|
| Authorized effect ⇏ Available resource | A grant holder encounters a live conflicting reservation. | A compatible claim or provider commitment covering the use interval. |
| Receipt exists ⇏ Effect occurred as claimed | A pre-dispatch receipt is durable even when dispatch never reaches the provider. | A witness bound to the effect boundary plus occurrence, target and coverage. |
| Cases agree ⇏ Universal semantic equivalence | A corpus misses an arithmetic boundary on which two realizations diverge. | A proof or suitably delimited equivalence claim with explicit assumptions. |
| Invocation exited successfully ⇏ Intended state persisted | Staging succeeds and the power fails before durable promotion. | A scoped readback or durability protocol bound to the candidate and occurrence. |
| Two components are each admissible ⇏ Their parallel composition is admissible | Each component needs exclusive access to the same output slot. | A joint schedule or compatible commitments covering the overlap. |
| Same byte digest ⇏ Same authority or semantic use | A copy of the identical bytes reaches two jurisdictions with different release rules. | Independent authority and interpretation bindings for each jurisdiction. |
| Valid candidate ⇏ Ratified edition | A reviewer signs a bounded test result and has no mandate to accept a release. | A decision with proper issuer, mandate, edition and effective jurisdiction. |
| Source read and network call authorized ⇏ Sensitive information may be disclosed | The published diagnostic includes a source path tagged local-only. | A rule covering this information, sink, purpose and any declassification. |
| Peak observed below limit once ⇏ A future execution is bounded | One small module never visits the high-allocation path. | A bound over the declared domain, or enforcement for the live run. |
| Shared term or structural resemblance ⇏ Two formalisms mean the same thing | Two operation vocabularies both say finalize but one permits cancellation and the other commits irrevocably. | Directional correspondence covering transition, authority and error semantics. |
| Source matches the model ⇏ The running instance conforms | A loader selects an older binary with the same display name. | Bind source to build output and bind the actual execution separately. |
| Observation absent ⇏ Effect absent | The observer covers staging and misses a sink reached by another path. | Show witness coverage and completeness for the claim of absence. |

## Candidate correspondences with project systems

| System or family | Proposed reading | Boundary of the reading |
|---|---|---|
| GOML | Use an identified object definition under its own edition as an entry into the semantic, structural and behavioral projections. Add resource and authority facets only when the record actually binds them. | Objects can contain behavioral restrictions. A model-domain name alone cannot establish their enforceability. The July draft uses the expansion Governed Operational Modeling Layer and distinguishes downstream GOMR; the relation between senses remains open. |
| GSOL | Read an operation through behavior, computation, effects and any declared preconditions. Retain error, refusal and result meanings at the native boundary. | A declaration of an effect by an operation supplies a requirement. A grant holder, actual dispatch and observed result are separate bindings. |
| MCIR | Relate a concrete MCIR form to a model or operation through the specified observations, target and binding records. | A lowerable form, a built artifact and an observed instance each carry different obligations. |
| Correspondence / Admission Record (CAR) | Record the source, target, direction, native home, criterion and evidence ceiling. Bind each additional authority judgment independently. | An asserted correspondence and an independently established relation have different standing. |
| UGK | Model the principal, target, authority and effect at the admission boundary. Link a runtime occurrence to the evidence of the provider effect. | This edition has no source-level census of mediated paths, revocation checks or resource-provider atomicity. |
| Constitutional Compiler / HLIR | Specify an abstract operation and independent expected observations, then bind a particular lowering, environment, case set and result. | A statement of direction says nothing about the present revision’s full coverage. |
| Realization Space Contract and CM1/CM2 | A candidate enters preference comparison only after satisfying the applicable admission conditions, including resource obligations. | If resource availability changes at use time the admission judgment may need renewal. Preference cannot waive a required constraint. |
| CMBA and Constitutional Storage | Separate the content commitment, its inclusion in a closure, custody in a store and a principal’s authority over it. | An identified byte sequence can remain inaccessible; access and observed durability need provider- and time-specific support. |
| Receipts, witnesses and investigative courts | Connect a receipt to its observer, occurrence and scope, then record the warrant for each downstream conclusion. | Correlated witnesses and repeated projections of one record can share the same defect. |

## Three bounded observations from the compiler work

**Turn 2 · the held join.** The packet reports 23 permit contracts, 41 consumed-permit rows, 508 commitment cases and zero live grants. The relation has standing `HELD_DISTINCT_ID_NAMESPACE_NO_JOIN_CONTRACT`. A query asking how many contracts were consumed has no grounded answer from these counts. It would require a directional mapping and a rule for duplicates, multiplicity and unmatched rows. This is a semantic identification question with consequences for composition, authority and inference. See `C-T2` and `S-T2`.

**Turn 4 · the input ceiling.** Case `aggregate_input_boundary` records 621,214 bytes presented to a frontend with a 524,288-byte ceiling. The recorded profiles are clang, direct_elf and gcc, with refusal reasons INPUT_REFUSED/INPUT_LIMIT. It is possible to reject the workload at the representation boundary while ample RAM is physically available. What an investigation may conclude depends on which quantity was governed. See `C-T4` and `S-T4`.

**Turn 6 · the observation boundary.** The packet reports 1,217 matched cases out of 1,217 and 4,868 native observations. Alternative-target native executions, UGK occurrences, CGRE occurrences and live effect grants each have a recorded count of zero. Its standing is INFORMATION_ONLY with PASS_BOUNDED. The words “native observations” and “alternative-target native executions” designate different populations. Counting the first cannot supply an occurrence in the second. The coverage claim stays attached to its observer, corpus and revision. See `C-T6` and `S-T6`.

These are observations of existing project records. Source cards identify the packets and commitments. The examples below have a different standing and may be revised through thought experiments alone.

## Six cases in which a changed fact changes the judgment

### Promoting one compiled module · `X-BUILD`

A source module at revision s is compiled against a pinned interface. A sealed output slot receives candidate b. One reviewer inspects s and another agent holds the staging grant. The issuer grants stage-only access. No ratification decision exists.

**Reading.** A store receipt covers receipt of b. The loader has yet to bind b to a running process. The reviewer may record bounded staging and request a load witness. Release standing and runtime correspondence remain open.

**Vary one condition.** A second receipt names the same path after its contents change. Binding only the path collapses two versions. Identify the input, output, loaded instance, principal, rule and witness as separate objects.

### Expired claim and delayed writer · `X-LEASE`

A provider grants writer A epoch 7. After A stalls it grants writer B epoch 8. A delayed write arrives from A. Each write is valid only under a current claim and the provider compares the presented epoch to the live one atomically with the effect.

**Reading.** Reclamation changes the provider’s live epoch. A conforming provider can record refusal of A and preserve B’s version. A coordinator clock or signed old lease is insufficient evidence of current custody. If the target lacks epoch checking, end-to-end exclusion remains open.

**Vary one condition.** The provider recognizes both grants individually but fails to check the epoch at use. A writes after B and invalidates the intended guarantee. The grant, resource claim and final provider mutation carry different conditions.

### Diagnostic crosses a disclosure boundary · `X-FLOW`

A private module name enters a diagnostic. An authorized build process may emit public status. The classification travels with the name. Public status permits a fixed result code. Publishing the raw name requires a separate release condition.

**Reading.** A receipt identifies the network call but omits payload and projection. The call is documented. The evidence leaves its payload unestablished; a policy-aware projection can validate a candidate response before emission.

**Vary one condition.** Switch the public record from result code to full diagnostic. Effect shape and grant stay fixed while the information-flow judgment changes. A destination, information dependency, declassifier and observer belong in the same flow judgment.

### Two individually feasible jobs · `X-BUDGET`

A and B each declare a 512 MiB peak. A provider has 768 MiB of capacity for this pair during a shared window. Assume measured units are aligned, a proven per-task upper bound of 512 MiB, disjoint private allocations, complete release between serial tasks and zero unmodeled overhead.

**Reading.** Worst-case overlapping demand is bounded by 1,024 MiB. A serial plan under the assumptions has a 512 MiB bound. The conservative admission rule admits the serial plan. It holds the parallel plan pending a tighter overlap bound or additional capacity.

**Vary one condition.** A retains 300 MiB for B. The serial bound may rise to 812 MiB while B runs, invalidating the first decision. Accounting must describe retained allocations, peaks, units, intervals and reservation scope.

### Customer retains a pinned constitution · `X-FORK`

Two deployments share artifact b. Deployment A pins norm n1. Deployment B adopts its successor n2 with a different receipt policy. A ratification decision names B and n2, with a specified effective interval. A has a distinct mandate and adoption record.

**Reading.** The same artifact commitment appears in both deployments and an n2 receipt is properly produced in B. The receipt supports B’s occurrence under n2. A’s standing requires its own edition and authority bindings.

**Vary one condition.** A resolver silently replaces n1 with the newest published rule. It changes A’s admissibility decision without a local adoption act. Current occurrence, object identity, publication, supersession and sovereign adoption have separate predicates.

### A disputed equivalence between operation names · `X-MAP`

One representation models commit as staging bytes; another uses commit for the promotion that makes the bytes visible to other principals. The same stable string and target resource appear in both vocabularies. Visibility and rollback vary by operation.

**Reading.** A shared-object observation just before promotion distinguishes the two transitions. Record an unresolved directional mapping until an observation-preserving decomposition or explicit narrower purpose is supplied.

**Vary one condition.** A one-to-one synonym edge licenses a public-visibility claim immediately after staging. A term mapping deserves a witness and a bounded scope, including its divergences.

## Coverage and open decisions

Coverage records identify grounds for inclusion in this conceptual study. Some point to bytes from a project artifact, others to the author’s account or an explicit proposal. Each records an outstanding question that would matter to a receiver.

| Projection | Ground for inclusion | What is still to establish |
|---|---|---|
| Semantic | Two permit namespaces provide a concrete identity distinction. | Test each proposed same-as edge with a case in which only the namespace differs. |
| Structural | A scoped model and invariant records are inspectable in the Exult specimen. | Determine whether a source path is reachable in the deployed runtime. |
| Behavioral | The user reports transition modeling. The Exult specimen names governed invariants. | Bind a specified transition to a particular occurrence and its guards. |
| Computational | A bounded correspondence corpus provides an inspectable computational comparison. | Identify semantic behavior outside the tested fragment. |
| Compositional | The held permit join demonstrates a compositional question that survives availability of both tables. | Find an authorized correspondence contract that permits joining identifiers across the namespaces. |
| Authority | UGK integration is project-reported. The permit study expressly records zero live grants. | Verify live invocation, subject, grant and provider boundary at an identified revision. |
| Resource | A recorded frontend input ceiling is a narrow precedent. The general resource contract and four judgment types are proposed extensions. | Exhibit two real providers that satisfy the same bounded access or accounting judgment. |
| Realization | A family-role design and bounded correspondence evidence are available. | Show named alternative-target behavior on an executing realization. |
| Execution | The report separates native observations from alternative-target executions. | Bind a selected candidate to an actual target instance in the outstanding scope. |
| Information Flow | The disclosure facet has a counterexample and a proposed jurisdiction. | Demonstrate the propagation and release assumptions of a specific receiver. |
| Evidentiary | A committed crystal, reported receipts and scoped compiler evidence illustrate distinct evidence objects. | Demonstrate witness coverage and independence for a deployment-specific proposition. |
| Epistemic | Bounded results and an explicitly held join encode different inferential ceilings. | Specify which evidence would defeat each proposed conclusion. |
| Governance | The triad names representation homes; the ontology’s cross-cutting governance role is proposed. | Obtain scope-specific adoption of the ontology and its revision procedure. |

| Open question | Why the answer matters | Evidence or act that could resolve it |
|---|---|---|
| Receiver agreement on family-native and co-canonical bindings | Terms can appear in several families with different authority and observation coverage. | Obtain a native record and ratified correspondence for a named receiver on a pinned revision. |
| Version-specific implementation coverage | The project describes affected components; no inventory of all release artifacts or execution paths is in this model. | Bind each capability claim to a revision, source locator, behavioral check, environment, result and independent review as needed. |
| Sufficiency of the proposed jurisdictions | Overlap is clear. Whether some realms are redundant or a consequential distinction is missing remains open. | Collect a case that produces different authorized judgments under the same current projection. Justify splitting, joining or extending the domains. |
| Behavior preserved across providers | A semantic operation can have stronger lifecycle or atomicity assumptions than a provider offers. | Exhibit one supported mapping, the narrowest valid observer and a mismatched provider that the contract distinguishes. |
| Observable limits of witness independence | Two records can have independent names yet one instrumentation source. | Map witness dependency, coverage, clock, reordering and missing-event assumptions for a named claim. |
| Authority to adopt the ontology | This edition identifies a proposal. The mandate, reviewing body, receiver and ratification process for each jurisdiction remain to be named. | An authorized decision names the candidate, revision, adoption scope, constraints and appeal process. |
| Lifetime and accounting contract for mixed resources | A common accounting language can confuse consumed, retained and reusable capacity. | Resolve one composed workflow under resource-specific units, interval, aggregation and recovery rules. |
| Formal status and expressiveness of the crosswalk | Examples permit discussion; no cross-language completeness or semantics-preservation theorem follows. | Define source/target fragments and a suitable observation relation, or retain a bounded correspondence claim. |
| Formal relationship between the two source-scoped GOML senses | The draft uses a layer name and distinguishes GOMR. The triad uses a family name. The sources establish different language in identified contexts. | A decision or directional mapping naming these source editions, the retained distinctions, and the authority and scope for using either name. |

A decision to split or merge a projection should come with a case. Hold all presently named premises fixed, vary the proposed distinction, and ask whether a receiver must change a judgment. If a changed answer turns on authority, show the issuer and mandate. If it turns on knowledge, show the discriminating evidence. If no case can be given, retain the proposed distinction as a research question.

## Source coordinates

- **S-USER · Author’s description of the current architecture.** Current exchange, user turn beginning “OK so it’s essentially a resource management tool?” Attributable project description. The exchange does not contain an executable revision or source-level audit.
- **S-OUTLINE · Candidate Constitutional Computing Ontology.** Current exchange, prior answer beginning “Yes. I think the Constitutional Compiler work…”; sections 1–11. Evidence for the origin of the candidate division. Implementation-coverage claims and reported pass counts require separate corroboration.
- **S-REQUEST · Unification hypothesis and request.** Current exchange, user turn beginning “Right, I see GOML and GSOL…” Establishes the question and intent. A request cannot settle the crosswalk.
- **S-FAAC · FAAC Topic Crystal Refactor, edition R017.** FAAC_Topic_Crystal_Refactor_r017_CANONICAL.zip; README.md, CANONICAL_PROFILE.json, schema/REFERENCE_FIELDS.json, closures/FAAC_TOPIC_CLOSURE_R017.json, indexes/CURRENT_OBJECT_INDEX.json, VALIDATION_REPORT.json Precedent for local profile, exact membership, staging and verification of a research crystal. Its subject matter and authority are outside this topic.
- **S-EDITORIAL · CCO r001 editorial construction.** This edition, local authoring source for definitions, case facts, candidate bridges and editorial tests. Self-attribution gives the proposal an identity. Implementation, empirical support and ratification require their own records.
- **S-TRIAD · GOORRT · The Governed Object–Operation–Realization Representation Triad.** Technical brief, “The Three Representation Families”, “Three Correspondence Cases”, “Supporting Profiles and Binding Records” A design articulation of representation families and binding records. Claims about running adapters require exact system evidence. [Project source](https://chatgpt.com/library?file_id=libfile_d0259f1cd0ec8191b884150ebf1f1d3d&account_id=personal)
- **S-GSOL · GSOL project specification, July 6.** Sections 1–2 and 5, as identified in the project source. The source grounds the operation-language role. A mapping onto CCO projections is an editorial interpretation. [Project source](https://chatgpt.com/library?file_id=libfile_eafe6b3a22f48191b77f60bf53889dae&account_id=personal)
- **S-EXULT · Exult GOML v0.1 specimen.** exult-goml-v0.1.json, lines 1–43 The specimen establishes a modeled distinction. It supplies no direct observation from a running game. [Project source](https://chatgpt.com/library?file_id=libfile_dbfc34af5160819186c36454ec77cfba&account_id=personal)
- **S-T2 · Constitutional Compiler Turn 2 evidence packet.** MCCT-MATURITY-T2-R001-EVIDENCE.zip; replay/summary.json and handoff Record-level description only. This edition performed no rerun of the experiments. [Project source](https://chatgpt.com/library?file_id=libfile_fde3_f-35656443e6d08191ab20222c78398c56_c28decf2ed1c8191a3ff30703f500e99&account_id=personal)
- **S-T6 · Constitutional Compiler Turn 6 evidence packet.** MCCT-MATURITY-T6-R001-EVIDENCE.zip; summary.json and REVIEW-HANDOFF.md Information-only packet with bounded results. Counts describe the recorded cases and scopes. No rerun or live observation in this edition. [Project source](https://chatgpt.com/library?file_id=libfile_fde3_f-73e644f57d508191808e9f3e87f22dd1_c28decf2ed1c8191a3ff30703f500e99&account_id=personal)
- **S-NOV4 · Author’s model/realization boundary.** Project conversation on 2026-11-04, 20:48:22 UTC Grounds the author’s framing. A validated binding for a particular receiver needs direct evidence.
- **S-GOML-JULY · Governed Operational Modeling Layer, v0.1 draft.** GOML_SPEC_v0_1_DRAFT.md, July 7, sections 0–2 Explicitly draft. Establishes a source-scoped sense and the layer/representation distinction. [Project source](https://chatgpt.com/library?file_id=libfile_7fac894db8e88191b1589a7f278eed84&account_id=personal)
- **S-REDUCED · Reduced Governed Semantic Models as Composable MCIR-Like Artifacts.** June 29, sections 0–1 Precedent for separating a reusable semantic artifact from its applications and judgments. [Project source](https://chatgpt.com/library?file_id=libfile_85f26a8f2aa08191977fc99be3021f2f&account_id=personal)
- **S-T4 · Constitutional Compiler Turn 4 R003 evidence.** MCCT-MATURITY-T4-R003-EVIDENCE/cases.json, aggregate_input_boundary Scoped evidence of a frontend input gate for recorded profiles. Its figures describe input bytes. [Project source](https://chatgpt.com/library?file_id=libfile_fde3_f-c6c7cf9288308191be84a04b2f498c7d_c28decf2ed1c8191a3ff30703f500e99&account_id=personal)

## Local standing and verification

This is a new first edition with an independent topic namespace. The object structure, exact topic closure, derived indexes, source ceilings, typed references and separate semantic/integrity checks adapt the FAAC r017 pattern. No previous CCO revisions are asserted. Historical migration material, subject-specific FAAC object types and its incident simulations have no role in this conceptual issue. The reader itself is a projection. All facts needed to interpret the included graph are present in its envelopes.

From the extracted package root run `python3 validate.py` and `python3 validate_semantic.py`. Both use the Python standard library and read only local files. The first verifies commitments and membership. The second verifies the declared reference contracts, case-edge endpoint types, coverage and modality distinctions. Their PASS applies to the named rules over these bytes. Native admission, source truth, semantic entailment, corpus reproduction and release authority all require their own evidence.
