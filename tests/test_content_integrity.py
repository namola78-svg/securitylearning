"""Real editorial fixtures, normal and deliberately malformed temporary copies.

No authored file is rewritten; no lesson example, shell or DB is executed.
"""

import copy
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from content_integrity import (  # noqa: E402
    Checker, anchors, pointer, semantic_hash, strict_json, validate_repository,
)


def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


class ContentIntegrityTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.base = self.root / "content/drafts/info-process-engineer/c12"
        shutil.copytree(ROOT / "content/drafts/info-process-engineer/c12", self.base)
        sibling = self.base.parent / "c13"
        sibling.mkdir()
        shutil.copyfile(ROOT / "content/drafts/info-process-engineer/c13/lesson.ko.md", sibling / "lesson.ko.md")

    def mutate(self, file, fn):
        path = self.base / file
        data = strict_json(path)
        fn(data)
        write_json(path, data)

    def assert_rejected(self, code):
        result = validate_repository(self.root)
        self.assertEqual(result["status"], "FAIL")
        self.assertIn(code, {e["code"] for e in result["errors"]}, result["errors"])

    def test_normal_c12_and_explicit_scope_question_pass_without_mutation_or_execution(self):
        before = {p: hashlib.sha256(p.read_bytes()).hexdigest() for p in self.root.rglob("*") if p.is_file()}
        with patch("socket.socket", side_effect=AssertionError("network forbidden")), \
             patch("subprocess.Popen", side_effect=AssertionError("execution forbidden")):
            result = validate_repository(self.root)
        self.assertEqual(result["errors"], [])
        self.assertEqual(result["status"], "PASS")
        self.assertEqual(result["remoteCI"], "NOT_ASSESSED")
        self.assertFalse(result["publishable"])
        self.assertEqual(before, {p: hashlib.sha256(p.read_bytes()).hexdigest() for p in before})

    def test_current_full_tree_passes_with_preserved_variants(self):
        shutil.rmtree(self.root / "content")
        shutil.copytree(ROOT / "content", self.root / "content", ignore=shutil.ignore_patterns("validation"))
        result = validate_repository(self.root)
        self.assertEqual(result["errors"], [])
        self.assertEqual(result["modulesChecked"], 17)
        self.assertEqual(result["assetRecordsChecked"], 846)
        self.assertEqual(len(result["warnings"]), 9)

    def test_current_reference_is_a_valid_fallback_for_the_same_source_entity(self):
        # Later manuscripts carry a second independently bound capture.
        # Removing the historical reference alone is not a missing-reference case.
        def remove_historical(d):
            objective = d["learningObjectives"][0]
            self.assertIn("currentSourceReference", objective)
            del objective["sourceReference"]
        self.mutate("module.json", remove_historical)
        result = validate_repository(self.root)
        self.assertEqual(result["status"], "PASS")
        self.assertEqual(result["errors"], [])

    def test_reintroduced_c02_c03_negative_pointers_are_all_rejected(self):
        shutil.rmtree(self.root / "content")
        shutil.copytree(ROOT / "content", self.root / "content", ignore=shutil.ignore_patterns("validation"))
        expected = set()
        for c in ("c02", "c03"):
            path = self.root / "content/drafts/info-process-engineer" / c / "module.json"
            data = strict_json(path)
            for asset in data["assetReviewRecords"]:
                if asset["id"] in {"Q1", "Q2", "Q3", "Q4", "Q5", "Q6"}:
                    self.assertEqual(asset.get("jsonPointer"), "/questions/" + str(int(asset["id"][1:]) - 1))
                    asset["jsonPointer"] = "/questions/-1"
                    expected.add((str(path.relative_to(self.root)), asset["id"]))
            write_json(path, data)
        # Isolate pointer semantics from the independently enforced index bytes.
        index_path = self.root / "content/CANDIDATE_MODULE_INDEX.json"
        index = strict_json(index_path)
        for row in index["modules"]:
            if row["candidateId"] in {"C02", "C03"}:
                raw = (self.root / "content" / row["files"]["metadata"]["path"]).read_bytes()
                row["files"]["metadata"]["blobSha"] = hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
        write_json(index_path, index)
        result = validate_repository(self.root)
        self.assertEqual(result["status"], "FAIL")
        self.assertEqual(len(result["errors"]), 12)
        self.assertEqual({e["code"] for e in result["errors"]}, {"ASSET_POINTER_INVALID"})
        self.assertEqual({(e["file"], e["at"]) for e in result["errors"]}, expected)

    def test_duplicate_module_and_editorial_ids_across_directories_fail(self):
        shutil.copytree(self.base, self.base.parent / "duplicate")
        self.assert_rejected("DUPLICATE_MODULE_ID")
        self.assert_rejected("DUPLICATE_EDITORIAL_ID")

    def test_source_entity_tamper_even_after_snapshot_aggregate_rehash_fails(self):
        def tamper(d):
            d["entities"][1]["text"] = "changed"
            d["entitiesSha256"] = semantic_hash(d["entities"])
        self.mutate("source.snapshot.json", tamper)
        self.assert_rejected("SOURCE_ENTITY_HASH_MISMATCH")

    def test_duplicate_json_keys_fail(self):
        path = self.base / "module.json"
        path.write_text('{"moduleId":"a","moduleId":"b"}')
        self.assert_rejected("MALFORMED_INPUT")

    def test_non_finite_json_is_rejected(self):
        (self.base / "module.json").write_text('{"x": NaN}')
        self.assert_rejected("MALFORMED_INPUT")

    def test_missing_file_fails(self):
        (self.base / "answers.ko.md").unlink()
        self.assert_rejected("LOCAL_REFERENCE_INVALID")

    def test_anchor_removed_fails(self):
        path = self.base / "answers.ko.md"
        path.write_text(path.read_text().replace('id="q1"', 'id="lost-q1"').replace('## Q1\n', '## Lost Q1\n'))
        self.assert_rejected("LOCAL_REFERENCE_INVALID")

    def test_answer_prose_tamper_is_rejected(self):
        path = self.base / "answers.ko.md"
        text = strict_json(self.base / "practice.ko.json")["questions"][0]["modelAnswer"]
        self.assertIn(text, path.read_text())
        path.write_text(path.read_text().replace(text, "tampered answer"))
        self.assert_rejected("ANSWER_TEXT_MISMATCH")

    def test_symlink_escape_is_rejected_before_read(self):
        outside = self.root / "outside.json"
        outside.write_text('{"secret":"not a content file"}')
        path = self.base / "source.snapshot.json"
        path.unlink()
        path.symlink_to(outside)
        self.assert_rejected("LOCAL_REFERENCE_INVALID")

    def test_empty_tree_is_not_a_pass(self):
        shutil.rmtree(self.root / "content/drafts")
        self.assert_rejected("NO_MODULES")

    def test_index_detects_deleted_module(self):
        shutil.copyfile(ROOT / "content/CANDIDATE_MODULE_INDEX.json", self.root / "content/CANDIDATE_MODULE_INDEX.json")
        self.assert_rejected("LOCAL_REFERENCE_INVALID")

    def test_cli_failure_exit_and_json_output(self):
        self.mutate("practice.ko.json", lambda d: d.__setitem__("publishable", True))
        run = subprocess.run([sys.executable, str(ROOT / "scripts/content_integrity.py"), "--root", str(self.root)],
                             capture_output=True, text=True, check=False)
        self.assertEqual(run.returncode, 1)
        self.assertEqual(json.loads(run.stdout)["status"], "FAIL")

    def test_pointer_semantics_and_code_fence_anchors(self):
        self.assertEqual(pointer({"a/b": {"~": [7]}}, "/a~1b/~0/0"), 7)
        for invalid in ("/-1", "/01", "/+1", "/-", "/1"):
            with self.subTest(invalid=invalid), self.assertRaises((ValueError, IndexError)):
                pointer([7], invalid)
        with self.assertRaises(ValueError):
            pointer({}, "/bad~2escape")
        self.assertNotIn("fake", anchors('```html\n<a id="fake"></a>\n```'))

    def test_catalog_tamper_is_configuration_failure(self):
        import content_integrity
        with patch.object(content_integrity, "CATALOG_SHA256", "0" * 64):
            with self.assertRaisesRegex(ValueError, "catalog hash mismatch"):
                Checker(self.root)


