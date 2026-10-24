"""Real guide sidecars: normal, missing, stale and fabricated review inputs."""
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
from content_integrity import semantic_hash, strict_json, validate_repository
from learning_guide_integrity import validate_guides


class LearningGuideIntegrityTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        shutil.copytree(ROOT / "content/drafts/info-process-engineer/c02",
                        self.root / "content/drafts/info-process-engineer/c02")
        shutil.copytree(ROOT / "content/drafts/info-process-engineer/document-read-case",
                        self.root / "content/drafts/info-process-engineer/document-read-case")
        # Shared local references are resolved, never executed.
        shutil.copyfile(ROOT / "content/drafts/info-process-engineer/review-case-enrollment-v1.json",
                        self.root / "content/drafts/info-process-engineer/review-case-enrollment-v1.json")
        self.base = self.root / "content/drafts/info-process-engineer/c02"

    def change(self, name, callback):
        path = self.base / name
        data = strict_json(path)
        callback(data)
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")

    def reject(self, code):
        result = validate_guides(self.root)
        self.assertIn(code, {e["code"] for e in result["errors"]}, result)

    def test_current_guide_92_records_and_uncaptured_context_stay_read_only(self):
        before = {p: hashlib.sha256(p.read_bytes()).hexdigest() for p in self.root.rglob("*") if p.is_file()}
        with patch("socket.socket", side_effect=AssertionError("no network")), \
             patch("subprocess.Popen", side_effect=AssertionError("no execution")):
            result = validate_guides(self.root)
        self.assertEqual(result["errors"], [])
        self.assertEqual(result["learningGuidesChecked"], 1)
        self.assertEqual(result["guideSourceRecordsChecked"], 92)
        self.assertEqual(len(result["guideUncapturedContextConceptsOnHold"]), 1)
        self.assertEqual(before, {p: hashlib.sha256(p.read_bytes()).hexdigest() for p in before})

    def test_source_value_tamper_is_rejected(self):
        self.change("learning-guide.source.json", lambda d: d["records"][0]["value"].update({"linkRationale": "changed"}))
        self.reject("GUIDE_VALUE_HASH_MISMATCH")

    def test_aggregate_rehash_does_not_hide_stale_value_hash(self):
        def mutate(d):
            d["records"][0]["value"]["linkRationale"] = "changed"
            d["recordsSha256"] = semantic_hash(d["records"])
        self.change("learning-guide.source.json", mutate)
        self.reject("GUIDE_VALUE_HASH_MISMATCH")

    def test_capture_pointer_cannot_bind_another_original_value(self):
        self.change("learning-guide.json", lambda d: d["objectiveRoutes"][0]["annotationReference"].update({"jsonPointer": "/records/1/value"}))
        self.reject("GUIDE_CAPTURE_REFERENCE_MISMATCH")

    def test_negative_capture_pointer_is_rejected(self):
        self.change("learning-guide.json", lambda d: d["objectiveRoutes"][0]["annotationReference"].update({"jsonPointer": "/records/-1/value"}))
        self.reject("LOCAL_REFERENCE_INVALID")

    def test_source_pointer_provenance_tamper_is_rejected(self):
        self.change("learning-guide.json", lambda d: d["objectiveRoutes"][0]["annotationReference"].update({"sourcePointer": "/entities/0"}))
        self.reject("GUIDE_CAPTURE_REFERENCE_MISMATCH")

    def test_duplicate_original_pointer_is_rejected(self):
        self.change("learning-guide.source.json", lambda d: d["records"].append(d["records"][0]))
        self.reject("DUPLICATE_ID")

    def test_missing_capture_record_is_rejected(self):
        self.change("learning-guide.source.json", lambda d: d["records"].pop())
        self.reject("GUIDE_RECORDS_HASH_MISMATCH")

    def test_missing_guide_unknown_rights_is_rejected(self):
        self.change("learning-guide.json", lambda d: d.pop("rightsStatus"))
        self.reject("STRUCTURE_INVALID")

    def test_missing_source_unknown_rights_is_rejected(self):
        self.change("learning-guide.source.json", lambda d: d.pop("rightsStatus"))
        self.reject("STRUCTURE_INVALID")

    def test_missing_captured_entity_rights_is_rejected(self):
        self.change("learning-guide.source.json", lambda d: d["records"][0]["value"].pop("rightsStatus"))
        self.reject("GUIDE_CAPTURE_RIGHTS_REQUIRED")

    def test_raw_classification_rights_omission_is_explicitly_wrapper_held(self):
        source = strict_json(self.base / "learning-guide.source.json")
        raw = [r for r in source["records"] if "/contentBlockIndex/" in r["sourcePointer"]]
        self.assertEqual(len(raw), 14)
        self.assertTrue(all("rightsStatus" not in r["value"] for r in raw))
        self.assertEqual(source["rightsStatus"], "UNKNOWN")
        self.assertEqual(validate_guides(self.root)["errors"], [])

    def test_guide_publication_promotion_is_rejected(self):
        self.change("learning-guide.json", lambda d: d.update({"publishable": True}))
        self.reject("STRUCTURE_INVALID")

    def test_fabricated_human_approval_is_rejected(self):
        self.change("learning-guide.json", lambda d: d["authorityBoundary"].update({"humanApprovalEvidence": "fabricated"}))
        self.reject("STRUCTURE_INVALID")

    def test_captured_canonical_approval_is_rejected(self):
        self.change("learning-guide.source.json", lambda d: d["records"][0]["value"].update({"canonicalId": "canonical:approved"}))
        self.reject("GUIDE_AUTHORITY_ESCALATION")

    def test_invented_nested_expert_approval_is_rejected(self):
        self.change("learning-guide.source.json", lambda d: d["records"][0]["value"].update({"expertReview": "APPROVED"}))
        self.reject("GUIDE_AUTHORITY_ESCALATION")

    def test_absolute_source_alias_is_rejected_even_if_it_points_to_same_file(self):
        self.change("learning-guide.json", lambda d: d.update({"sourceFile": str((self.base / "learning-guide.source.json").resolve())}))
        self.reject("LOCAL_REFERENCE_INVALID")

    def test_existing_other_file_cannot_replace_legacy_variant_ledger(self):
        self.change("learning-guide.json", lambda d: d.update({"legacyVariantReviewFile": "module.json"}))
        self.reject("GUIDE_LEGACY_REVIEW_MISMATCH")

    def test_question_wording_match_cannot_be_forged(self):
        self.change("learning-guide.json", lambda d: next(r for r in d["questionAnnotations"] if r["id"] == "Q1").update({"wordingMatchesSource": True}))
        self.reject("GUIDE_QUESTION_TEXT_MISMATCH")

    def test_held_variant_cannot_be_used_as_exact_route_check(self):
        self.change("learning-guide.json", lambda d: d["objectiveRoutes"][0]["guideQuestionIds"].append("Q1"))
        self.reject("GUIDE_ROUTE_MISMATCH")

    def test_boundary_question_cannot_gain_forced_goal(self):
        self.change("learning-guide.json", lambda d: next(r for r in d["questionAnnotations"] if r["boundaryOnly"]).update({"guideObjectiveIds": ["LO1"]}))
        self.reject("GUIDE_OBJECTIVE_INTERSECTION_MISMATCH")

    def test_answer_cannot_be_redirected_to_another_question(self):
        self.change("learning-guide.json", lambda d: d["questionAnnotations"][0].update({"answerRef": "answers.ko.md#q8"}))
        self.reject("GUIDE_LOCAL_QUESTION_MISMATCH")

    def test_whole_lesson_reference_cannot_claim_precise_block(self):
        self.change("learning-guide.json", lambda d: d["objectiveRoutes"][0]["supportingBlocks"][0].update({"localLocationPrecision": "EXPLICIT_LOCAL_ANCHOR"}))
        self.reject("GUIDE_ANCHOR_PRECISION_MISMATCH")

    def test_missing_anchor_is_rejected(self):
        self.change("learning-guide.json", lambda d: d["activityAnnotations"][0].update({"localFragment": "missing-anchor"}))
        self.reject("LOCAL_REFERENCE_INVALID")

    def test_source_version_cannot_drift(self):
        self.change("learning-guide.json", lambda d: d["source"].update({"versionId": "999"}))
        self.reject("GUIDE_SOURCE_VERSION_MISMATCH")

    def test_module_binding_hash_cannot_drift(self):
        self.change("learning-guide.json", lambda d: d.update({"moduleBindingSha256": "0" * 64}))
        self.reject("GUIDE_BINDING_HASH_MISMATCH")

    def test_mapping_hash_cannot_drift(self):
        self.change("learning-guide.json", lambda d: d.update({"mappingReferencesSha256": "0" * 64}))
        self.reject("GUIDE_BINDING_HASH_MISMATCH")

    def test_counts_cannot_include_worked_example_as_question(self):
        self.change("learning-guide.json", lambda d: d["counts"].update({"newQuestionBankQuestions": 4}))
        self.reject("STRUCTURE_INVALID")

    def test_duplicate_route_is_rejected(self):
        self.change("learning-guide.json", lambda d: d["objectiveRoutes"].append(d["objectiveRoutes"][0]))
        self.reject("DUPLICATE_ID")

    def test_omitted_activity_is_rejected(self):
        self.change("learning-guide.json", lambda d: d["activityAnnotations"].pop())
        self.reject("GUIDE_ACTIVITY_COVERAGE_MISMATCH")

    def test_missing_guide_asset_rights_record_is_rejected(self):
        self.change("module.json", lambda d: d["assetReviewRecords"].__setitem__(slice(None), [a for a in d["assetReviewRecords"] if a["file"] != "learning-guide.source.json"]))
        self.reject("GUIDE_ASSET_RIGHTS_COVERAGE_REQUIRED")

    def test_symlink_outside_content_is_rejected_before_read(self):
        path = self.base / "learning-guide.source.json"
        path.unlink()
        outside = self.root / "outside.json"
        outside.write_text("PRIVATE_SENTINEL_NOT_TO_BE_READ")
        path.symlink_to(outside)
        self.reject("LOCAL_REFERENCE_INVALID")

    def test_unknown_orphan_guide_is_not_silently_skipped(self):
        path = self.base.parent / "orphan/learning-guide.json"
        path.parent.mkdir()
        path.write_text("{}")
        self.reject("GUIDE_ORPHAN_INPUT")

    def test_missing_guide_declaration_is_rejected(self):
        self.change("module.json", lambda d: d["files"].pop("learningGuideMetadata"))
        self.reject("GUIDE_DECLARATION_REQUIRED")

    def test_malformed_json_fails_closed(self):
        (self.base / "learning-guide.json").write_text('{"format":1,"format":2}')
        self.reject("LOCAL_REFERENCE_INVALID")


if __name__ == "__main__":
    unittest.main()
