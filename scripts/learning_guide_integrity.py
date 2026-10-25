"""Read-only checks of proposed learning-guide sidecars and their captures."""
import re

from content_integrity import Checker, VALIDATION, pointer, semantic_hash, strict_json, walk

GUIDE_SCHEMA = VALIDATION / "learning-guide.schema.json"


class GuideChecker(Checker):
    def __init__(self, root):
        super().__init__(root)
        self.schema["$defs"].update(strict_json(GUIDE_SCHEMA)["$defs"])
        self.guide_count = self.record_count = 0
        self.guide_ids = set()
        self.context_holds = set()
        self.external_links = []
        self.historical_execution = []

    def capture(self, ref, base, file, prefix):
        target, data = self.local(base, ref["file"], file, fragment=ref["jsonPointer"])
        self.require(target == self.source_path, "GUIDE_CAPTURE_FILE_MISMATCH", file)
        value = pointer(data, ref["jsonPointer"]) if target else {}
        match = re.fullmatch(r"/records/(0|[1-9][0-9]*)/value", ref["jsonPointer"])
        if not match or not target:
            raise ValueError("capture must point to one original value")
        record = data["records"][int(match[1])]
        self.require(record["sourcePointer"].startswith(prefix + "/")
                     and ref["sourcePointer"] == record["sourcePointer"]
                     and ref["valueSha256"] == record["valueSha256"] == semantic_hash(value)
                     and ("sourceRecordId" not in ref or
                          ref["sourceRecordId"] == value.get("id", value.get("contentBlockId"))),
                     "GUIDE_CAPTURE_REFERENCE_MISMATCH", file, ref["jsonPointer"])
        return value

    def guards(self, data, file):
        self.protected(data, file)
        for at, node in walk(data):
            for key, expected in {"state": "PROPOSED", "canonicalId": None, "canonicalRelationId": None,
                                  "expertReview": "HOLD", "copyrightVerification": "HOLD",
                                  "canonicalOntologyApproval": "HOLD", "officialMappingApproval": "HOLD",
                                  "humanApprovalEvidence": None, "learnerDiagnosisPerformed": False,
                                  "competenceClaimAllowed": False, "automaticGrading": False,
                                  "learningExamplesRerun": False, "includedInQuestionBank": False,
                                  "includedInExerciseCount": False, "learnerEvidenceUsed": False,
                                  "exampleRerunInThisRevision": False, "learnerCompletionState": "NOT_OBSERVED"}.items():
                if key in node:
                    self.require(type(node[key]) is type(expected) and node[key] == expected,
                                 "GUIDE_AUTHORITY_ESCALATION", file, at + "/" + key)
            if "reviewState" in node:
                self.require(node["reviewState"] == "NOT_REVIEWED", "GUIDE_AUTHORITY_ESCALATION", file, at)

    def guide(self, module_path):
        module = self.read(module_path)
        base = module_path.parent
        declared = module["files"]
        for key in ("learningGuide", "learningGuideMetadata", "learningGuideSource"):
            self.require(key in declared, "GUIDE_DECLARATION_REQUIRED", module_path, key)
        file, g = self.local(base, declared["learningGuideMetadata"], module_path)
        self.source_path, source = self.local(base, declared["learningGuideSource"], module_path)
        if not file or not self.source_path:
            return
        if not (self.structure(g, "learningGuide", file) and
                self.structure(source, "learningGuideSource", self.source_path)):
            return
        self.guide_count += 1
        self.require(g["id"] not in self.guide_ids, "DUPLICATE_GUIDE_ID", file)
        self.guide_ids.add(g["id"])
        self.guards(g, file)
        self.guards(source, self.source_path)
        for key in ("learningGuide", "learningGuideMetadata", "learningGuideSource"):
            self.require(sum(a["file"] == declared[key] for a in module["assetReviewRecords"]) == 1,
                         "GUIDE_ASSET_RIGHTS_COVERAGE_REQUIRED", module_path, key)
        self.local(base, declared["learningGuide"], file)
        self.local(base, g["legacyVariantReviewFile"], file)
        self.require(g["legacyVariantReviewFile"] == module["integratedSource"].get(
            "legacyVariantReconciliation", module["integratedSource"]["reconciliationFile"]),
            "GUIDE_LEGACY_REVIEW_MISMATCH", file)
        self.require(g["candidateId"] == module["conceptBinding"]["candidateId"] == source["scope"]["candidateId"]
                     and g["programme"] == module["programme"] and g["locale"] == module["locale"],
                     "GUIDE_MODULE_BINDING_MISMATCH", file)
        for key, target in (("moduleBinding", "conceptBinding"), ("mappingReferences", "mappingReferences")):
            self.require(g[key + "Ref"] == module_path.name + "#/" + target
                         and g[key + "Sha256"] == semantic_hash(module[target]), "GUIDE_BINDING_HASH_MISMATCH", file, key)
        source_target, _ = self.local(base, g["sourceFile"], file)
        self.require(g["source"] == source["source"] and source_target == self.source_path,
                     "GUIDE_SOURCE_VERSION_MISMATCH", file)
        records = source["records"]
        _, module_capture = self.local(base, module["integratedSource"]["snapshotFile"], file)
        units = [e["id"] for e in module_capture["entities"] if e["kind"] == "Lesson"]
        self.require(len(units) == 1, "GUIDE_SOURCE_UNIT_MISMATCH", file)
        self.record_count += len(records)
        shared_targets = {}
        if module.get("sharedDocumentCase"):
            owner_path, owner = self.local(base, module["sharedDocumentCase"]["metadata"], file)
            if owner_path:
                owned_path, owned = self.local(owner_path.parent, owner["files"]["PRACTICE"], file)
                if owned_path:
                    self.require(owner.get("format") == "securitylearning.editorial-shared-case-metadata"
                                 and owned.get("format") == "securitylearning.editorial-shared-case-practice"
                                 and owner["caseId"] == owned["caseId"] == module["sharedDocumentCase"]["caseId"],
                                 "GUIDE_SHARED_OWNER_MISMATCH", file)
                    for i, item in enumerate(owned["exercises"]):
                        shared_targets[item["id"]] = {"path": owned_path, "fragment": "/exercises/" + str(i),
                                                       "sourceEntityId": item["sourceEntityId"]}
        shared_entity_ids = {item["sourceEntityId"] for item in shared_targets.values()}
        self.unique(records, "sourcePointer", self.source_path, "/records")
        self.require(g["sourceRecordsSha256"] == source["recordsSha256"] == semantic_hash(records),
                     "GUIDE_RECORDS_HASH_MISMATCH", self.source_path)
        groups = {}
        for i, record in enumerate(records):
            origin, value = record["sourcePointer"], record["value"]
            if "sourceUnitId" in value:
                self.require(value["sourceUnitId"] in units, "GUIDE_SOURCE_UNIT_MISMATCH", self.source_path, origin)
            self.require(record["valueSha256"] == semantic_hash(value), "GUIDE_VALUE_HASH_MISMATCH", self.source_path, str(i))
            match = re.fullmatch(r"/(entities|objectiveContentLinks/annotations|objectiveContentLinks/contentBlockIndex|"
                                 r"questionConceptAnnotations/annotations|questionConceptAnnotations/boundaryAnnotations|"
                                 r"questionConceptAnnotations/misconceptions|activityConceptAnnotations/annotations|"
                                 r"contentOntologyDraft/concepts)/(0|[1-9][0-9]*)", origin)
            if not match:
                raise ValueError("unsupported capture collection or pointer")
            groups.setdefault(match[1], []).append(value)
            self.require(value.get("publicationDecision") == "HOLD", "GUIDE_CAPTURE_HOLD_REQUIRED", self.source_path, origin)
            # Source classification rows originally lack per-row rights fields;
            # retain their raw shape under the required UNKNOWN source wrapper.
            if match[1] != "objectiveContentLinks/contentBlockIndex":
                self.require(value.get("rightsStatus") == "UNKNOWN", "GUIDE_CAPTURE_RIGHTS_REQUIRED", self.source_path, origin)
            if match[1] == "entities":
                self.source_kind(value, self.source_path, origin)
        entities = {e["id"]: e for e in groups["entities"]}
        concepts = {e["id"]: e for e in groups["contentOntologyDraft/concepts"]}
        for values in groups.values():
            self.unique(values, "id" if "id" in values[0] else "contentBlockId", self.source_path, "captured collection")
        for record in records:
            value = record["value"]
            shared_context = value.get("assetId") in shared_entity_ids or bool(shared_entity_ids.intersection(value.get("practiceIds", [])))
            for _, node in walk(value):
                for key in ("primaryConceptId", "unitContextConceptId"):
                    if key in node:
                        self.require(node[key] in concepts, "GUIDE_CONCEPT_REFERENCE_INVALID", self.source_path, key)
                for hint in node.get("supportingConceptIds", []):
                    self.require(hint in concepts or (shared_context and isinstance(hint, str) and hint.startswith("editorial:concept:")),
                                 "GUIDE_CONCEPT_REFERENCE_INVALID", self.source_path, "supportingConceptIds")
                    if hint not in concepts and shared_context:
                        self.context_holds.add(hint)
                for hint in node.get("conceptHintsFromObjectives", []):
                    self.require(isinstance(hint, str) and hint.startswith("editorial:concept:"),
                                 "GUIDE_CONCEPT_REFERENCE_INVALID", self.source_path, "conceptHintsFromObjectives")
                    if hint not in concepts:
                        self.context_holds.add(hint)
        practice_path, practice = self.local(base, declared["practice"], file)
        questions = {q["id"]: q for q in practice["questions"]}
        exercises = {e["id"]: e for e in practice["exercises"]}
        objectives = {o["id"]: o for o in module["learningObjectives"]}
        aliases = {o["sourceEntityId"]: k for k, o in objectives.items()}
        blocks = {b["id"]: b for b in module.get("contentBlocks", [])}
        assets = {a["id"]: a for a in module["assetReviewRecords"]}
        for collection in (g["objectiveRoutes"], g["questionAnnotations"], g["activityAnnotations"], g["editorialConcepts"]):
            self.unique(collection, "id", file, "guide collection")
        self.require({r["id"] for r in g["objectiveRoutes"]} == set(objectives)
                     and {r["id"] for r in g["questionAnnotations"]} == set(questions)
                     and {r["id"] for r in g["editorialConcepts"]} == set(concepts), "GUIDE_COVERAGE_MISMATCH", file)
        selections = {}
        boundary = []
        extended_activity_profile = all("cardRenderedTextIndependentlyParsed" in row for row in g["activityAnnotations"])
        self.require(extended_activity_profile or all("localCardTextIndependentlyParsed" in row for row in g["activityAnnotations"]),
                     "GUIDE_ACTIVITY_PROFILE_MISMATCH", file)
        for row in g["questionAnnotations"]:
            local = questions[row["id"]]
            src = self.capture(row["sourceEntityReference"], base, file, "/entities")
            ann = self.capture(row["annotationReference"], base, file, "/questionConceptAnnotations")
            self.require(src["id"] == row["sourceEntityId"] == local["sourceEntityId"] == ann["questionId"]
                         and src["kind"] == "Question", "GUIDE_QUESTION_BINDING_MISMATCH", file, row["id"])
            lp = {"prompt": local["prompt"], "answer": local["modelAnswer"], "explanation": local["rationale"]}
            sp = {k: src[k] for k in ("prompt", "answer", "explanation")}
            same = lp == sp
            self.require(row["localContentSha256"] == semantic_hash(lp)
                         and row["sourceContentSha256"] == semantic_hash(sp)
                         and type(row["wordingMatchesSource"]) is bool and row["wordingMatchesSource"] == same,
                         "GUIDE_QUESTION_TEXT_MISMATCH", file, row["id"])
            is_boundary = "/boundaryAnnotations/" in row["annotationReference"]["sourcePointer"]
            intersection = [aliases[x] for x in src["objectiveIds"] if aliases.get(x) in local["objectiveIds"]]
            selected = [] if is_boundary else (intersection if same or extended_activity_profile else local["objectiveIds"])
            state = "SCOPE_BOUNDARY_NO_OBJECTIVE_FORCED" if is_boundary else (
                "PROPOSED_TEXT_MATCH_NOT_VALIDITY_APPROVAL" if same else "LOCAL_VARIANT_APPLICATION_REVIEW_HOLD")
            self.require(row["localObjectiveIds"] == local["objectiveIds"] and row["sourceObjectiveIds"] == src["objectiveIds"]
                         and row["boundaryOnly"] == is_boundary and row["guideObjectiveIds"] == selected
                         and row["applicationState"] == state, "GUIDE_OBJECTIVE_INTERSECTION_MISMATCH", file, row["id"])
            selections[row["id"]] = intersection if same and not is_boundary else []
            if is_boundary:
                boundary.append(row["id"])
            target, data = self.local(base, row["localQuestionRef"], file)
            self.require(target == practice_path and pointer(data, row["localQuestionRef"].split("#", 1)[1]) == local
                         and row["answerRef"] == local["answerRef"], "GUIDE_LOCAL_QUESTION_MISMATCH", file, row["id"])
            self.local(base, row["answerRef"], file)
        self.require(set(boundary) == set(g["scopeBoundaryQuestionIds"]), "GUIDE_BOUNDARY_MISMATCH", file)

        def check_blocks(rows):
            for row in rows:
                block = blocks[row["localBlockId"]]
                entity = self.capture(row["sourceEntityReference"], base, file, "/entities")
                classification = self.capture(row["sourceClassificationReference"], base, file, "/objectiveContentLinks/contentBlockIndex")
                self.require(row["sourceEntityId"] == block["sourceEntityId"] == entity["id"] == classification["contentBlockId"]
                             and entity["kind"] == "ContentBlock" and row["file"] == declared["lesson"], "GUIDE_BLOCK_BINDING_MISMATCH", file)
                self.local(base, row["file"], file, fragment=row["fragment"])
                if row["fragment"] is None:
                    self.require(row["localLocationPrecision"] == "WHOLE_LEGACY_LESSON_REFERENCE_NOT_EXACT_BLOCK_RENDERING",
                                 "GUIDE_ANCHOR_PRECISION_MISMATCH", file)
                else:
                    self.require(row["localLocationPrecision"] == "EXPLICIT_LOCAL_ANCHOR",
                                 "GUIDE_ANCHOR_PRECISION_MISMATCH", file)

        for row in g["objectiveRoutes"]:
            example = row["example"]
            self.require("given" in example or {"columns", "rows", "executionStatus"}.issubset(example),
                         "GUIDE_WORKED_EXAMPLE_INPUT_REQUIRED", file, row["id"])
            if "executionStatus" in example:
                self.require(example["executionStatus"] == "AUTHOR_REASONED_NOT_PRODUCT_TEST",
                             "GUIDE_EXECUTION_CLAIM_INVALID", file, row["id"])
            local = objectives[row["id"]]
            src = self.capture(row["sourceObjectiveReference"], base, file, "/entities")
            ann = self.capture(row["annotationReference"], base, file, "/objectiveContentLinks/annotations")
            same = local["text"] == src["text"]
            self.require(src["kind"] == "LearningObjective" and src["id"] == local["sourceEntityId"] == ann["objectiveId"]
                         and row["localObjectiveText"] == local["text"] and row["sourceObjectiveText"] == src["text"]
                         and row["wordingMatchesSource"] == same
                         and ann["objectiveTextSha256"] == semantic_hash(src["text"])
                         and row["applicationState"] == ("PROPOSED" if same else "PRESERVED_OBJECTIVE_VARIANT_REVIEW_HOLD"),
                         "GUIDE_OBJECTIVE_TEXT_MISMATCH", file, row["id"])
            expected_q = [q for q in questions if row["id"] in selections[q]]
            practice_ids = [exercises[x]["sourceEntityId"] for x in row["localPracticeIds"]]
            if row["sharedPracticeRef"]:
                shared_path, shared = self.local(base, row["sharedPracticeRef"], file)
                if shared_path:
                    practice_ids.append(pointer(shared, row["sharedPracticeRef"].split("#", 1)[1])["sourceEntityId"])
            self.require(row["guideQuestionIds"] == expected_q and row["sourceQuestionIds"] == [q["questionId"] for q in ann["questionRefs"]]
                         and row["primaryEditorialConceptId"] == ann["primaryConceptId"]
                         and row["supportingEditorialConceptIds"] == ann["supportingConceptIds"]
                         and [x["sourceEntityId"] for x in row["supportingBlocks"]] == [x for x in ann["supportingContentBlockIds"] if x in {b["sourceEntityId"] for b in blocks.values()}]
                         and row.get("outOfModuleSupportingBlockIds", []) == [x for x in ann["supportingContentBlockIds"] if x not in {b["sourceEntityId"] for b in blocks.values()}]
                         and practice_ids == ann["practiceIds"],
                         "GUIDE_ROUTE_MISMATCH", file, row["id"])
            check_blocks(row["supportingBlocks"])
            for eid in row.get("outOfModuleSupportingBlockIds", []):
                self.external_links.append({"candidateId": g["candidateId"], "at": row["id"], "relation": "supportingBlock", "sourceEntityId": eid, "state": "HOLD"})
            if row["sharedPracticeRef"]:
                self.local(base, row["sharedPracticeRef"], file)
        expected_activities = {k for k in assets if re.fullmatch(r"FC[0-9]+", k)} | set(exercises)
        expected_shared = {key for key, item in shared_targets.items() if any(v.get("assetId") == item["sourceEntityId"]
                           for v in groups["activityConceptAnnotations/annotations"])}
        self.require({r["id"] for r in g["activityAnnotations"]} == expected_activities | expected_shared, "GUIDE_ACTIVITY_COVERAGE_MISMATCH", file)
        question_aliases = {q["sourceEntityId"]: key for key, q in questions.items()}
        block_ids = {b["sourceEntityId"] for b in blocks.values()}
        for row in g["activityAnnotations"]:
            ann = self.capture(row["annotationReference"], base, file, "/activityConceptAnnotations/annotations")
            src = self.capture(row["sourceEntityReference"], base, file, "/entities")
            is_shared = row["id"] in expected_shared
            if is_shared:
                owned = shared_targets[row["id"]]
                target, _ = self.local(base, row["localFile"], file, fragment=row["localFragment"])
                asset = {"sourceEntityId": owned["sourceEntityId"], "file": row["localFile"], "fragment": owned["fragment"]}
                self.require(target == owned["path"] and row["id"] not in assets
                             and row.get("sharedOwnership") is True and row.get("countedAsNewModuleAsset") is False,
                             "GUIDE_SHARED_OWNER_MISMATCH", file, row["id"])
            else:
                asset = assets[row["id"]]
                self.require(row.get("sharedOwnership", False) is False, "GUIDE_SHARED_OWNER_MISMATCH", file, row["id"])
            old_flag = "localCardTextIndependentlyParsed" in row
            new_flag = "cardRenderedTextIndependentlyParsed" in row
            self.require(not is_shared or new_flag, "GUIDE_EXECUTION_CLAIM_INVALID", file, row["id"])
            self.require(old_flag != new_flag and (not old_flag or row["localCardTextIndependentlyParsed"] is False
                                                  or row["localCardTextIndependentlyParsed"] is None),
                         "GUIDE_CARD_PARSE_CLAIM_INVALID", file, row["id"])
            if new_flag:
                required = {"sharedOwnership", "countedAsNewModuleAsset", "sourceExecutionStatus", "executionMeaning",
                            "outOfModuleReviewBlockIds", "outOfModuleQuestionIds"}
                self.require(required.issubset(row) and row["cardRenderedTextIndependentlyParsed"] is False
                             and row.get("countedAsNewModuleAsset") is False
                             and row.get("sourceExecutionStatus") == ann.get("sourceExecutionStatus") == src.get("executionStatus")
                             and row.get("executionMeaning") == "CARRIED_FORWARD_SOURCE_METADATA_NOT_THIS_GUIDE_EXECUTION",
                             "GUIDE_EXECUTION_CLAIM_INVALID", file, row["id"])
                if row.get("sourceExecutionStatus"):
                    self.historical_execution.append({"candidateId": g["candidateId"], "id": row["id"],
                        "sourceExecutionStatus": row["sourceExecutionStatus"], "newExecution": "NOT_RUN", "state": "HOLD"})
            self.require(row["sourceEntityId"] == asset["sourceEntityId"] == src["id"] == ann["assetId"]
                         and row["kind"] == src["kind"] == ann["assetKind"] and row["localFile"] == asset["file"]
                         and row["localFragment"] == asset.get("fragment", asset.get("jsonPointer"))
                         and row["learningFocus"] == ann["learningFocus"]
                         and [x["sourceEntityId"] for x in row["reviewBlocks"]] == [x for x in ann["reviewContentBlockIds"] if x in block_ids]
                         and row.get("outOfModuleReviewBlockIds", []) == [x for x in ann["reviewContentBlockIds"] if x not in block_ids]
                         and row["comparisonQuestionIds"] == [question_aliases[x] for x in ann["relatedQuestionIds"] if x in question_aliases]
                         and row.get("outOfModuleQuestionIds", []) == [x for x in ann["relatedQuestionIds"] if x not in question_aliases],
                         "GUIDE_ACTIVITY_BINDING_MISMATCH", file, row["id"])
            for key, relation in (("outOfModuleReviewBlockIds", "reviewBlock"), ("outOfModuleQuestionIds", "comparisonQuestion")):
                for eid in row.get(key, []):
                    self.external_links.append({"candidateId": g["candidateId"], "at": row["id"], "relation": relation, "sourceEntityId": eid, "state": "HOLD"})
            self.local(base, row["localFile"], file, fragment=row["localFragment"])
            check_blocks(row["reviewBlocks"])
        for row in g["editorialConcepts"]:
            src = self.capture(row["reference"], base, file, "/contentOntologyDraft/concepts")
            self.require(row["id"] == src["id"] and row["candidateRef"] == src["candidateRef"]
                         and row["candidateRef"] in (None, g["candidateId"])
                         and row["entryKind"] == src["entryKind"], "GUIDE_CONCEPT_BINDING_MISMATCH", file)
        expected_scope = {"candidateId": g["candidateId"], **{key: len(groups[collection]) for key, collection in {
            "objectiveAnnotations": "objectiveContentLinks/annotations", "questionAnnotations": "questionConceptAnnotations/annotations",
            "boundaryAnnotations": "questionConceptAnnotations/boundaryAnnotations", "activityAnnotations": "activityConceptAnnotations/annotations",
            "concepts": "contentOntologyDraft/concepts", "misconceptions": "questionConceptAnnotations/misconceptions",
            "entityCount": "entities", "contentBlockClassifications": "objectiveContentLinks/contentBlockIndex"}.items()}}
        self.require(source["scope"] == expected_scope, "GUIDE_CAPTURE_COUNTS_MISMATCH", file)
        expected_counts = {"objectives": len(objectives), "regularQuestionAnnotations": len(questions) - len(boundary),
            "boundaryQuestionAnnotations": len(boundary), "cardAnnotations": len(expected_activities) - len(exercises),
            "localPracticeAnnotations": len(exercises), "originalWorkedExamples": len(g["objectiveRoutes"]),
            "newQuestionBankQuestions": 0, "newExercises": 0, "contentBlockClassifications": len(blocks)}
        if expected_shared or "linkedSharedPracticeAnnotations" in g["counts"]:
            expected_counts["linkedSharedPracticeAnnotations"] = len(expected_shared)
        self.require(g["counts"] == expected_counts, "GUIDE_COUNTS_MISMATCH", file)

    def run_guides(self):
        owners = set()
        for path in sorted((self.content / "drafts").rglob("module.json")):
            try:
                module = self.read(path)
                if "learningGuideMetadata" in module.get("files", {}) or (path.parent / "learning-guide.json").exists():
                    owners.add(path.parent)
                    self.guide(path)
            except (OSError, ValueError, KeyError, TypeError, IndexError, AttributeError) as exc:
                self.error("GUIDE_INPUT_INVALID", path, detail=type(exc).__name__)
        for name in ("learning-guide.json", "learning-guide.source.json"):
            for path in (self.content / "drafts").rglob(name):
                self.require(path.parent in owners, "GUIDE_ORPHAN_INPUT", path)
        return {"errors": self.errors, "inputSha256": self.inputs, "learningGuidesChecked": self.guide_count,
                "guideSourceRecordsChecked": self.record_count,
                "guideUncapturedContextConceptsOnHold": sorted(self.context_holds),
                "guideExternalLinksOnHold": self.external_links,
                "guideHistoricalExecutionReferences": self.historical_execution}


def validate_guides(root):
    return GuideChecker(root).run_guides()
