"""Shared ownership, external links and historical execution are never approvals."""
import hashlib
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from content_integrity import strict_json
from learning_guide_integrity import validate_guides


class SharedGuideIntegrityTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        directory = Path("content/drafts/info-process-engineer")
        for name in ("c02", "c03", "document-read-case"):
            shutil.copytree(ROOT / directory / name, self.root / directory / name)
        shutil.copyfile(ROOT / directory / "review-case-enrollment-v1.json",
                        self.root / directory / "review-case-enrollment-v1.json")
        self.base = self.root / directory / "c03"

    def change(self, callback, name="learning-guide.json"):
        path = self.base / name
        data = strict_json(path)
        callback(data)
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")

    def activity(self, data, key="CAP-EX1"):
        return next(row for row in data["activityAnnotations"] if row["id"] == key)

    def reject(self, code):
        result = validate_guides(self.root)
        self.assertIn(code, {e["code"] for e in result["errors"]}, result["errors"])

    def test_two_guides_202_captures_are_read_only_without_execution(self):
        before = {p: hashlib.sha256(p.read_bytes()).hexdigest() for p in self.root.rglob("*") if p.is_file()}
        with patch("socket.socket", side_effect=AssertionError("network forbidden")), \
             patch("subprocess.Popen", side_effect=AssertionError("examples forbidden")):
            result = validate_guides(self.root)
        self.assertEqual(result["errors"], [])
        self.assertEqual(result["learningGuidesChecked"], 2)
        self.assertEqual(result["guideSourceRecordsChecked"], 202)
        self.assertEqual(len(result["guideExternalLinksOnHold"]), 8)
        self.assertEqual(len(result["guideHistoricalExecutionReferences"]), 3)
        self.assertTrue(all(r["newExecution"] == "NOT_RUN" and r["state"] == "HOLD"
                            for r in result["guideHistoricalExecutionReferences"]))
        self.assertEqual(before, {p: hashlib.sha256(p.read_bytes()).hexdigest() for p in before})

    def test_shared_owner_flag_cannot_be_cleared(self):
        self.change(lambda d: self.activity(d).update({"sharedOwnership": False}))
        self.reject("GUIDE_SHARED_OWNER_MISMATCH")

    def test_local_activity_cannot_claim_shared_owner(self):
        self.change(lambda d: self.activity(d, "EX1").update({"sharedOwnership": True}))
        self.reject("GUIDE_SHARED_OWNER_MISMATCH")

    def test_shared_activity_cannot_redirect_to_local_exercise(self):
        self.change(lambda d: self.activity(d).update({"localFile": "practice.ko.json"}))
        self.reject("GUIDE_SHARED_OWNER_MISMATCH")

    def test_shared_activity_cannot_use_another_exercise_pointer(self):
        self.change(lambda d: self.activity(d).update({"localFragment": "/exercises/1"}))
        self.reject("LOCAL_REFERENCE_INVALID")

    def test_shared_activity_cannot_be_new_module_asset(self):
        self.change(lambda d: self.activity(d).update({"countedAsNewModuleAsset": True}))
        self.reject("STRUCTURE_INVALID")

    def test_shared_activity_cannot_be_counted_as_third_local_practice(self):
        self.change(lambda d: d["counts"].update({"localPracticeAnnotations": 3}))
        self.reject("GUIDE_COUNTS_MISMATCH")

    def test_shared_activity_count_cannot_be_omitted(self):
        self.change(lambda d: d["counts"].pop("linkedSharedPracticeAnnotations"))
        self.reject("GUIDE_COUNTS_MISMATCH")

    def test_shared_row_cannot_be_omitted(self):
        self.change(lambda d: d["activityAnnotations"].pop())
        self.reject("GUIDE_ACTIVITY_COVERAGE_MISMATCH")

    def test_execution_meaning_cannot_be_current_evidence(self):
        self.change(lambda d: self.activity(d).update({"executionMeaning": "THIS_TASK_EXECUTED"}))
        self.reject("STRUCTURE_INVALID")

    def test_execution_status_cannot_be_invented(self):
        self.change(lambda d: self.activity(d).update({"sourceExecutionStatus": "NEW_RUNTIME_PASS"}))
        self.reject("GUIDE_EXECUTION_CLAIM_INVALID")

    def test_historical_source_cannot_claim_rerun(self):
        def mutate(d):
            record = next(r for r in d["records"] if r["sourcePointer"] == "/activityConceptAnnotations/annotations/26")
            record["value"]["exampleRerunInThisRevision"] = True
        self.change(mutate, "learning-guide.source.json")
        self.reject("GUIDE_AUTHORITY_ESCALATION")

    def test_source_learner_completion_cannot_be_claimed(self):
        def mutate(d):
            record = next(r for r in d["records"] if r["sourcePointer"] == "/activityConceptAnnotations/annotations/26")
            record["value"]["learnerCompletionState"] = "COMPLETE"
        self.change(mutate, "learning-guide.source.json")
        self.reject("GUIDE_AUTHORITY_ESCALATION")

    def test_outside_question_reference_cannot_disappear(self):
        self.change(lambda d: self.activity(d)["outOfModuleQuestionIds"].pop())
        self.reject("GUIDE_ACTIVITY_BINDING_MISMATCH")

    def test_outside_question_cannot_become_local_assessment(self):
        self.change(lambda d: self.activity(d)["comparisonQuestionIds"].append(self.activity(d)["outOfModuleQuestionIds"][0]))
        self.reject("GUIDE_ACTIVITY_BINDING_MISMATCH")

    def test_outside_route_blocks_cannot_disappear(self):
        self.change(lambda d: d["objectiveRoutes"][-1]["outOfModuleSupportingBlockIds"].pop())
        self.reject("GUIDE_ROUTE_MISMATCH")

    def test_outside_activity_block_cannot_be_invented(self):
        self.change(lambda d: self.activity(d)["outOfModuleReviewBlockIds"].append("editorial:block:invented"))
        self.reject("GUIDE_ACTIVITY_BINDING_MISMATCH")

    def test_captured_identity_alias_is_checked_if_present(self):
        self.change(lambda d: d["objectiveRoutes"][0]["sourceObjectiveReference"].update({"sourceRecordId": "editorial:objective:other"}))
        self.reject("GUIDE_CAPTURE_REFERENCE_MISMATCH")

    def test_actual_identity_still_binds_without_optional_alias(self):
        self.change(lambda d: d["objectiveRoutes"][0]["sourceObjectiveReference"].update({"jsonPointer": d["objectiveRoutes"][1]["sourceObjectiveReference"]["jsonPointer"]}))
        self.reject("GUIDE_CAPTURE_REFERENCE_MISMATCH")

    def test_card_rendering_cannot_be_marked_verified(self):
        self.change(lambda d: self.activity(d, "FC1").update({"cardRenderedTextIndependentlyParsed": True}))
        self.reject("STRUCTURE_INVALID")

    def test_missing_both_card_metadata_variants_is_rejected(self):
        self.change(lambda d: self.activity(d, "FC1").pop("cardRenderedTextIndependentlyParsed"))
        self.reject("GUIDE_ACTIVITY_PROFILE_MISMATCH")

    def test_both_card_metadata_variants_are_ambiguous(self):
        self.change(lambda d: self.activity(d, "FC1").update({"localCardTextIndependentlyParsed": False}))
        self.reject("GUIDE_CARD_PARSE_CLAIM_INVALID")

    def test_shared_activity_cannot_downgrade_to_legacy_metadata_profile(self):
        def mutate(d):
            for row in d["activityAnnotations"]:
                del row["cardRenderedTextIndependentlyParsed"]
                row["localCardTextIndependentlyParsed"] = False
        self.change(mutate)
        self.reject("GUIDE_EXECUTION_CLAIM_INVALID")

    def test_numeric_zero_is_not_a_false_card_parsing_claim(self):
        path = self.base.parent / "c02/learning-guide.json"
        value = strict_json(path)
        value["activityAnnotations"][0]["localCardTextIndependentlyParsed"] = 0
        path.write_text(json.dumps(value, ensure_ascii=False))
        self.reject("GUIDE_CARD_PARSE_CLAIM_INVALID")

    def test_held_annotation_keeps_source_and_local_goal_intersection(self):
        self.change(lambda d: next(r for r in d["questionAnnotations"] if r["id"] == "Q1").update({"guideObjectiveIds": ["LO1", "LO2"]}))
        self.reject("GUIDE_OBJECTIVE_INTERSECTION_MISMATCH")

    def test_held_variant_cannot_be_promoted_into_exact_route(self):
        self.change(lambda d: d["objectiveRoutes"][0]["guideQuestionIds"].append("Q1"))
        self.reject("GUIDE_ROUTE_MISMATCH")

    def test_reasoned_table_cannot_claim_new_execution(self):
        self.change(lambda d: d["objectiveRoutes"][0]["example"].update({"executionStatus": "EXECUTED"}))
        self.reject("STRUCTURE_INVALID")

    def test_reasoned_example_cannot_omit_all_input_forms(self):
        def mutate(d):
            del d["objectiveRoutes"][0]["example"]["rows"]
        self.change(mutate)
        self.reject("GUIDE_WORKED_EXAMPLE_INPUT_REQUIRED")


if __name__ == "__main__":
    unittest.main()
