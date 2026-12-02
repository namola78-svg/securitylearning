"""Shared case graph, provenance, rights and historical-receipt regressions."""

import copy
import importlib.util
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from content_integrity import strict_json  # noqa: E402
from shared_case_integrity import validate_shared_cases  # noqa: E402


class SharedCaseIntegrityTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        shutil.copytree(ROOT / "content", self.root / "content", ignore=shutil.ignore_patterns("validation"))
        self.base = self.root / "content/drafts/info-process-engineer/document-read-case"

    def change(self, name, callback):
        path = self.base / name
        data = strict_json(path)
        callback(data)
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")

    def rejected(self, code):
        result = validate_shared_cases(self.root)
        self.assertIn(code, {e["code"] for e in result["errors"]}, result["errors"])

    def test_normal_case_is_counted_once_without_execution_or_mutation(self):
        before = {p: p.read_bytes() for p in self.base.rglob("*") if p.is_file()}
        with patch("socket.socket", side_effect=AssertionError("no network")), \
             patch("subprocess.Popen", side_effect=AssertionError("no runtime")):
            result = validate_shared_cases(self.root)
        self.assertEqual(result["errors"], [])
        self.assertEqual(result["sharedCasesChecked"], 1)
        self.assertEqual(result["sharedAssetRecordsChecked"], 11)
        self.assertEqual(result["sharedExercisesChecked"], 1)
        self.assertEqual(result["sharedRuntimeExecutions"], 0)
        self.assertEqual(before, {p: p.read_bytes() for p in before})

    def test_code_tamper_fails_receipt_binding_without_running_code(self):
        path = self.base / "capstone_reader.py"
        path.write_bytes(path.read_bytes() + b"\n# changed\n")
        self.rejected("SHARED_RECEIPT_INPUT_HASH_MISMATCH")

    def test_missing_file_is_rejected(self):
        (self.base / "execution.receipt.json").unlink()
        self.rejected("LOCAL_REFERENCE_INVALID")

    def test_missing_asset_record_is_rejected(self):
        self.change("metadata.json", lambda d: d["assetReviewRecords"].pop())
        self.rejected("SHARED_ASSET_COVERAGE_MISMATCH")

    def test_missing_objective_reference_is_rejected(self):
        self.change("metadata.json", lambda d: d["objectiveReferences"].pop())
        self.rejected("SHARED_OBJECTIVE_SET_MISMATCH")

    def test_sync_promotion_in_all_ledgers_requires_actual_content(self):
        stage = next(s for s in strict_json(self.base / "case.json")["caseStudy"]["stages"]
                     if s["candidateRef"] == "C02")
        # Simulate an omitted module import while every status ledger says true.
        module_path = self.base.parent / "c02/module.json"
        module = strict_json(module_path)
        module["contentBlocks"] = [b for b in module["contentBlocks"]
                                   if b["sourceEntityId"] != stage["contentBlockId"]]
        module_path.write_text(json.dumps(module, ensure_ascii=False, indent=2) + "\n")
        practice_path = self.base.parent / "c02/practice.ko.json"
        practice = strict_json(practice_path)
        practice["questions"] = [q for q in practice["questions"] if q["sourceEntityId"] != stage["questionId"]]
        practice_path.write_text(json.dumps(practice, ensure_ascii=False, indent=2) + "\n")
        def promote(d):
            for b in d["candidateBindings"]:
                if b["candidateId"] == "C02":
                    b["moduleAdditionSynchronized"] = True
            for o in d["objectiveReferences"]:
                if o["candidateRef"] == "C02":
                    o["moduleAdditionSynchronized"] = True
        self.change("metadata.json", promote)
        objectives = strict_json(self.base / "metadata.json")["objectiveReferences"]
        self.change("practice.ko.json", lambda d: d["exercises"][0].update({"objectiveReferences": objectives}))
        def adoption(d):
            d["adoption"]["remainingModuleAdditions"] = [x for x in d["adoption"]["remainingModuleAdditions"] if x != "C02"]
            if "C02" not in d["adoption"]["moduleAdditionsSynchronized"]:
                d["adoption"]["moduleAdditionsSynchronized"].append("C02")
        self.change("case.json", adoption)
        self.rejected("SHARED_SYNCHRONIZED_CONTENT_MISSING")

    def test_duplicate_case_and_exercise_ownership_is_rejected(self):
        shutil.copytree(self.base, self.base.parent / "duplicate-shared-case")
        self.rejected("DUPLICATE_SHARED_CASE_ID")
        self.rejected("DUPLICATE_SHARED_EDITORIAL_ID")

    def test_missing_anchor_is_rejected(self):
        path = self.base / "answers.ko.md"
        path.write_text(path.read_text().replace('id="cap-ex1"', 'id="removed"').replace('## CAP-EX1', '## Removed'))
        self.rejected("LOCAL_REFERENCE_INVALID")

    def test_answer_text_tamper_is_rejected(self):
        path = self.base / "answers.ko.md"
        row = strict_json(self.base / "practice.ko.json")["exercises"][0]["expectedRows"][0][1]
        self.assertIn(row, path.read_text())
        path.write_text(path.read_text().replace(row, "tampered answer"))
        self.rejected("SHARED_ANSWER_TEXT_MISMATCH")

    @unittest.skipUnless(importlib.util.find_spec("jsonschema"), "NOT_RUN: full engine missing")
    def test_real_engine_validates_shared_contract_and_rejects_rights_omission(self):
        from content_schema_validation import validate_full
        result = validate_full(self.root)
        self.assertEqual(result["status"], "PASS")
        self.assertEqual(result["schemaEngine"]["documentCount"], 67)
        self.change("metadata.json", lambda d: d["assetReviewRecords"][0].pop("rights"))
        result = validate_full(self.root)
        self.assertEqual(result["fullSchemaEngine"], "FAIL")
        self.assertTrue(any(e["code"] == "FULL_SCHEMA_INVALID" and e["file"].endswith("metadata.json")
                            for e in result["errors"]))


