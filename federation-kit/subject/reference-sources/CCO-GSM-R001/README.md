# Constitutional Computing Ontology

**Governed Semantic Model · local conceptual candidate r001 · 26 November 2026**

Start with [the reader](projections/CCO_GSM_Reader_r001.md). It gives the argument, thirteen modeling jurisdictions, the source-scoped terminology, the worked cases and the remaining decisions. The structured topic is defined by its exact object membership in [the closure](closures/CCO_TOPIC_CLOSURE_R001.json).

## Enter the graph

| If you want to examine | Begin with |
|---|---|
| Topic and its branches | TOPIC-CCO |
| GOML’s two source-scoped expansions | C-GOML, C-GOML-JULY, Q-GOML-NAME |
| GOML, GSOL, MCIR and the correspondence/admission record | B-GOML, B-GSOL, B-MCIR, B-CAR |
| Native home and correspondence | H-MODEL, H-REAL, H-CO and O-MS, O-SB, O-ME |
| Decisions made differently by the twelve domains and governance | The projection and coverage_row indexes |
| Whether a quantity was declared, established, committed or observed | J-DEC, J-EST, J-CMT, J-OBS |
| A complete small relation graph | X-BUILD and the case_edge index |
| Directly identifiable precedents in compiler records | C-T2, C-T4, C-T6 and their source cards |
| Limits, counterexamples and questions | The non_implication, counterfactual_case and open_question indexes |

Keys resolve through [the current-object index](indexes/CURRENT_OBJECT_INDEX.json). Each returned path leads to a typed envelope. Read its standing, provenance and content, then follow a link in the same closure. A local key in isolation may be rebound in a future edition. Retain the closure or full address when citing exact content.

## Verify the downloaded model

Requires Python 3. Run from the extracted directory.

```sh
python3 validate.py
python3 validate_semantic.py
```

The integrity check enumerates current objects, recomputes the complete envelope addresses, cross-checks the indexes and exact topic closure, and compares payload bytes to the manifest, root and checksum listing. The semantic check enforces the reference-type registry, validates the illustrative edges against their relation signatures, accounts for each modeling jurisdiction, checks standing classes, and requires claims and counterexamples to carry limits and warrants. The generated validation report records the scope of these checks. A future reader can rerun both commands offline. Commitments rely on an independently held expected hash for protection against wholesale replacement. No signature or publication mandate accompanies this candidate.

## Reading standing

| Standing on an object | What the object offers |
|---|---|
| SOURCE_LOCATOR | A source coordinate, its role and an evidence ceiling. The source bytes are external. |
| SOURCE_ATTRIBUTED | A statement attributable to a particular source and edition. |
| PROJECT_REPORTED | A project participant’s description, with its attribution. |
| INSPECTED_ARTIFACT | A recorded feature observed in identified source material. Execution claims need their own records. |
| PROPOSED_DEFINITION / PROPOSED_CROSSWALK / DESIGN_HYPOTHESIS | Proposed distinctions, correspondences or theses subject to change. |
| COUNTEREXAMPLE / ILLUSTRATIVE | A constructed example for separating claims and testing definitions. |
| CARTOGRAPHIC_ONLY | A relation between the study’s topic and specified grounds, with verification still needed. |
| OPEN | An unresolved question with an intelligible condition for resolution. |
| LOCAL_CANDIDATE | Editorial standing of this first-edition topic. |

## Relationship to FAAC r017

The supplied FAAC model furnished the local topic-crystal pattern. This adaptation preserves one immutable envelope per distinction, stable keys, independent exact-address membership, typed reference declarations, derived display, scoped standing, checksums, and separate integrity and semantic verification. It declares a distinct namespace and serialization profile. FAAC’s historical chain, domain evidence and special-purpose tests belong to its original topic. This edition has no CCO predecessor. Terms in the new content and index keys are local. Native GSM admission, DKN publication and ratification require acts and evidence beyond this archive.

A revision may retain a concept’s stable key while minting a new envelope address. A successor should identify its predecessor closure, preserve superseded addresses, and explain changes to native homes, correspondences, evidence ceilings and domain boundaries. Retain the local standing of each source on import.
