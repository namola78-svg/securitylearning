"""Read-only editorial checks. No network, example execution or approval writes.

Uses the existing structural schema subset checker; this is not a claim of
full JSON Schema 2020-12 engine conformance or an approved runtime DTO.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from collections import Counter
from pathlib import Path
from urllib.parse import unquote, urlsplit

from integration_contract_validation import _schema_errors

ROOT = Path(__file__).resolve().parents[1]
VALIDATION = ROOT / "content" / "validation"
PIN = "014315756832f43234e0d24351c703edc502cb4a"
BUNDLE_PATH = "ontology/QNET_INFO_PROCESS_ENGINEER_REVISED_DRAFTS_20261020.json"
REVIEW_PATH = "ontology/QNET_INFO_PROCESS_ENGINEER_VERSIONED_REVIEW_WORKSHEET_20261023.json"
BUNDLE_BLOB = "39991e71476f53247f6335194806c80c72c50789"
CATALOG_SHA256 = "f3176948554a07dd5323f19a6444e3532541aa953d5a9842aaf2d4c9d0e8f6a9"
SOURCE_KINDS = {"lesson": "Lesson", "objective": "LearningObjective", "block": "ContentBlock",
                "question": "Question", "flashcard": "Flashcard", "practice": "PracticalExercise",
                "reference": "TechnicalReference"}


# Exact #93 historical records without local snapshots remain HOLD, never approval.
UNCAPTURED_TECHNICAL_SOURCE_PINS = {
    ('editorial:20261024:requirements-review:1', 'N1'): '53f668fb86976f11bf0cfd95e8b3a733ddd75ea829869f82cdee620f37c38272',
    ('editorial:20261024:requirements-review:1', 'N2'): '1819a165763dbe2828ea333fd1f2df9d509e2268d4120ccb74898834c8a448e2',
    ('editorial:20261024:analysis-model-review:1', 'N3'): 'ff8667cdb00a186af969eeaad82a1b4e1bd3afc8d45ffbc2afecb8950fa1fe44',
    ('editorial:20261024:data-structure:1', 'T-NIST-1'): 'a029e115e2f8efbf8dbad46f79bbffd95589d89e7f5b31b9520a98ca812e9383',
    ('editorial:20261024:stack:1', 'T-NIST-2'): 'dae5babb876ff7371a43324bd5a0ae36cd14eab42dbe66fc558cd7c73815db05',
    ('editorial:20261024:queue:1', 'T-NIST-3'): '91ebe6dd7ef04d37cfbc61a099128a89562d0748917de9ffb40a55a8a83a1dda',
    ('editorial:20261024:list:1', 'T-NIST-4'): '7e85990da58ac8fb3b3e501f7d302c0bca0163bc4e037b90799c311b971b22f3',
}


def semantic_hash(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
                                     separators=(",", ":"), allow_nan=False).encode()).hexdigest()


def pointer(value, ref):
    """RFC 6901, including strict array indices (never Python negative indices)."""
    if not isinstance(ref, str) or (ref and not ref.startswith("/")):
        raise ValueError("invalid JSON pointer")
    if not ref:
        return value
    for raw in ref[1:].split("/"):
        if re.search(r"~(?![01])", raw):
            raise ValueError("invalid pointer escape")
        token = raw.replace("~1", "/").replace("~0", "~")
        if isinstance(value, list):
            if not re.fullmatch(r"0|[1-9][0-9]*", token):
                raise ValueError("invalid array index")
            value = value[int(token)]
        elif isinstance(value, dict):
            value = value[token]
        else:
            raise ValueError("pointer traverses scalar")
    return value


def strict_json(path):
    def pairs(items):
        out = {}
        for k, v in items:
            if k in out:
                raise ValueError("duplicate JSON member: " + k)
            out[k] = v
        return out
    def bad_constant(value):
        raise ValueError("non-finite JSON number: " + value)
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=pairs,
                      parse_constant=bad_constant)


def walk(value, location=""):
    if isinstance(value, dict):
        yield location, value
        for k, child in value.items():
            yield from walk(child, location + "/" + k.replace("~", "~0").replace("/", "~1"))
    elif isinstance(value, list):
        for i, child in enumerate(value):
            yield from walk(child, location + "/" + str(i))


class Checker:
    def __init__(self, root):
        self.root = Path(root).resolve()
        self.content = self.root / "content"
        self.errors = []
        self.warnings = []
        self.inputs = {}
        self.cache = {}
        self.module_ids = set()
        self.editorial_ids = set()
        self.module_count = 0
        self.asset_count = 0
        self.technical_source_count = 0
        self.technical_capture_count = 0
        self.technical_capture_holds = []
        self.technical_coverage_count = 0
        self.technical_requirement_pairs = 0
        self.definition_coverage_count = 0
        self.definition_requirements = 0
        self.shared_definition_links = []
        self.schema = strict_json(VALIDATION / "editorial-integrity.schema.json")
        catalog_path = VALIDATION / "ontology-catalog.json"
        if hashlib.sha256(catalog_path.read_bytes()).hexdigest() != CATALOG_SHA256:
            raise ValueError("pinned ontology catalog hash mismatch")
        self.catalog = strict_json(catalog_path)

    def error(self, code, file, at="", detail=""):
        self.errors.append({"code": code, "file": Path(file).relative_to(self.root).as_posix(),
                            "at": at, "detail": detail})

    def require(self, ok, code, file, at="", detail=""):
        if not ok:
            self.error(code, file, at, detail)

    def read(self, path):
        path.resolve().relative_to(self.content.resolve())
        if path not in self.cache:
            self.inputs[path.relative_to(self.root).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
            self.cache[path] = strict_json(path) if path.suffix == ".json" else path.read_text(encoding="utf-8")
        return self.cache[path]

    def local(self, base, ref, origin, at="", fragment=None):
        """Resolve only under content, checking symlinks before reading anything."""
        try:
            if not isinstance(ref, str) or not ref or "\\" in ref:
                raise ValueError("relative path required")
            parsed = urlsplit(ref)
            if parsed.scheme or parsed.netloc or parsed.query or Path(unquote(parsed.path)).is_absolute():
                raise ValueError("relative local path required")
            target = (base / unquote(parsed.path)).resolve()
            target.relative_to(self.content.resolve())
            if not target.is_file():
                raise ValueError("file missing")
            value = self.read(target)
            anchor = fragment if fragment is not None else unquote(parsed.fragment)
            if anchor:
                if target.suffix == ".json":
                    pointer(value, anchor)
                elif target.suffix in {".md", ".svg"}:
                    if anchor not in anchors(value):
                        raise ValueError("anchor missing: " + anchor)
                else:
                    raise ValueError("unsupported fragment target")
            return target, value
        except (ValueError, OSError, KeyError, IndexError, TypeError) as exc:
            self.error("LOCAL_REFERENCE_INVALID", origin, at, str(exc))
            return None, None

    def structure(self, data, kind, path):
        errors = _schema_errors(data, self.schema["$defs"][kind], self.schema, "$")
        for e in errors:
            self.error("STRUCTURE_INVALID", path, e)
        return not errors

    def unique(self, items, key, file, at):
        ids = [x.get(key) for x in items]
        self.require(len(ids) == len(set(ids)), "DUPLICATE_ID", file, at)

    def define_editorial_id(self, eid, file, at=""):
        self.require(eid not in self.editorial_ids, "DUPLICATE_EDITORIAL_ID", file, at)
        self.editorial_ids.add(eid)

    def lesson_identity(self, module, snapshot, file):
        """Bind an owner once; snapshot copies and asset references are not owners."""
        lessons = [e for e in snapshot.get("entities", []) if e.get("kind") == "Lesson"]
        asset = next((a for a in module["assetReviewRecords"] if a["id"] == "LESSON"), {})
        identities = [node[key] for node, key in ((module, "editorialEntityId"), (asset, "sourceEntityId"),
                      (module["integratedSource"], "entityId"), (module["integratedSource"], "sourceEntityId")) if key in node]
        for node in (asset, module["integratedSource"]):
            refs = [node.get("sourceReference"), node.get("currentSourceReference")]
            refs += node.get("sourceReferences", [])
            for ref in refs:
                if isinstance(ref, dict) and "snapshotFile" in ref:
                    identities.extend(ref[key] for key in ("entityId", "sourceEntityId") if key in ref)
        if identities:
            owner = identities[0]
            self.require(all(eid == owner for eid in identities), "LESSON_IDENTITY_MISMATCH", file)
        elif len(lessons) == 1:
            # C02/C03 use historical snapshot-level metadata; keep it unchanged.
            owner = lessons[0]["id"]
        else:
            self.error("LESSON_OWNER_UNRESOLVED", file)
            return
        self.require(sum(e["id"] == owner for e in lessons) == 1,
                     "LESSON_CAPTURE_IDENTITY_MISMATCH", file)
        self.define_editorial_id(owner, file, "/lessonIdentity")
        return owner

    def protected(self, data, file):
        guards = {"publishable": False, "publicationDecision": "HOLD", "rightsStatus": "UNKNOWN",
                  "canonicalConceptId": None, "officialExamItemId": None,
                  "canonicalApproval": None, "personalDirectReviewRecorded": False,
                  "mappingStage": "PROPOSED", "matchKind": "UNRESOLVED"}
        guards.update({k: 0 for k in ("canonicalWrites", "officialMappingsCreated", "mappingPromotions",
                                      "reusePermissionsGranted", "learnerEvidenceWrites")})
        for at, node in walk(data):
            for key, expected in guards.items():
                if key in node:
                    valid = type(node[key]) is type(expected) and node[key] == expected
                    if key == "learnerEvidenceWrites":
                        valid = type(node[key]) in (int, bool) and node[key] == 0
                    self.require(valid,
                                 "AUTHORITY_ESCALATION", file, at + "/" + key)

    def source_kind(self, entity, file, at, expected_kind=None):
        """Check captured type and stable ID namespace, without interpreting text."""
        eid = entity.get("id")
        match = re.fullmatch(r"editorial:([^:]+):[^:]+", eid) if isinstance(eid, str) else None
        declared = SOURCE_KINDS.get(match[1]) if match else None
        self.require(declared is not None and entity.get("kind") == declared,
                     "SOURCE_ENTITY_KIND_MISMATCH", file, at)
        if expected_kind:
            self.require(entity.get("kind") == declared == expected_kind,
                         "SOURCE_ROLE_KIND_MISMATCH", file, at)

    def source_ref(self, node, module, base, file, at, expected_kind=None):
        """Accept both historical local pointers and original bundle pointers.

        entityPointers is authoritative for the latter. Never index the compact
        snapshot using an original bundle index or silently repair either form.
        """
        refs = [node.get("sourceReference"), node.get("currentSourceReference")]
        refs += node.get("sourceReferences", [])
        if "snapshotFile" in node and ("entityId" in node or "sourceEntityId" in node):
            refs.append(node)
        refs = [r for r in refs if isinstance(r, dict) and "snapshotFile" in r]
        entity_id = node.get("sourceEntityId")
        if entity_id:
            self.require(bool(refs), "SOURCE_REFERENCE_REQUIRED", file, at)
        for r in refs:
            target, snap = self.local(base, r.get("snapshotFile"), file, at)
            if not isinstance(snap, dict):
                continue
            try:
                if "entityId" in r and "sourceEntityId" in r:
                    self.require(r["entityId"] == r["sourceEntityId"],
                                 "SOURCE_ID_ALIAS_MISMATCH", file, at)
                eid = r.get("entityId", r.get("sourceEntityId"))
                self.require(eid == entity_id or entity_id is None, "SOURCE_ID_MISMATCH", file, at)
                entities = snap["entities"]
                matches = [e for e in entities if e["id"] == eid]
                if len(matches) != 1:
                    raise ValueError("source entity missing or ambiguous")
                entity = matches[0]
                self.source_kind(entity, file, at, expected_kind)
                self.require(r.get("entitySha256") == semantic_hash(entity), "SOURCE_ENTITY_HASH_MISMATCH", file, at)
                if "sourceObjectiveIds" in node:
                    self.require(node["sourceObjectiveIds"] == entity.get("objectiveIds"),
                                 "SOURCE_OBJECTIVE_CAPTURE_MISMATCH", file, at)
                captured = snap["source"]["entityPointers"][eid]
                if "capturedLibraryEntityPointer" in r:
                    self.require(pointer(snap, r["jsonPointer"]) == entity,
                                 "SNAPSHOT_POINTER_MISMATCH", file, at)
                    self.require(r["capturedLibraryEntityPointer"] == captured,
                                 "SOURCE_POINTER_MISMATCH", file, at)
                else:
                    self.require(r.get("jsonPointer") == captured, "SOURCE_POINTER_MISMATCH", file, at)
                aliases = {"libraryFileId": "libraryFileId", "versionId": "versionId",
                           "libraryVersionId": "versionId", "modifiedAt": "modifiedAt",
                           "libraryModifiedAt": "modifiedAt"}
                for key, source_key in aliases.items():
                    if key in r:
                        self.require(r[key] == snap["source"].get(source_key),
                                     "SOURCE_VERSION_MISMATCH", file, at + "/" + key)
                for key in ("entitiesSha256", "snapshotEntitiesSha256"):
                    if key in r:
                        self.require(r[key] == snap["entitiesSha256"], "SNAPSHOT_HASH_MISMATCH", file, at)
            except (KeyError, IndexError, TypeError, ValueError) as exc:
                self.error("SOURCE_REFERENCE_INVALID", file, at, str(exc))

    def review_ref(self, ref, target_id, file, at):
        rows = self.catalog["reviewItems"]
        row = next((r for r in rows if r["reviewId"] == ref.get("reviewId")), None)
        self.require(row is not None and row["targetId"] == target_id,
                     "REVIEW_BINDING_MISMATCH", file, at)
        self.require(ref.get("commit") == PIN and ref.get("path") == REVIEW_PATH,
                     "REVIEW_PIN_MISMATCH", file, at)
        if row and "subjectBindingSha256" in ref:
            self.require(ref["subjectBindingSha256"] == row["subjectBindingSha256"],
                         "REVIEW_HASH_MISMATCH", file, at)

    def technical_source(self, source, module, base, file, at):
        """Bind reference records without treating reused citations as definitions."""
        before_errors = len(self.errors)
        self.technical_source_count += 1
        self.require(isinstance(source.get("id"), str) and bool(source["id"]),
                     "TECHNICAL_SOURCE_LOCAL_ID_REQUIRED", file, at)
        refs = [source[key] for key in ("sourceReference", "currentSourceReference") if key in source]
        extra = source.get("sourceReferences", [])
        if not isinstance(extra, list) or not all(isinstance(r, dict) for r in refs + extra):
            self.error("TECHNICAL_SOURCE_REFERENCE_INVALID", file, at)
            return
        refs += extra
        if "snapshotFile" in source:
            refs.append(source)
        ids = [source[key] for key in ("editorialEntityId", "sourceEntityId") if key in source]
        if "snapshotFile" in source and "entityId" in source:
            ids.append(source["entityId"])
        self.require(all(isinstance(eid, str) and re.fullmatch(r"editorial:reference:[^:]+", eid) for eid in ids),
                     "TECHNICAL_SOURCE_ID_INVALID", file, at)
        self.require(bool(ids) == bool(refs), "TECHNICAL_SOURCE_REFERENCE_REQUIRED", file, at)
        for ref in refs:
            captured_ids = [ref[key] for key in ("entityId", "sourceEntityId") if key in ref]
            self.require(bool(captured_ids) and bool(ids) and all(eid == ids[0] for eid in ids + captured_ids),
                         "TECHNICAL_SOURCE_ID_MISMATCH", file, at)
        has_capture = any("snapshotFile" in ref for ref in refs)
        if has_capture:
            self.technical_capture_count += 1
        else:
            baseline_match = semantic_hash(source) == UNCAPTURED_TECHNICAL_SOURCE_PINS.get((module["moduleId"], source.get("id")))
            self.require(baseline_match, "TECHNICAL_SOURCE_CAPTURE_REQUIRED", file, at)
            self.technical_capture_holds.append({"file": file.relative_to(self.root).as_posix(), "at": at,
                "id": source.get("id"), "status": "HOLD", "snapshotValidation": "NOT_RUN",
                "historicalBaselineMatch": baseline_match,
                "reason": "NO_LOCAL_SNAPSHOT_NOT_SOURCE_OR_RIGHTS_APPROVAL"})
        self.source_ref(source, module, base, file, at, "TechnicalReference")
        return set(ids) if has_capture and len(self.errors) == before_errors else set()

    def technical_coverage(self, module, practice, snapshot, owner, captured_ids, file, practice_file):
        """Check declared dependencies, without adopting every contextual capture."""
        lessons = [e for e in snapshot.get("entities", []) if e.get("id") == owner and e.get("kind") == "Lesson"]
        if len(lessons) != 1:
            return  # Lesson identity errors are reported by the existing check.
        self.technical_coverage_count += 1
        required = set()

        def include(values, origin, at):
            valid = isinstance(values, list) and all(isinstance(eid, str) and
                re.fullmatch(r"editorial:reference:[^:]+", eid) for eid in values)
            self.require(valid, "TECHNICAL_REFERENCE_LIST_INVALID", origin, at)
            if valid:
                required.update(values)

        include(lessons[0].get("referenceIds"), file, "/integratedSource/referenceIds")
        for data, origin in ((module, file), (practice, practice_file)):
            for at, node in walk(data):
                if "referenceEntityIds" in node:
                    include(node["referenceEntityIds"], origin, at + "/referenceEntityIds")
        self.technical_requirement_pairs += len(required)
        self.require(required.issubset(captured_ids), "TECHNICAL_SOURCE_COVERAGE_MISSING", file, "/technicalSources",
                     ",".join(sorted(required - captured_ids)))
        historical = {local_id for module_id, local_id in UNCAPTURED_TECHNICAL_SOURCE_PINS if module_id == module["moduleId"]}
        listed_local_ids = {source.get("id") for source in module["technicalSources"]}
        self.require(historical.issubset(listed_local_ids), "TECHNICAL_SOURCE_HISTORY_MISSING", file, "/technicalSources",
                     ",".join(sorted(historical - listed_local_ids)))

    def linked_shared_definitions(self, module, file):
        """Resolve explicit shared links; they reference owners, never define them."""
        links = module.get("linkedSharedExercises", [])
        if not isinstance(links, list) or not all(isinstance(link, dict) for link in links):
            self.error("SHARED_DEFINITION_LINK_INVALID", file, "/linkedSharedExercises")
            return set()
        ids = set()
        for i, link in enumerate(links):
            at = "/linkedSharedExercises/" + str(i)
            eid = link.get("sourceEntityId")
            valid = isinstance(eid, str) and bool(re.fullmatch(r"editorial:practice:[^:]+", eid))
            self.require(valid and eid not in ids, "SHARED_DEFINITION_LINK_INVALID", file, at)
            if not valid:
                continue
            before = len(self.errors)
            self.source_ref(link, module, file.parent, file, at, "PracticalExercise")
            target, practice = self.local(file.parent, link.get("file"), file, at)
            owner_path, owner = self.local(file.parent, link.get("metadata"), file, at)
            try:
                locator = link.get("jsonPointer")
                if not isinstance(locator, str) or not re.fullmatch(r"/exercises/(0|[1-9][0-9]*)", locator):
                    raise ValueError("shared exercise pointer required")
                exercise = pointer(practice, locator)
                if not isinstance(owner, dict) or owner_path.name != "metadata.json":
                    raise ValueError("shared metadata owner required")
                declared, _ = self.local(owner_path.parent, owner.get("files", {}).get("PRACTICE"), file, at)
                self.require(target is not None and target == declared
                             and owner.get("format") == "securitylearning.editorial-shared-case-metadata"
                             and practice.get("format") == "securitylearning.editorial-shared-case-practice"
                             and owner.get("caseId") == practice.get("caseId")
                             and exercise.get("sourceEntityId") == eid
                             and exercise.get("id") == link.get("targetId")
                             and link.get("includedInModuleExerciseCount") is False
                             and link.get("includedInModulePoints") is False
                             and link.get("countsAsSingleStandaloneSharedExercise") is True,
                             "SHARED_DEFINITION_LINK_INVALID", file, at)
            except (ValueError, KeyError, IndexError, TypeError, AttributeError):
                self.error("SHARED_DEFINITION_LINK_INVALID", file, at)
            if len(self.errors) == before:
                ids.add(eid)
                self.shared_definition_links.append((eid, file, at))
        return ids

    def definition_coverage(self, module, practice, snapshot, owner, file):
        """Compare only the selected lesson's declared definitions with owners."""
        origins = {file.relative_to(self.root).as_posix(),
                   (file.parent / module["files"]["practice"]).relative_to(self.root).as_posix()}
        if any(error["code"] == "SOURCE_ROLE_KIND_MISMATCH" and error["file"] in origins
               for error in self.errors):
            return  # Preserve the primary role failure; no coverage PASS is claimed.
        lessons = [e for e in snapshot.get("entities", []) if e.get("id") == owner and e.get("kind") == "Lesson"]
        if len(lessons) != 1:
            return  # Existing lesson identity checks fail closed.
        self.definition_coverage_count += 1
        actual = {
            "objectiveIds": {o["sourceEntityId"] for o in module["learningObjectives"]},
            "contentBlockIds": {o["sourceEntityId"] for o in module.get("contentBlocks", [])},
            "questionIds": {o["sourceEntityId"] for o in practice["questions"]},
            "practiceIds": {o["sourceEntityId"] for o in practice["exercises"]},
            "flashcardIds": {o.get("sourceEntityId") for o in module["assetReviewRecords"]
                             if re.fullmatch(r"FC[0-9]+", o["id"])},
        }
        shared = self.linked_shared_definitions(module, file)
        for field, role in (("objectiveIds", "objective"), ("contentBlockIds", "block"),
                            ("questionIds", "question"), ("practiceIds", "practice"),
                            ("flashcardIds", "flashcard")):
            values = lessons[0].get(field)
            valid = isinstance(values, list) and all(isinstance(eid, str) and
                re.fullmatch(r"editorial:" + role + r":[^:]+", eid) for eid in values)
            self.require(valid, "LESSON_DEFINITION_LIST_INVALID", file, "/integratedSource/" + field)
            if not valid:
                continue
            expected = set(values)
            self.require(len(expected) == len(values), "LESSON_DEFINITION_LIST_INVALID", file,
                         "/integratedSource/" + field)
            self.definition_requirements += len(expected)
            owned = actual[field]
            linked = shared if field == "practiceIds" else set()
            self.require(expected == owned | linked and not owned.intersection(linked),
                         "LESSON_DEFINITION_COVERAGE_MISMATCH", file, "/integratedSource/" + field)

    def ontology(self, m, file):
        binding = m["conceptBinding"]
        cid = binding["candidateId"]
        row = next((r for r in self.catalog["concepts"] if r["candidateId"] == cid), None)
        if row is None:
            self.error("UNKNOWN_CONCEPT", file, "/conceptBinding")
            return
        for k in ("definitionRevision", "definitionKo", "definitionReviewState", "canonicalConceptId"):
            self.require(binding.get(k) == row[k], "CONCEPT_DEFINITION_MISMATCH", file, "/conceptBinding/" + k)
        for k, expected in {"repository": "namola78-svg/securitylearning", "commit": PIN,
                            "path": BUNDLE_PATH, "blobSha": BUNDLE_BLOB,
                            "jsonPointer": row["jsonPointer"]}.items():
            self.require(binding.get(k) == expected, "CONCEPT_PIN_MISMATCH", file, "/conceptBinding/" + k)
        self.review_ref(binding["reviewRef"], cid, file, "/conceptBinding/reviewRef")
        programme = m["programme"]
        versions = {s["version"] for s in self.catalog["sources"] if any(
            x["sourceId"] == s["sourceId"] and x["candidateConceptRef"] == cid for x in self.catalog["mappings"])}
        self.require(programme["id"] == "cred:info_process_engineer" and programme["type"] == "credential"
                     and programme["primaryCriterionVersion"] == ("2026" if "2026" in versions else None)
                     and programme["futureCriterionVersions"] == (["2027-2029"] if "2027-2029" in versions else [])
                     and programme["otherProgrammeMappings"] == [], "PROGRAMME_SCOPE_MISMATCH", file)
        sources = {s["sourceId"]: s for s in self.catalog["sources"]}
        self.unique(m["officialSourceRecords"], "sourceId", file, "/officialSourceRecords")
        expected_source_ids = {x["sourceId"] for x in self.catalog["mappings"] if x["candidateConceptRef"] == cid}
        self.require({s["sourceId"] for s in m["officialSourceRecords"]} == expected_source_ids,
                     "OFFICIAL_SOURCE_SET_MISMATCH", file)
        for source in m["officialSourceRecords"]:
            expected = sources.get(source["sourceId"], {})
            for k, v in expected.items():
                self.require(k in source and source[k] == v, "OFFICIAL_SOURCE_MISMATCH", file,
                             "/officialSourceRecords/" + source["sourceId"] + "/" + k)
        expected_maps = {r["mappingCandidateId"]: r for r in self.catalog["mappings"] if r["candidateConceptRef"] == cid}
        self.unique(m["mappingReferences"], "mappingCandidateId", file, "/mappingReferences")
        self.require({r["mappingCandidateId"] for r in m["mappingReferences"]} == set(expected_maps),
                     "MAPPING_SET_MISMATCH", file)
        for ref in m["mappingReferences"]:
            expected = expected_maps.get(ref["mappingCandidateId"])
            if expected is None:
                self.error("MAPPING_CONCEPT_MISMATCH", file, ref["mappingCandidateId"])
                continue
            for k in ("candidateConceptRef", "sourceId", "sourceLocator", "mappingStage", "matchKind",
                      "canonicalConceptId", "officialExamItemId", "publicationDecision"):
                self.require(ref.get(k) == expected[k], "MAPPING_RECORD_MISMATCH", file,
                             "/mappingReferences/" + ref["mappingCandidateId"] + "/" + k)
            self.require(ref.get("sourceVersion") == sources[expected["sourceId"]]["version"],
                         "CRITERION_VERSION_MISMATCH", file, ref["mappingCandidateId"])
            self.require(ref.get("record") == {"commit": PIN, "path": BUNDLE_PATH,
                                               "jsonPointer": expected["jsonPointer"]},
                         "MAPPING_PIN_MISMATCH", file, ref["mappingCandidateId"])
            self.review_ref(ref["reviewRef"], ref["mappingCandidateId"], file, ref["mappingCandidateId"])

    def module(self, file):
        m = self.read(file)
        if not self.structure(m, "module", file):
            return
        base = file.parent
        self.module_count += 1
        self.require(m["moduleId"] not in self.module_ids, "DUPLICATE_MODULE_ID", file)
        self.module_ids.add(m["moduleId"])
        self.protected(m, file)
        file_targets = {name: self.local(base, ref, file, "/files/" + name)[0]
                        for name, ref in m["files"].items()}
        practice_path, q = self.local(base, m["files"]["practice"], file)
        if not practice_path or not self.structure(q, "practice", practice_path):
            return
        self.protected(q, practice_path)
        self.require(q["moduleId"] == m["moduleId"] and q["moduleRevision"] == m["revision"]
                     and q["locale"] == m["locale"], "MODULE_PRACTICE_MISMATCH", practice_path)
        self.ontology(m, file)
        for coll, source_kind in ((m["learningObjectives"], "LearningObjective"),
                                  (m.get("contentBlocks", []), "ContentBlock"),
                                  (q["questions"], "Question"), (q["exercises"], "PracticalExercise")):
            self.unique(coll, "id", file, "local IDs")
            for item in coll:
                eid = item["sourceEntityId"]
                self.define_editorial_id(eid, file, item["id"])
                self.source_ref(item, m, base, file, item["id"], source_kind)
                if item.get("lessonAnchor"):
                    self.local(base, m["files"]["lesson"], file, item["id"], item["lessonAnchor"])
                if item.get("file"):
                    self.local(base, item["file"], file, item["id"], item.get("fragment"))
        self.source_ref(m["integratedSource"], m, base, file, "/integratedSource", "Lesson")
        self.unique(m["technicalSources"], "id", file, "/technicalSources")
        captured_technical_ids = set()
        for i, source in enumerate(m["technicalSources"]):
            captured_technical_ids.update(self.technical_source(source, m, base, file, "/technicalSources/" + str(i)) or set())
        # Older integratedSource records are snapshot-level rather than entity-level.
        snap_path, snapshot = self.local(base, m["integratedSource"].get("snapshotFile"), file)
        if isinstance(snapshot, dict):
            owner = self.lesson_identity(m, snapshot, file)
            self.technical_coverage(m, q, snapshot, owner, captured_technical_ids, file, practice_path)
            self.definition_coverage(m, q, snapshot, owner, file)
            for key, source_key in {"libraryFileId": "libraryFileId", "versionId": "versionId",
                                    "libraryVersionId": "versionId", "modifiedAt": "modifiedAt",
                                    "libraryModifiedAt": "modifiedAt"}.items():
                if key in m["integratedSource"]:
                    self.require(m["integratedSource"][key] == snapshot["source"].get(source_key),
                                 "SOURCE_VERSION_MISMATCH", file, "/integratedSource/" + key)
            for k in ("entitiesSha256", "snapshotEntitiesSha256"):
                if k in m["integratedSource"]:
                    self.require(m["integratedSource"][k] == snapshot.get("entitiesSha256"),
                                 "SNAPSHOT_HASH_MISMATCH", file, "/integratedSource")
        objectives = {o["id"]: o["sourceEntityId"] for o in m["learningObjectives"]}
        assets = m["assetReviewRecords"]
        self.asset_count += len(assets)
        self.unique(assets, "id", file, "/assetReviewRecords")
        asset_map = {a["id"]: a for a in assets}
        # A valid local file and a valid source capture are separate checks:
        # the reviewed asset must also point to its declared editorial role.
        asset_targets = {"LESSON": (file_targets["lesson"], "learning_content")}
        block_fragments = {}
        for block in m.get("contentBlocks", []):
            block_target = (self.local(base, block["file"], file, block["id"])[0]
                            if block.get("file") else file_targets["lesson"])
            asset_targets[block["id"]] = (block_target, "learning_content")
            block_fragments[block["id"]] = (block.get("lessonAnchor") or block.get("fragment")
                or unquote(urlsplit(block.get("file", "")).fragment))
        for items, kind in ((q["questions"], "question"), (q["exercises"], "practical_exercise")):
            for item in items:
                asset_targets[item["id"]] = (practice_path, kind)
                asset_targets[item["id"] + "-EXPLANATION"] = (file_targets["answers"], "explanation")
        self.require("LESSON" in asset_map, "LESSON_ASSET_REQUIRED", file)
        for block in m.get("contentBlocks", []):
            asset = asset_map.get(block["id"])
            self.require(asset is not None and asset.get("sourceEntityId") == block["sourceEntityId"],
                         "CONTENT_BLOCK_ASSET_MISMATCH", file, block["id"])
        for a in assets:
            if re.fullmatch(r"FC[0-9]+", a["id"]):
                self.require(isinstance(a.get("sourceEntityId"), str)
                             and a["sourceEntityId"].startswith("editorial:flashcard:"),
                             "CARD_SOURCE_ID_REQUIRED", file, a["id"])
                if isinstance(a.get("sourceEntityId"), str):
                    self.define_editorial_id(a["sourceEntityId"], file, a["id"])
            practice_asset = (a["id"] in asset_targets and asset_targets[a["id"]][1]
                              in {"question", "practical_exercise"})
            if practice_asset:
                self.require("jsonPointer" in a or "fragment" in a, "ASSET_POINTER_REQUIRED", file, a["id"])
            target, data = self.local(base, a["file"], file, a["id"], a.get("fragment"))
            expected_target = asset_targets.get(a["id"])
            if re.fullmatch(r"FC[0-9]+", a["id"]):
                expected_target = (file_targets["lesson"], "learning_content")
            if expected_target:
                self.require(target is not None and target == expected_target[0]
                             and a["kind"] == expected_target[1],
                             "ASSET_ROLE_TARGET_MISMATCH", file, a["id"])
            if a["id"] in block_fragments:
                actual_fragment = a.get("fragment")
                if actual_fragment is None:
                    actual_fragment = unquote(urlsplit(a["file"]).fragment)
                self.require((actual_fragment or "") == block_fragments[a["id"]],
                             "CONTENT_BLOCK_ANCHOR_MISMATCH", file, a["id"])
            if target and ("jsonPointer" in a or (practice_asset and "fragment" in a)):
                try:
                    value = pointer(data, a.get("jsonPointer", a.get("fragment")))
                    self.require(isinstance(value, dict) and value.get("id") == a["id"]
                                 and value.get("sourceEntityId") == a.get("sourceEntityId"),
                                 "ASSET_POINTER_TARGET_MISMATCH", file, a["id"])
                except (ValueError, KeyError, IndexError, TypeError) as exc:
                    self.error("ASSET_POINTER_INVALID", file, a["id"], str(exc))
            role = next((kind for pattern, kind in ((r"Q[0-9]+(?:-EXPLANATION)?", "Question"),
                        (r"EX[0-9]+(?:-EXPLANATION)?", "PracticalExercise"), (r"FC[0-9]+", "Flashcard"),
                        (r"B[0-9]+", "ContentBlock"), (r"LESSON", "Lesson"))
                         if re.fullmatch(pattern, a["id"])), None)
            self.source_ref(a, m, base, file, "/assetReviewRecords/" + a["id"], role)
            if "conceptBindingRef" in a:
                self.require(a["conceptBindingRef"] == "#/conceptBinding" and a.get("programmeRef") == "#/programme",
                             "ASSET_BINDING_MISMATCH", file, a["id"])
        all_items = q["questions"] + q["exercises"]
        self.unique(all_items, "id", practice_path, "questions+exercises")
        question_score = exercise_score = 0
        for i, item in enumerate(all_items):
            at = item["id"]
            self.require(item["conceptCandidateRef"] == m["conceptBinding"]["candidateId"],
                         "ITEM_CONCEPT_MISMATCH", practice_path, at)
            refs = item["objectiveIds"]
            self.require(all(x in objectives for x in refs), "OBJECTIVE_REFERENCE_INVALID", practice_path, at)
            if all(x in objectives for x in refs):
                if "sourceObjectiveIds" in item:
                    same = item["sourceObjectiveIds"] == [objectives[x] for x in refs]
                    if not same:
                        _, reconciliation = self.local(base, m["integratedSource"].get("reconciliationFile"), file, at)
                        variants = reconciliation.get("preservedVariants", []) if isinstance(reconciliation, dict) else []
                        recorded = any(v.get("repositoryId") == at
                                       and v.get("sourceEntityId") == item["sourceEntityId"]
                                       and v.get("sourceObjectiveIds") == item["sourceObjectiveIds"]
                                       and v.get("repositoryObjectiveIdsPreserved") == refs
                                       and v.get("treatment") == "PRESERVED_REPOSITORY_VARIANT_NOT_EXACT_SOURCE_RENDER"
                                       for v in variants)
                        self.require(recorded, "OBJECTIVE_SOURCE_MISMATCH", practice_path, at)
                        if recorded:
                            self.warnings.append({"code": "PRESERVED_OBJECTIVE_VARIANT_REVIEW_HOLD",
                                                  "file": practice_path.relative_to(self.root).as_posix(), "at": at})
                    self.require(all(x in objectives.values() for x in item["sourceObjectiveIds"]),
                                 "SOURCE_OBJECTIVE_REFERENCE_INVALID", practice_path, at)
            self.require(bool(item.get("prompt")) or (bool(item.get("scenario")) and bool(item.get("instructions"))),
                         "ITEM_PROMPT_REQUIRED", practice_path, at)
            if item.get("contextRef"):
                self.local(base, item["contextRef"], practice_path, at)
            self.require(bool(refs) or item.get("alignmentState") == "SCOPE_BOUNDARY_CHECK_NO_OBJECTIVE_FORCED",
                         "OBJECTIVE_LINK_REQUIRED", practice_path, at)
            target, text = self.local(base, item["answerRef"], practice_path, at)
            self.require(target == (base / m["files"]["answers"]).resolve()
                         and urlsplit(item["answerRef"]).fragment == at.lower(),
                         "ANSWER_TARGET_MISMATCH", practice_path, at)
            if text is not None:
                section = anchor_section(text, at.lower())
                for key in ("modelAnswer", "rationale"):
                    if key in item:
                        self.require(normalize(item[key]) in normalize(section),
                                     "ANSWER_TEXT_MISMATCH", practice_path, at + "/" + key)
            self.require(set(item["assetIds"]) == {at, at + "-EXPLANATION"},
                         "ITEM_ASSET_PAIR_MISMATCH", practice_path, at)
            for aid in (at, at + "-EXPLANATION"):
                a = asset_map.get(aid)
                self.require(a is not None and a.get("sourceEntityId") == item["sourceEntityId"],
                             "ITEM_ASSET_MISSING_OR_MISMATCH", practice_path, aid)
                if a and aid.endswith("-EXPLANATION"):
                    self.require(a["file"] == m["files"]["answers"] and a.get("fragment") == at.lower(),
                                 "EXPLANATION_TARGET_MISMATCH", file, aid)
            rubric = item["rubric"]
            self.unique(rubric["criteria"], "id", practice_path, at + "/rubric")
            self.require(sum(c["points"] for c in rubric["criteria"]) == rubric["maxPoints"],
                         "RUBRIC_SCORE_MISMATCH", practice_path, at)
            if i < len(q["questions"]):
                question_score += rubric["maxPoints"]
            else:
                exercise_score += rubric["maxPoints"]
        for key, expected in {"questionMaxPoints": question_score, "exerciseMaxPoints": exercise_score,
                              "totalMaxPoints": question_score + exercise_score}.items():
            self.require(q["scoring"][key] == expected, "SCORING_TOTAL_MISMATCH", practice_path, key)
        for md in base.glob("*.md"):
            text = self.read(md)
            explicit = re.findall(r"\b(?:id|name)=[\"']([^\"']+)[\"']", mask_fenced_code(text))
            self.require(len(explicit) == len(set(explicit)), "DUPLICATE_ANCHOR", md)
            for ref in markdown_links(text):
                if not urlsplit(ref).scheme and not ref.startswith("//"):
                    self.local(base, ref, md)
        for snapfile in base.glob("source.snapshot*.json"):
            snap = self.read(snapfile)
            if not self.structure(snap, "snapshot", snapfile):
                continue
            self.protected(snap, snapfile)
            self.unique(snap["entities"], "id", snapfile, "/entities")
            for i, entity in enumerate(snap["entities"]):
                self.source_kind(entity, snapfile, "/entities/" + str(i))
            self.require(semantic_hash(snap["entities"]) == snap["entitiesSha256"],
                         "SNAPSHOT_HASH_MISMATCH", snapfile)
            entity_ids = {e["id"] for e in snap["entities"]}
            self.require(set(snap["source"]["entityPointers"]) == entity_ids,
                         "SNAPSHOT_POINTER_SET_MISMATCH", snapfile)
            origins = list(snap["source"]["entityPointers"].values())
            self.require(len(origins) == len(set(origins)), "SNAPSHOT_ORIGIN_POINTER_DUPLICATE", snapfile)
            self.require(all(re.fullmatch(r"/entities/(0|[1-9][0-9]*)", x)
                             for x in snap["source"]["entityPointers"].values()),
                         "SNAPSHOT_ORIGIN_POINTER_INVALID", snapfile)

    def candidate_index(self, modules, required):
        """Bind the existing editorial index to current modules, without approval."""
        file = self.content / "CANDIDATE_MODULE_INDEX.json"
        if not file.exists() and not file.is_symlink():
            self.require(not required, "INDEX_REQUIRED", file)
            return
        try:
            index = self.read(file)
            self.require(index["format"] == "securitylearning.editorial-candidate-module-index"
                         and type(index["formatRevision"]) is int and index["formatRevision"] == 1,
                         "INDEX_FORMAT_INVALID", file)
            guards = {"rightsStatus": "UNKNOWN", "publicationDecision": "HOLD", "publishable": False,
                      **{k: 0 for k in ("canonicalWrites", "officialMappingApprovals", "expertApprovals", "rightsApprovals")},
                      **{k: False for k in ("wholeExamCoverageClaim", "otherSixTracksCovered", "mergedToMain", "operationalPublication")}}
            for key, expected in guards.items():
                self.require(key in index and type(index[key]) is type(expected) and index[key] == expected,
                             "INDEX_AUTHORITY_INVALID", file, "/" + key)
            self.protected(index, file)
            baseline = index["ontologyBaseline"]
            self.require(baseline["commit"] == PIN and baseline["bundleBlob"] == BUNDLE_BLOB,
                         "INDEX_ONTOLOGY_PIN_MISMATCH", file, "/ontologyBaseline")
            rows = index["modules"]
            if not isinstance(rows, list) or not all(isinstance(row, dict) for row in rows):
                raise ValueError("module index rows must be objects")
            for key in ("candidateId", "moduleId"):
                self.unique(rows, key, file, "/modules/" + key)
            expected_paths, mapping_ids = set(), []
            totals = {"candidateModules": len(rows), "unresolvedMappingCandidates": 0,
                      "repositoryQuestions": 0, "repositoryCards": 0, "repositoryExercises": 0,
                      "repositoryObjectives": 0, "assetHoldRecords": 0}
            for i, row in enumerate(rows):
                at = "/modules/" + str(i)
                for key, expected in (("publicationDecision", "HOLD"), ("publishable", False)):
                    self.require(key in row and type(row[key]) is type(expected) and row[key] == expected,
                                 "INDEX_AUTHORITY_INVALID", file, at + "/" + key)
                target, data = self.local(self.content, row["files"]["metadata"]["path"], file, at)
                if target is None:
                    continue
                self.require(target not in expected_paths, "INDEX_DUPLICATE_MODULE_PATH", file, at)
                expected_paths.add(target)
                for key, actual in (("moduleId", data["moduleId"]), ("candidateId", data["conceptBinding"]["candidateId"]),
                                    ("definitionRevision", data["conceptBinding"]["definitionRevision"]),
                                    ("moduleRevision", data["revision"]), ("programmeId", data["programme"]["id"])):
                    self.require(row[key] == actual, "INDEX_ID_MISMATCH", file, at + "/" + key)
                for role in ("metadata", "lesson", "practice", "answers"):
                    declaration = row["files"][role]
                    actual_path, _ = self.local(self.content, declaration["path"], file, at + "/files/" + role)
                    intended = target if role == "metadata" else (target.parent / data["files"][role]).resolve()
                    self.require(actual_path == intended, "INDEX_FILE_TARGET_MISMATCH", file, at + "/files/" + role)
                    if actual_path is not None:
                        raw = actual_path.read_bytes()
                        blob = hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
                        self.require(declaration["blobSha"] == blob, "INDEX_BLOB_HASH_MISMATCH", file, at + "/files/" + role)
                _, practice = self.local(target.parent, data["files"]["practice"], file, at)
                counts = {"objectives": len(data["learningObjectives"]), "questions": len(practice["questions"]),
                          "exercises": len(practice["exercises"]),
                          "cards": sum(1 for a in data["assetReviewRecords"] if re.fullmatch(r"FC[0-9]+", a["id"]))}
                self.require(row["repositoryCounts"] == counts and row["assetHoldRecords"] == len(data["assetReviewRecords"]),
                             "INDEX_COUNTS_MISMATCH", file, at)
                for key, field in (("repositoryObjectives", "objectives"), ("repositoryQuestions", "questions"),
                                   ("repositoryExercises", "exercises"), ("repositoryCards", "cards")):
                    totals[key] += counts[field]
                totals["assetHoldRecords"] += len(data["assetReviewRecords"])
                mappings = [{"id": m["mappingCandidateId"], **{k: m[k] for k in
                            ("sourceId", "sourceLocator", "mappingStage", "matchKind")}} for m in data["mappingReferences"]]
                self.require(row["mappingCandidates"] == mappings, "INDEX_MAPPING_MISMATCH", file, at + "/mappingCandidates")
                mapping_ids.extend(m["id"] for m in row["mappingCandidates"])
                totals["unresolvedMappingCandidates"] += len(mappings)
            self.require(len(mapping_ids) == len(set(mapping_ids)), "INDEX_DUPLICATE_MAPPING_ID", file, "/modules")
            self.require(expected_paths == {p.resolve() for p in modules}, "INDEX_MODULE_SET_MISMATCH", file)
            for key, value in totals.items():
                self.require(type(index["counts"][key]) is int and index["counts"][key] == value,
                             "INDEX_TOTAL_MISMATCH", file, "/counts/" + key)
        except (ValueError, KeyError, TypeError, AttributeError, OSError) as exc:
            self.error("INDEX_INVALID", file, detail=str(exc))

    def run(self, require_index=False):
        modules = sorted((self.content / "drafts").rglob("module.json"))
        self.require(bool(modules), "NO_MODULES", self.content / "drafts")
        for file in modules:
            try:
                self.module(file)
            except (OSError, ValueError, KeyError, IndexError, TypeError, AttributeError) as exc:
                self.error("MALFORMED_INPUT", file, detail=str(exc))
        self.candidate_index(modules, require_index)
        from shared_case_integrity import validate_shared_cases
        shared = validate_shared_cases(self.root)
        self.errors.extend(shared["errors"])
        self.inputs.update(shared["inputSha256"])
        shared_owned = set(shared["sharedEditorialDefinitionIds"])
        for eid, file, at in self.shared_definition_links:
            self.require(eid in shared_owned, "SHARED_DEFINITION_OWNER_MISSING", file, at)
        from learning_guide_integrity import validate_guides
        guides = validate_guides(self.root)
        self.errors.extend(guides["errors"])
        self.inputs.update(guides["inputSha256"])
        for eid in shared["sharedEditorialDefinitionIds"]:
            self.require(eid not in self.editorial_ids, "DUPLICATE_EDITORIAL_ID", self.content / "drafts", eid)
        return {"status": "FAIL" if self.errors else "PASS", "scope": "EDITORIAL_INTEGRITY_ONLY",
                "modulesChecked": self.module_count, "assetRecordsChecked": self.asset_count,
                "moduleEditorialDefinitionIdsChecked": len(self.editorial_ids),
                "technicalSourcesChecked": self.technical_source_count,
                "technicalSourcesWithLocalSnapshot": self.technical_capture_count,
                "technicalSourceCaptureHolds": self.technical_capture_holds,
                "technicalSourceCoverageModulesChecked": self.technical_coverage_count,
                "technicalSourceRequirementPairsChecked": self.technical_requirement_pairs,
                "definitionCoverageModulesChecked": self.definition_coverage_count,
                "lessonDefinitionRequirementsChecked": self.definition_requirements,
                "linkedSharedDefinitionsChecked": len(self.shared_definition_links),
                **{k: v for k, v in shared.items() if k not in {"errors", "inputSha256"}},
                **{k: v for k, v in guides.items() if k not in {"errors", "inputSha256"}},
                "errors": sorted(self.errors, key=lambda x: (x["file"], x["at"], x["code"])),
                "warnings": self.warnings,
                "inputSha256": dict(sorted(self.inputs.items())), "remoteCI": "NOT_ASSESSED",
                "fullSchemaEngine": "NOT_RUN", "productTests": "NOT_RUN",
                "expertApproval": "HOLD", "rightsStatus": "UNKNOWN", "publishable": False}