CASES = [
    ("missing_rights", "metadata.json", ["assetReviewRecords", 0, "rights"], None, "STRUCTURE_INVALID"),
    ("missing_unknown", "metadata.json", ["assetReviewRecords", 0, "rights", "status"], None, "STRUCTURE_INVALID"),
    ("rights_approval", "metadata.json", ["assetReviewRecords", 0, "rights", "status"], "APPROVED", "STRUCTURE_INVALID"),
    ("permission_grant", "metadata.json", ["assetReviewRecords", 0, "rights", "allowedActions", "display"], True, "STRUCTURE_INVALID"),
    ("publishable", "metadata.json", ["publishable"], True, "STRUCTURE_INVALID"),
    ("expert_approval", "metadata.json", ["authorityBoundary", "expertReview"], "APPROVED", "STRUCTURE_INVALID"),
    ("canonical_import", "metadata.json", ["authorityBoundary", "canonicalRelationsImported"], 1, "SHARED_AUTHORITY_ESCALATION"),
    ("canonical_mapping", "metadata.json", ["candidateBindings", 0, "canonicalConceptId"], "concept:fake", "STRUCTURE_INVALID"),
    ("proposal_approval", "case.json", ["caseStudy", "crossUnitProposals", 0, "state"], "APPROVED", "STRUCTURE_INVALID"),
    ("canonical_relation", "case.json", ["caseStudy", "crossUnitProposals", 0, "canonicalRelationId"], "relation:fake", "STRUCTURE_INVALID"),
    ("duplicate_asset_id", "metadata.json", ["assetReviewRecords", 1, "id"], "CAP-CASE", "DUPLICATE_ID"),
    ("wrong_case_id", "practice.ko.json", ["caseId"], "editorial:case:other", "SHARED_CASE_ID_MISMATCH"),
    ("module_binding", "metadata.json", ["candidateBindings", 0, "moduleBindingRef"], "../c03/module.json#/conceptBinding", "SHARED_MODULE_BINDING_MISMATCH"),
    ("objective_source_id", "metadata.json", ["objectiveReferences", 0, "sourceObjectiveId"], "editorial:objective:fake", "SOURCE_ID_MISMATCH"),
    ("objective_source_hash", "metadata.json", ["objectiveReferences", 0, "sourceReference", "entitySha256"], "0" * 64, "SOURCE_ENTITY_HASH_MISMATCH"),
    ("negative_pointer", "metadata.json", ["objectiveReferences", 0, "sourceReference", "jsonPointer"], "/entities/-1", "SOURCE_REFERENCE_INVALID"),
    ("source_version", "metadata.json", ["source", "versionId"], "999", "SHARED_SOURCE_VERSION_MISMATCH"),
    ("case_hash", "case.json", ["caseStudySha256"], "0" * 64, "SHARED_CASE_HASH_MISMATCH"),
    ("expected_answer", "practice.ko.json", ["exercises", 0, "expectedRows", 0, 1], "wrong answer", "SHARED_EXERCISE_SOURCE_VALUE_MISMATCH"),
    ("rubric_source", "practice.ko.json", ["exercises", 0, "rubric", "criteria", 0, "text"], "wrong criterion", "SHARED_RUBRIC_SOURCE_MISMATCH"),
    ("snapshot_hash", "source.snapshot.v12.json", ["entitiesSha256"], "0" * 64, "SNAPSHOT_HASH_MISMATCH"),
    ("counting_as_module_exercise", "metadata.json", ["includedInSeventeenModuleExerciseCount"], True, "STRUCTURE_INVALID"),
    ("exercise_count", "metadata.json", ["sharedExerciseCount"], 2, "SHARED_EXERCISE_COUNT_MISMATCH"),
    ("rubric_sum", "practice.ko.json", ["exercises", 0, "rubric", "maxPoints"], 11, "RUBRIC_SCORE_MISMATCH"),
    ("total_score", "practice.ko.json", ["scoring", "totalMaxPoints"], 11, "SCORING_TOTAL_MISMATCH"),
    ("answer_target", "practice.ko.json", ["exercises", 0, "answerRef"], "answers.ko.md#wrong", "SHARED_ANSWER_TARGET_MISMATCH"),
    ("runtime_hash", "metadata.json", ["runtime", "receiptSha256"], "0" * 64, "SHARED_RECEIPT_HASH_MISMATCH"),
    ("receipt_input_hash", "execution.receipt.json", ["filesSha256", "capstone_reader.py"], "0" * 64, "SHARED_RECEIPT_INPUT_HASH_MISMATCH"),
    ("runtime_promotion", "metadata.json", ["runtime", "httpExecuted"], True, "STRUCTURE_INVALID"),
    ("receipt_claim", "execution.receipt.json", ["httpExecuted"], True, "SHARED_RECEIPT_CLAIM_MISMATCH"),
    ("request_reference", "case.json", ["caseStudy", "coverage", 0, "requestEvidenceIds"], ["T999"], "SHARED_COVERAGE_REFERENCE_INVALID"),
    ("path_escape", "metadata.json", ["files", "CODE"], "../../../../../outside.py", "LOCAL_REFERENCE_INVALID"),
    ("absolute_path", "metadata.json", ["files", "CODE"], "/etc/passwd", "LOCAL_REFERENCE_INVALID"),
]


def install(name, file, path, value, code):
    def test(self):
        def mutate(data):
            parent = data
            for key in path[:-1]:
                parent = parent[key]
            if value is None:
                del parent[path[-1]]
            else:
                parent[path[-1]] = copy.deepcopy(value)
        self.change(file, mutate)
        self.rejected(code)
    test.__name__ = "test_reject_" + name
    setattr(SharedCaseIntegrityTests, test.__name__, test)


for case in CASES:
    install(*case)


if __name__ == "__main__":
    unittest.main()
