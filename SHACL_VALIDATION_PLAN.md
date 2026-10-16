# SHACL and data validation plan

SHACL validates RDF export contracts; PostgreSQL constraints and a validation job enforce graph-specific and temporal invariants before export/publication. Fixtures are synthetic and must be labeled `SYNTHETIC`; never treat them as official exam coverage.

## Required checks

1. **Unique identifiers:** primary key uniqueness in PostgreSQL; stable IRI collision and duplicate canonical ID check in export.
2. **Relation direction/domain/range:** every relation type has declared subject/object kinds and inverse policy; reject wrong endpoint types and unsupported direction. Verify inverse consistency and symmetric edge policy.
3. **Dangling references:** all concept, criterion item, source locator, content, skill and role references resolve. Every item belongs to exactly one credential version.
4. **Prerequisite cycles:** active approved `prerequisiteOf` edges are acyclic. Broader/narrower hierarchy cycles are also rejected.
5. **Source completeness:** publishable official facts, relations, mappings and exam items require a resolvable source document and pinpoint locator, version and valid interval. Record captured date and digest when available.
6. **Auto-mapping gate:** machine-proposed mapping cannot exceed `PROPOSED`; cannot appear in learner-facing export. Promotion requires source verification, human reviewer, rationale and review timestamp.
7. **Rights gate:** content cannot be publishable unless its own current rights attestation is `AUTHORIZED`, evidence/basis is present, review is approved, and the attestation has not expired. Denied, unknown, pending or restricted content is held.
8. **Version validity:** `valid_to > valid_from`; map only to item version active at its cited time; reject overlapping active versions unless explicitly allowed and reviewed. Keep historical superseded records.
9. **Evidence boundaries:** learner evidence is not ontology, cannot mutate canonical concept facts, and synthetic authority remains distinguishable. Projection must be reproducible and scoped.
10. **Fact clarity:** official facts, interpretations, hypotheses and synthetic claims have distinct epistemic kinds. Contradictions are retained and escalated rather than silently overwritten.

## SHACL shape groups

Define shapes for `skos:Concept` (ID, prefLabel by language, definition); mapping resource (exactly one ExamItem and Concept, version, lifecycle state, source locator); relation assertion (typed predicate, endpoints, source, confidence range `[0,1]`, review status and valid interval); content resource (rights attestation + authorized state for public graph); and credential version (programme type, authority/source, valid interval). SHACL-SPARQL or a separate graph-validation job checks cycles, inverse direction, version overlap, and composite provenance conditions.

## Fixture and result contract

Use deliberately synthetic concepts/edges including one valid example, one dangling reference, one reversed relation, one prerequisite cycle, one source-less publishable mapping, one unreviewed generated mapping, and one rights-unknown item. Expected result: only valid synthetic records pass shape checks; each invalid fixture produces a stable error code and offending ID. Fixtures do not prove current official curriculum coverage. Do not run against a production or remote database.