# One independently named regression per field-level corruption; this keeps
# failures reviewable without copying the validator's implementation into tests.
MUTATIONS = [
    ("duplicate_objective_id", "module.json", ["learningObjectives", 1, "id"], "LO1", "DUPLICATE_ID"),
    ("duplicate_asset_id", "module.json", ["assetReviewRecords", 1, "id"], "LESSON", "DUPLICATE_ID"),
    ("missing_block_rights_record", "module.json", ["assetReviewRecords", 1, "id"], "OTHER", "CONTENT_BLOCK_ASSET_MISMATCH"),
    ("missing_card_editorial_id", "module.json", ["assetReviewRecords", 24, "sourceEntityId"], None, "CARD_SOURCE_ID_REQUIRED"),
    ("missing_asset_rights", "module.json", ["assetReviewRecords", 0, "rights"], None, "STRUCTURE_INVALID"),
    ("missing_unknown_status", "module.json", ["assetReviewRecords", 0, "rights", "status"], None, "STRUCTURE_INVALID"),
    ("invented_rights_approval", "module.json", ["assetReviewRecords", 0, "rights", "status"], "APPROVED", "STRUCTURE_INVALID"),
    ("invented_permission", "module.json", ["assetReviewRecords", 0, "rights", "allowedActions", "display"], True, "STRUCTURE_INVALID"),
    ("asset_publishable", "module.json", ["assetReviewRecords", 0, "publishable"], True, "STRUCTURE_INVALID"),
    ("missing_publishable", "module.json", ["assetReviewRecords", 0, "publishable"], None, "STRUCTURE_INVALID"),
    ("expert_approval", "module.json", ["assetReviewRecords", 0, "expertReview", "decision"], "APPROVED", "STRUCTURE_INVALID"),
    ("authority_publishable", "module.json", ["authorityBoundary", "publishable"], True, "STRUCTURE_INVALID"),
    ("authority_rights_omission", "module.json", ["authorityBoundary", "rightsStatus"], None, "STRUCTURE_INVALID"),
    ("competence_claim", "module.json", ["scope", "competenceClaimAllowed"], True, "STRUCTURE_INVALID"),
    ("mapping_promotion", "module.json", ["mappingReferences", 0, "mappingStage"], "APPROVED", "STRUCTURE_INVALID"),
    ("mapping_equivalence", "module.json", ["mappingReferences", 0, "matchKind"], "EXACT", "STRUCTURE_INVALID"),
    ("canonical_id", "module.json", ["conceptBinding", "canonicalConceptId"], "concept:fake", "STRUCTURE_INVALID"),
    ("human_approval", "module.json", ["conceptBinding", "reviewRef", "personalDirectReviewRecorded"], True, "STRUCTURE_INVALID"),
    ("definition_revision", "module.json", ["conceptBinding", "definitionRevision"], "draft-1", "CONCEPT_DEFINITION_MISMATCH"),
    ("definition_text", "module.json", ["conceptBinding", "definitionKo"], "wrong definition", "CONCEPT_DEFINITION_MISMATCH"),
    ("definition_pin", "module.json", ["conceptBinding", "commit"], "0" * 40, "CONCEPT_PIN_MISMATCH"),
    ("review_hash", "module.json", ["conceptBinding", "reviewRef", "subjectBindingSha256"], "0" * 64, "REVIEW_HASH_MISMATCH"),
    ("criterion_version", "module.json", ["mappingReferences", 0, "sourceVersion"], "2027-2029", "CRITERION_VERSION_MISMATCH"),
    ("mapping_concept", "module.json", ["mappingReferences", 0, "candidateConceptRef"], "C05", "MAPPING_RECORD_MISMATCH"),
    ("mapping_locator", "module.json", ["mappingReferences", 0, "sourceLocator", "pdfPhysicalPages"], [1], "MAPPING_RECORD_MISMATCH"),
    ("missing_mappings", "module.json", ["mappingReferences"], [], "MAPPING_SET_MISMATCH"),
    ("source_pdf_hash", "module.json", ["officialSourceRecords", 0, "sha256"], "0" * 64, "OFFICIAL_SOURCE_MISMATCH"),
    ("source_entity_hash", "module.json", ["learningObjectives", 0, "sourceReference", "entitySha256"], "0" * 64, "SOURCE_ENTITY_HASH_MISMATCH"),
    ("snapshot_pointer", "module.json", ["learningObjectives", 0, "sourceReference", "jsonPointer"], "/entities/0", "SNAPSHOT_POINTER_MISMATCH"),
    ("captured_pointer", "module.json", ["learningObjectives", 0, "sourceReference", "capturedLibraryEntityPointer"], "/entities/0", "SOURCE_POINTER_MISMATCH"),
    ("capture_version", "module.json", ["integratedSource", "libraryVersionId"], "999", "SOURCE_VERSION_MISMATCH"),
    ("snapshot_hash", "source.snapshot.json", ["entitiesSha256"], "0" * 64, "SNAPSHOT_HASH_MISMATCH"),
    ("missing_entity_reference", "module.json", ["learningObjectives", 0, "sourceReference"], None, "SOURCE_REFERENCE_REQUIRED"),
    ("objective_dangling", "practice.ko.json", ["questions", 0, "objectiveIds"], ["LO999"], "OBJECTIVE_REFERENCE_INVALID"),
    ("source_objective_dangling", "practice.ko.json", ["questions", 0, "sourceObjectiveIds"], ["editorial:objective:fake"], "SOURCE_OBJECTIVE_CAPTURE_MISMATCH"),
    ("negative_array_index", "module.json", ["assetReviewRecords", 10, "jsonPointer"], "/questions/-1", "ASSET_POINTER_INVALID"),
    ("wrong_asset_pointer", "module.json", ["assetReviewRecords", 10, "jsonPointer"], "/questions/1", "ASSET_POINTER_TARGET_MISMATCH"),
    ("missing_asset_pointer", "module.json", ["assetReviewRecords", 10, "jsonPointer"], None, "ASSET_POINTER_REQUIRED"),
    ("wrong_answer_pair", "practice.ko.json", ["questions", 0, "answerRef"], "answers.ko.md#q2", "ANSWER_TARGET_MISMATCH"),
    ("wrong_asset_pair", "practice.ko.json", ["questions", 0, "assetIds"], ["Q2", "Q2-EXPLANATION"], "ITEM_ASSET_PAIR_MISMATCH"),
    ("path_traversal", "module.json", ["files", "lesson"], "../../../../../outside.md", "LOCAL_REFERENCE_INVALID"),
    ("absolute_path", "module.json", ["files", "lesson"], "/etc/passwd", "LOCAL_REFERENCE_INVALID"),
    ("url_as_local_file", "module.json", ["files", "lesson"], "https://example.com/a", "LOCAL_REFERENCE_INVALID"),
    ("missing_technical_rights", "module.json", ["technicalSources", 0, "rightsStatus"], None, "STRUCTURE_INVALID"),
    ("bool_as_revision", "module.json", ["formatRevision"], True, "STRUCTURE_INVALID"),
    ("runtime_dto_promotion", "module.json", ["schemaStatus"], "APPROVED_RUNTIME_DTO", "STRUCTURE_INVALID"),
    ("product_evidence_write", "practice.ko.json", ["scoring", "learnerEvidenceWrites"], True, "STRUCTURE_INVALID"),
    ("automatic_grading", "practice.ko.json", ["scoring", "automaticGrading"], True, "STRUCTURE_INVALID"),
    ("rubric_total", "practice.ko.json", ["questions", 0, "rubric", "maxPoints"], 9, "RUBRIC_SCORE_MISMATCH"),
    ("score_total", "practice.ko.json", ["scoring", "totalMaxPoints"], 999, "SCORING_TOTAL_MISMATCH"),
    ("module_revision", "practice.ko.json", ["moduleRevision"], "draft-999", "MODULE_PRACTICE_MISMATCH"),
]


def install_mutation_test(name, file, path, value, code):
    def test(self):
        def change(data):
            parent = data
            for key in path[:-1]:
                parent = parent[key]
            if value is None:
                del parent[path[-1]]
                if name == "missing_entity_reference":
                    # Remove every supported alternative so this still exercises
                    # total absence on versioned manuscripts, not valid fallback.
                    parent.pop("currentSourceReference", None)
                    parent.pop("sourceReferences", None)
            else:
                parent[path[-1]] = copy.deepcopy(value)
        self.mutate(file, change)
        self.assert_rejected(code)
    test.__name__ = "test_reject_" + name
    setattr(ContentIntegrityTests, test.__name__, test)


for case in MUTATIONS:
    install_mutation_test(*case)


if __name__ == "__main__":
    unittest.main()
