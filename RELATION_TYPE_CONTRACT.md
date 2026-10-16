# Typed relation contract

Every relation is a directed, typed assertion, not a free-text association. Store subject, predicate, object, evidence sources, confidence, review state, valid-time interval, assertion time, reviewer and optional supersession reference. Confidence is a calibrated editorial estimate in `[0,1]`, not probability of learner mastery.

| Predicate | Direction / meaning | Constraints |
|---|---|---|
| `broader` | specific concept → broader concept | Inverse of `narrower`; acyclic hierarchy per scheme; do not infer identity. |
| `narrower` | broad concept → specific concept | Inverse of `broader`; same hierarchy constraints. |
| `related` | subject concept → related object concept | Symmetric for query/export; persist one canonical orientation or reciprocal pair policy consistently. No implication of equivalence. |
| `prerequisiteOf` | prerequisite concept → concept it prepares for | Directed; must be acyclic among active approved edges. Evidence should establish learning dependency. |
| `assesses` | question/exercise/criterion → concept or skill | Subject must be an assessment-bearing entity. Specify assessment target and rubric/version. |
| `assessedBy` | concept/skill → question/exercise/criterion | Inverse of `assesses`; one orientation is canonical in storage. |
| `implements` | standard/control/policy concept → mechanism or practice concept | Source must support implementation semantics; not a generic related edge. |
| `mitigates` | control/defense concept → threat/vulnerability concept | Direction is defense toward risk addressed. Preserve threat model/context. |
| `mappedTo` | credential exam item → canonical concept | Mapping record stores credential version and stage; only publish when gate passes. |
| `sameAs` | entity → entity asserted identical | Requires authoritative identity evidence; prohibited for lexical similarity alone. |
| `supersedes` | newer version/entity → older version/entity | Requires source-backed succession; valid-time history retained. |
| `requiresSkill` | role → skill | Role requirement, not evidence that an individual has the skill. |
| `develops` | learning content/exercise → skill | Requires reviewed rubric or stated learning outcome. |

Direction is never flipped in UI ad hoc. Inverses are declared in the relation-type registry. For relations not listed, create a reviewed relation type with entity domain/range, inverse policy, symmetry, transitivity, cycle policy, and RDF mapping before use.

Lifecycle: `PROPOSED`, `SOURCE_VERIFIED`, `EXPERT_APPROVED`, `PUBLISHABLE`, `REJECTED`, `SUPERSEDED`. Publishable requires an active interval, at least one pinpoint source for factual/official assertions, reviewer identity, relation-specific checks, and no unresolved contradiction. Confidence alone cannot advance state. `SYNTHETIC` edges are isolated from production exports.
