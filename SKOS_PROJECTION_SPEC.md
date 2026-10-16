# SKOS / RDF projection specification

The PostgreSQL canonical model emits a deterministic, read-only RDF projection. It is a rebuildable export, never an authority. Export provenance includes generated time, schema version, source database snapshot/watermark and export digest. No learner identity, learner evidence, private notes, or rights-restricted content bodies are exported.

## Mapping

- Concept → `skos:Concept`; concepts are grouped under a project ontology `skos:ConceptScheme`.
- Preferred labels → one `skos:prefLabel` per language; aliases → `skos:altLabel`; definition → `skos:definition`; scope note → `skos:scopeNote`.
- `broader` / `narrower` → `skos:broader` / `skos:narrower`; `related` → `skos:related`; only reviewed identity → `owl:sameAs` (avoid unless required and rigorously justified).
- Credential, programme, version, official criterion item, source, content, skill and role are project vocabulary resources with stable IRIs under a controlled base, not SKOS concepts by default.
- Exam item to concept mapping becomes a reified mapping resource carrying credential version, mapping kind, confidence, lifecycle status, source locator, valid dates and reviewer. A simple SKOS mapping predicate alone loses required provenance and is insufficient.
- Typed relation assertions are reified RDF resources with subject, predicate, object, confidence, review state, source locator, valid interval and reviewer. Export only `PUBLISHABLE` by default; an editorial export may include other states in a separate named graph.

Language tags are mandatory for human labels. Canonical IDs map to stable IRIs; labels never mint IRIs. Provenance may use PROV-O terms when deployed, while preserving the database relation identifiers. External graph tools consume snapshot exports and have no write credentials.
