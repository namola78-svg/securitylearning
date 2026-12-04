"""Read-only shared editorial case checks, reusing the module checker's primitives."""

from __future__ import annotations

import hashlib
import re
from pathlib import Path
from urllib.parse import urlsplit

from content_integrity import Checker, VALIDATION, anchor_section, markdown_links, normalize, semantic_hash, strict_json, walk

SCHEMA_PATH = VALIDATION / "shared-case.schema.json"


class SharedChecker(Checker):
    def __init__(self, root):
        super().__init__(root)
        self.schema["$defs"].update(strict_json(SCHEMA_PATH)["$defs"])
        self.case_ids = set()
        self.case_count = 0
        self.shared_assets = 0
        self.shared_exercises = 0
        self.owned_editorial_ids = set()

    def shared(self, file):
        m = self.read(file)
        if not self.structure(m, "sharedMetadata", file):
            return
        base = file.parent
        self.case_count += 1
        self.require(m["caseId"] not in self.case_ids, "DUPLICATE_SHARED_CASE_ID", file)
        self.case_ids.add(m["caseId"])
        self.protected(m, file)
        files = {}
        for key, ref in m["files"].items():
            files[key] = self.local(base, ref, file, "/files/" + key)
        cfile, case = files["CASE"]
        qfile, practice = files["PRACTICE"]
        sfile, snapshot = files["SOURCE"]
        if not all((cfile, qfile, sfile)):
            return
        if not all((self.structure(case, "sharedCase", cfile),
                    self.structure(practice, "sharedPractice", qfile),
                    self.structure(snapshot, "snapshot", sfile))):
            return
        for path, data in ((cfile, case), (qfile, practice), (sfile, snapshot)):
            self.protected(data, path)
            for at, node in walk(data):
                for key in ("canonicalId", "canonicalRelationId"):
                    if key in node:
                        self.require(node[key] is None, "SHARED_AUTHORITY_ESCALATION", path, at + "/" + key)
        self.require(type(m["authorityBoundary"].get("canonicalRelationsImported")) is int
                     and m["authorityBoundary"]["canonicalRelationsImported"] == 0,
                     "SHARED_AUTHORITY_ESCALATION", file, "/authorityBoundary/canonicalRelationsImported")
        study = case["caseStudy"]
        self.require(m["caseId"] == study["id"] == practice["caseId"], "SHARED_CASE_ID_MISMATCH", file)
        self.require(m["programme"]["id"] == practice["programmeId"] == "cred:info_process_engineer",
                     "SHARED_PROGRAMME_MISMATCH", file)
        self.require(m["sourceSnapshot"] == m["files"]["SOURCE"]
                     and m["caseStudyRef"] == m["files"]["CASE"] + "#/caseStudy",
                     "SHARED_FILE_ALIAS_MISMATCH", file)
        self.require(snapshot["caseStudy"] == study, "SHARED_SOURCE_CASE_MISMATCH", cfile)
        self.require(semantic_hash(study) == case["caseStudySha256"] == snapshot["caseStudySha256"],
                     "SHARED_CASE_HASH_MISMATCH", cfile)
        self.require(semantic_hash(snapshot["entities"]) == snapshot["entitiesSha256"],
                     "SNAPSHOT_HASH_MISMATCH", sfile)
        self.unique(snapshot["entities"], "id", sfile, "/entities")
        for i, entity in enumerate(snapshot["entities"]):
            self.source_kind(entity, sfile, "/entities/" + str(i))
        entities = {e["id"]: e for e in snapshot["entities"]}
        self.require(set(snapshot["source"]["entityPointers"]) == set(entities),
                     "SNAPSHOT_POINTER_SET_MISMATCH", sfile)
        origins = list(snapshot["source"]["entityPointers"].values())
        self.require(len(origins) == len(set(origins))
                     and all(isinstance(p, str) and re.fullmatch(r"/entities/(0|[1-9][0-9]*)", p) for p in origins),
                     "SHARED_ORIGIN_POINTER_INVALID", sfile)
        for key, value in m["source"].items():
            self.require(snapshot["source"].get(key) == value, "SHARED_SOURCE_VERSION_MISMATCH", file, key)
        for key, value in case["source"].items():
            self.require(snapshot["source"].get(key) == value, "SHARED_SOURCE_VERSION_MISMATCH", cfile, key)
        self.require(case["sourceCasePointer"] == m["source"]["crossUnitCasePointer"],
                     "SHARED_SOURCE_POINTER_MISMATCH", cfile)
        if "latestSourceComparison" in m:
            comparison = m["latestSourceComparison"]
            self.require(comparison.get("snapshotFile") == m["sourceSnapshot"]
                         and comparison.get("entitiesSha256") == snapshot["entitiesSha256"]
                         and comparison.get("caseStudySha256") == snapshot["caseStudySha256"]
                         and comparison.get("selectedEntityCount") == len(entities),
                         "SHARED_COMPARISON_CAPTURE_MISMATCH", file)
        assets = m["assetReviewRecords"]
        self.shared_assets += len(assets)
        self.unique(assets, "id", file, "/assetReviewRecords")
        self.require({a["id"] for a in assets} == {"CAP-" + k for k in m["files"]},
                     "SHARED_ASSET_COVERAGE_MISMATCH", file)
        for a in assets:
            key = a["id"].removeprefix("CAP-")
            self.require(a["file"] == m["files"].get(key)
                         and a.get("conceptBindingRef") == "#/candidateBindings"
                         and a.get("programmeRef") == "#/programme", "SHARED_ASSET_BINDING_MISMATCH", file, a["id"])
            self.local(base, a["file"], file, a["id"], a.get("fragment"))
        for collection, key, label in ((study["stages"], "id", "stages"),
                                       (study["requirements"], "id", "requirements"),
                                       (study["crossUnitProposals"], "id", "proposals"),
                                       (m["candidateBindings"], "candidateId", "bindings"),
                                       (m["objectiveReferences"], "sourceObjectiveId", "objectives")):
            self.unique(collection, key, file, label)
        stages = {s["candidateRef"]: s for s in study["stages"]}
        bindings = {b["candidateId"]: b for b in m["candidateBindings"]}
        self.require(set(stages) == set(bindings), "SHARED_STAGE_BINDING_SET_MISMATCH", file)
        expected_pairs = {(b["candidateId"], oid) for b in bindings.values() for oid in b["sourceObjectiveIds"]}
        actual_pairs = {(o["candidateRef"], o["sourceObjectiveId"]) for o in m["objectiveReferences"]}
        self.require(actual_pairs == expected_pairs, "SHARED_OBJECTIVE_SET_MISMATCH", file)
        for cid, binding in bindings.items():
            stage = stages.get(cid, {})
            self.require(binding["stageId"] == stage.get("id")
                         and binding["sourceObjectiveIds"] == stage.get("objectiveIds"),
                         "SHARED_STAGE_BINDING_MISMATCH", file, cid)
            target, module = self.local(base, binding["moduleBindingRef"], file, cid)
            if target:
                self.require(target.name == "module.json"
                             and urlsplit(binding["moduleBindingRef"]).fragment == "/conceptBinding"
                             and module.get("conceptBinding", {}).get("candidateId") == cid,
                             "SHARED_MODULE_BINDING_MISMATCH", file, cid)
                if binding["moduleAdditionSynchronized"]:
                    self.require(set(binding["sourceObjectiveIds"]).issubset(
                        {o["sourceEntityId"] for o in module["learningObjectives"]}),
                        "SHARED_SYNCHRONIZED_OBJECTIVE_MISSING", file, cid)
                    _, module_practice = self.local(target.parent, module["files"]["practice"], file, cid)
                    self.require(stage.get("contentBlockId") in {b["sourceEntityId"] for b in module.get("contentBlocks", [])}
                                 and isinstance(module_practice, dict)
                                 and stage.get("questionId") in {q["sourceEntityId"] for q in module_practice["questions"]},
                                 "SHARED_SYNCHRONIZED_CONTENT_MISSING", file, cid)
            for field, kind in (("contentBlockId", "ContentBlock"), ("questionId", "Question")):
                self.require(entities.get(stage.get(field), {}).get("kind") == kind,
                             "SHARED_STAGE_ENTITY_MISSING", file, cid + "/" + field)
        for objective in m["objectiveReferences"]:
            self.source_ref(dict(objective, sourceEntityId=objective["sourceObjectiveId"]), m, base, file,
                            objective["sourceObjectiveId"])
            binding = bindings.get(objective["candidateRef"], {})
            self.require(objective["bindingRef"] == binding.get("moduleBindingRef")
                         and objective["moduleAdditionSynchronized"] == binding.get("moduleAdditionSynchronized")
                         and entities.get(objective["sourceObjectiveId"], {}).get("kind") == "LearningObjective",
                         "SHARED_OBJECTIVE_BINDING_MISMATCH", file, objective["sourceObjectiveId"])
        synced = {b["candidateId"] for b in bindings.values() if b["moduleAdditionSynchronized"]}
        adoption = case["adoption"]
        self.require(set(adoption["moduleAdditionsSynchronized"]) == synced
                     and set(adoption["remainingModuleAdditions"]) == set(bindings) - synced,
                     "SHARED_ADOPTION_MISMATCH", cfile)
        known_objectives = {oid for _, oid in expected_pairs}
        for proposal in study["crossUnitProposals"]:
            self.require(proposal["sourceObjectiveId"] in known_objectives
                         and proposal["targetObjectiveId"] in known_objectives,
                         "SHARED_PROPOSAL_REFERENCE_INVALID", cfile, proposal["id"])
        exercises = practice["exercises"]
        self.shared_exercises += len(exercises)
        self.unique(exercises, "id", qfile, "/exercises")
        self.require(len(exercises) == m["sharedExerciseCount"], "SHARED_EXERCISE_COUNT_MISMATCH", file)
        total = 0
        for ex in exercises:
            self.require(ex["sourceEntityId"] not in self.owned_editorial_ids,
                         "DUPLICATE_SHARED_EDITORIAL_ID", qfile, ex["id"])
            self.owned_editorial_ids.add(ex["sourceEntityId"])
            self.source_ref(ex, m, base, qfile, ex["id"])
            original = entities.get(ex["sourceEntityId"], {})
            self.require(original.get("kind") == "PracticalExercise", "SHARED_EXERCISE_SOURCE_KIND", qfile)
            for key in ("title", "prompt", "tasks", "expectedColumns", "expectedRows"):
                self.require(ex.get(key) == original.get(key), "SHARED_EXERCISE_SOURCE_VALUE_MISMATCH", qfile, key)
            self.require(ex["sourceEntityId"] == study["practicalExerciseId"]
                         and ex["objectiveReferences"] == m["objectiveReferences"],
                         "SHARED_EXERCISE_LINK_MISMATCH", qfile, ex["id"])
            answer, answer_text = self.local(base, ex["answerRef"], qfile, ex["id"])
            self.require(answer == files["ANSWERS"][0]
                         and urlsplit(ex["answerRef"]).fragment == ex["id"].lower(),
                         "SHARED_ANSWER_TARGET_MISMATCH", qfile, ex["id"])
            if isinstance(answer_text, str):
                section = normalize(anchor_section(answer_text, ex["id"].lower()))
                for row in ex.get("expectedRows", []):
                    self.require(all(normalize(str(value)) in section for value in row),
                                 "SHARED_ANSWER_TEXT_MISMATCH", qfile, ex["id"])
            self.require(ex["currentExecutionRef"] == m["runtime"]["receipt"],
                         "SHARED_RECEIPT_LINK_MISMATCH", qfile)
            rubric = ex["rubric"]
            self.require([[c["text"], c["points"]] for c in rubric["criteria"]] == original.get("rubric"),
                         "SHARED_RUBRIC_SOURCE_MISMATCH", qfile)
            self.unique(rubric["criteria"], "id", qfile, ex["id"])
            self.require(sum(c["points"] for c in rubric["criteria"]) == rubric["maxPoints"],
                         "RUBRIC_SCORE_MISMATCH", qfile)
            total += rubric["maxPoints"]
        self.require(total == practice["scoring"]["totalMaxPoints"], "SCORING_TOTAL_MISMATCH", qfile)
        rfile, receipt = files["RECEIPT"]
        if rfile:
            self.protected(receipt, rfile)
            self.require(m["runtime"]["receipt"] == m["files"]["RECEIPT"]
                         and hashlib.sha256(rfile.read_bytes()).hexdigest() == m["runtime"]["receiptSha256"],
                         "SHARED_RECEIPT_HASH_MISMATCH", file)
            for key in ("status", "requestCount", "constraintRejections", "checkCount",
                        "authenticationImplemented", "httpExecuted", "atomicRevocationTested", "postgresqlExecuted"):
                self.require(m["runtime"][key] == receipt.get(key), "SHARED_RECEIPT_CLAIM_MISMATCH", file, key)
            expected_files = {m["files"][key] for key in ("CODE", "SCHEMA", "CASES", "VERIFIER")}
            self.require(set(receipt["filesSha256"]) == expected_files, "SHARED_RECEIPT_INPUT_SET_MISMATCH", rfile)
            for ref, digest in receipt["filesSha256"].items():
                target, _ = self.local(base, ref, rfile)
                if target:
                    self.require(hashlib.sha256(target.read_bytes()).hexdigest() == digest,
                                 "SHARED_RECEIPT_INPUT_HASH_MISMATCH", rfile, ref)
        _, fixture = files["CASES"]
        if isinstance(fixture, dict):
            self.protected(fixture, files["CASES"][0])
            ids = set()
            for request in fixture["requests"]:
                ids.add(request["id"])
                ids.update(request["id"] + "/" + str(i + 1) for i, _ in enumerate(request.get("sequence", [])))
            requirements = {r["id"] for r in study["requirements"]}
            self.require({r["requirementRef"] for r in study["coverage"]} == requirements,
                         "SHARED_REQUIREMENT_COVERAGE_MISMATCH", cfile)
            for row in study["coverage"]:
                self.require(set(row["requestEvidenceIds"]).issubset(ids), "SHARED_COVERAGE_REFERENCE_INVALID", cfile)
        for md in base.glob("*.md"):
            for ref in markdown_links(self.read(md)):
                if not urlsplit(ref).scheme and not ref.startswith("//"):
                    self.local(base, ref, md)


def validate_shared_cases(root):
    checker = SharedChecker(root)
    for file in sorted((checker.content / "drafts").rglob("metadata.json")):
        try:
            checker.shared(file)
        except (OSError, ValueError, KeyError, TypeError, AttributeError, IndexError) as exc:
            checker.error("SHARED_INPUT_INVALID", file, detail=type(exc).__name__)
    return {"sharedCasesChecked": checker.case_count, "sharedAssetRecordsChecked": checker.shared_assets,
            "sharedExercisesChecked": checker.shared_exercises, "sharedRuntimeExecutions": 0,
            "sharedEditorialDefinitionIds": sorted(checker.owned_editorial_ids),
            "errors": checker.errors, "inputSha256": checker.inputs}