def normalize(text):
    return re.sub(r"\s+", "", re.sub(r"[*_`]", "", text))


def mask_fenced_code(text):
    """Mask root-level fenced blocks, preserving character offsets and newlines.

    This is a structural helper, not a full Markdown/container/HTML parser.
    Code remains available in the original text for answer-content checks.
    """
    result = []
    marker = None
    width = 0
    for match in re.finditer(r"[^\r\n]*(?:\r\n|\r|\n|$)", text):
        line = match.group()
        if not line:
            continue
        body = line.rstrip("\r\n")
        if marker is not None:
            closing = re.fullmatch(r" {0,3}" + re.escape(marker) + "{" + str(width) + r",}[ \t]*", body)
            result.append(re.sub(r"[^\r\n]", " ", line))
            if closing:
                marker = None
            continue
        opening = re.fullmatch(r" {0,3}(`{3,}|~{3,})(.*)", body)
        if opening and not (opening[1][0] == "`" and "`" in opening[2]):
            marker, width = opening[1][0], len(opening[1])
            result.append(re.sub(r"[^\r\n]", " ", line))
        else:
            result.append(line)
    return "".join(result)


def anchors(text):
    # Code examples cannot provide fake anchors for a document reference.
    text = mask_fenced_code(text)
    result = re.findall(r"\b(?:id|name)=[\"']([^\"']+)[\"']", text)
    counts = Counter()
    for heading in re.findall(r"(?m)^#{1,6}\s+(.+?)\s*#*\s*$", text):
        slug = re.sub(r"[^\w\-\s]", "", heading.lower()).replace(" ", "-")
        result.append(slug if not counts[slug] else slug + "-" + str(counts[slug]))
        counts[slug] += 1
    return result


def anchor_section(text, anchor):
    structure = mask_fenced_code(text)
    match = re.search(r"<(?:a|span)\b[^>]*(?:id|name)=[\"']" + re.escape(anchor) + r"[\"'][^>]*>", structure)
    if not match:
        return ""
    following = re.search(r"<(?:a|span)\b[^>]*(?:id|name)=[\"']", structure[match.end():])
    end = match.end() + following.start() if following else len(text)
    return text[match.end():end]


def markdown_links(text):
    text = mask_fenced_code(text)
    return re.findall(r"!?\[[^\]]*\]\(([^\s)]+)\)", text)


def validate_repository(root=ROOT, require_index=False):
    """Partial fixtures may omit an index; repository CLI/aggregate require it."""
    return Checker(root).run(require_index=require_index)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    args = parser.parse_args()
    try:
        result = validate_repository(args.root, require_index=True)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        result = {"status": "FAIL", "errors": [{"code": "VALIDATOR_CONFIGURATION_INVALID", "detail": str(exc)}],
                  "remoteCI": "NOT_ASSESSED", "publishable": False}
    print(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))
    return 0 if result["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
