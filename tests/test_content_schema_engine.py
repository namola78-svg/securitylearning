"""Full-engine tests. A missing optional engine is explicitly NOT_RUN, never PASS.

The dedicated engine CI installs the pinned requirements before discovery.
The existing standard-library CI can still discover the original tests.
"""

import copy
import importlib.metadata
import importlib.util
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
from content_schema_validation import (  # noqa: E402
    EngineUnavailable, FullEngine, SCHEMA, validate_full,
)
from content_integrity import strict_json  # noqa: E402


@unittest.skipUnless(importlib.util.find_spec("jsonschema"), "NOT_RUN: install hash-locked full schema engine")
class ContentSchemaEngineTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.base = self.root / "content/drafts/info-process-engineer/c12"
        shutil.copytree(ROOT / "content/drafts/info-process-engineer/c12", self.base)
        other = self.base.parent / "c13"
        other.mkdir()
        shutil.copyfile(ROOT / "content/drafts/info-process-engineer/c13/lesson.ko.md", other / "lesson.ko.md")

    def change(self, path, callback):
        data = strict_json(path)
        callback(data)
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")

    def custom_schema(self, callback):
        schema = strict_json(SCHEMA)
        callback(schema)
        path = self.root / "schema.json"
        path.write_text(json.dumps(schema))
        return path

    def test_current_full_corpus_runs_real_engine_and_cross_checks(self):
        result = validate_full()
        self.assertEqual(result["status"], "PASS")
        self.assertEqual(result["fullSchemaEngine"], "PASS")
        self.assertEqual(result["schemaEngine"]["documentCount"], 71)
        self.assertEqual({d["kind"] for d in result["schemaEngine"]["documents"]
                          if "learning-guide" in d["file"]}, {"learningGuide", "learningGuideSource"})
        self.assertEqual(result["sharedCasesChecked"], 1)
        self.assertEqual(result["sharedAssetRecordsChecked"], 11)
        self.assertEqual(result["schemaEngine"]["schemaSelfValidation"], "PASS")
        self.assertEqual(result["schemaEngine"]["dependencies"]["jsonschema"], "4.25.1")
        self.assertEqual(len(result["warnings"]), 9)

    def test_validation_is_offline_read_only_and_never_executes_examples(self):
        before = {p: p.read_bytes() for p in self.root.rglob("*") if p.is_file()}
        with patch("socket.socket", side_effect=AssertionError("no network")), \
             patch("urllib.request.urlopen", side_effect=AssertionError("no URL retrieval")), \
             patch("subprocess.Popen", side_effect=AssertionError("no examples")):
            result = validate_full(self.root)
        self.assertEqual(result["status"], "PASS")
        self.assertEqual(before, {p: p.read_bytes() for p in before})

    def test_real_engine_requires_unknown_rights_on_both_guide_wrappers(self):
        engine = FullEngine()
        base = ROOT / "content/drafts/info-process-engineer/c02"
        for name, kind in (("learning-guide.json", "learningGuide"), ("learning-guide.source.json", "learningGuideSource")):
            with self.subTest(kind=kind):
                value = strict_json(base / name)
                self.assertEqual(engine.errors(value, kind), [])
                del value["rightsStatus"]
                self.assertTrue(any(e["keyword"] == "required" for e in engine.errors(value, kind)))

    def test_c03_extended_activity_profile_has_required_fields_and_no_ambiguity(self):
        engine = FullEngine()
        value = strict_json(ROOT / "content/drafts/info-process-engineer/c03/learning-guide.json")
        self.assertEqual(engine.errors(value, "learningGuide"), [])
        value["activityAnnotations"][0]["localCardTextIndependentlyParsed"] = False
        self.assertTrue(any(e["keyword"] == "oneOf" for e in engine.errors(value, "learningGuide")))
        del value["activityAnnotations"][0]["localCardTextIndependentlyParsed"]
        del value["activityAnnotations"][0]["executionMeaning"]
        self.assertTrue(any(e["keyword"] == "oneOf" for e in engine.errors(value, "learningGuide")))

    def test_c03_table_example_cannot_omit_input_or_claim_execution(self):
        engine = FullEngine()
        value = strict_json(ROOT / "content/drafts/info-process-engineer/c03/learning-guide.json")
        value["objectiveRoutes"][0]["example"]["executionStatus"] = "EXECUTED"
        self.assertTrue(any(e["keyword"] == "const" for e in engine.errors(value, "learningGuide")))
        value["objectiveRoutes"][0]["example"]["executionStatus"] = "AUTHOR_REASONED_NOT_PRODUCT_TEST"
        del value["objectiveRoutes"][0]["example"]["rows"]
        self.assertTrue(any(e["keyword"] == "anyOf" for e in engine.errors(value, "learningGuide")))

    def test_anyof_is_evaluated_by_real_engine(self):
        schema = self.custom_schema(lambda d: d["$defs"]["module"]["properties"].update(
            {"titleKo": {"anyOf": [{"type": "integer"}, {"const": "different title"}]}}))
        result = validate_full(self.root, schema)
        self.assertEqual(result["fullSchemaEngine"], "FAIL")
        self.assertTrue(any(e.get("keyword") == "anyOf" for e in result["errors"]))

    def test_if_then_is_evaluated_by_real_engine(self):
        schema = self.custom_schema(lambda d: d["$defs"]["module"].update({
            "if": {"properties": {"editorialOnly": {"const": True}}},
            "then": {"required": ["deliberatelyMissingEngineTestField"]}}))
        result = validate_full(self.root, schema)
        self.assertEqual(result["fullSchemaEngine"], "FAIL")
        self.assertTrue(any(e.get("keyword") == "required" for e in result["errors"]))

    def test_unevaluated_properties_is_evaluated(self):
        schema = self.custom_schema(lambda d: d["$defs"]["module"].update({"unevaluatedProperties": False}))
        result = validate_full(self.root, schema)
        self.assertEqual(result["fullSchemaEngine"], "FAIL")
        self.assertTrue(any(e.get("keyword") == "unevaluatedProperties" for e in result["errors"]))

    def test_external_ref_is_rejected_before_network_retrieval(self):
        schema = self.custom_schema(lambda d: d["$defs"]["module"].update({"$ref": "https://example.invalid/schema"}))
        with patch("urllib.request.urlopen", side_effect=AssertionError("network attempted")):
            with self.assertRaisesRegex(ValueError, "external schema references"):
                FullEngine(schema)

    def test_external_dynamic_ref_is_rejected(self):
        schema = self.custom_schema(lambda d: d["$defs"]["module"].update({"$dynamicRef": "file:///etc/passwd"}))
        with self.assertRaisesRegex(ValueError, "external schema references"):
            FullEngine(schema)

    def test_invalid_schema_fails_self_validation(self):
        from jsonschema.exceptions import SchemaError
        schema = self.custom_schema(lambda d: d["$defs"]["module"].update({"type": 123}))
        with self.assertRaises(SchemaError):
            FullEngine(schema)

    def test_wrong_dialect_fails(self):
        schema = self.custom_schema(lambda d: d.update({"$schema": "https://json-schema.org/draft-07/schema#"}))
        with self.assertRaisesRegex(ValueError, "2020-12"):
            FullEngine(schema)

    def test_missing_definition_fails(self):
        schema = self.custom_schema(lambda d: d["$defs"].pop("snapshot"))
        with self.assertRaisesRegex(ValueError, "missing document definition"):
            FullEngine(schema)

    def test_missing_dependency_is_never_subset_fallback(self):
        with patch("importlib.metadata.version", side_effect=importlib.metadata.PackageNotFoundError("jsonschema")):
            with self.assertRaises(EngineUnavailable):
                FullEngine()

    def test_different_dependency_version_is_rejected(self):
        version = importlib.metadata.version
        with patch("importlib.metadata.version", side_effect=lambda n: "0.0.0" if n == "jsonschema" else version(n)):
            with self.assertRaisesRegex(EngineUnavailable, "version mismatch"):
                FullEngine()

    def test_bool_cannot_satisfy_integer_revision(self):
        module = strict_json(self.base / "module.json")
        module["formatRevision"] = True
        self.assertTrue(any(e["keyword"] == "type" for e in FullEngine().errors(module, "module")))

    def test_missing_rights_and_publication_promotion_are_rejected(self):
        module = strict_json(self.base / "module.json")
        module["assetReviewRecords"][0].pop("rights")
        module["authorityBoundary"]["publishable"] = True
        errors = FullEngine().errors(module, "module")
        self.assertEqual({e["keyword"] for e in errors}, {"required", "const"})

    def test_engine_pass_does_not_override_invalid_cross_file_reference(self):
        self.change(self.base / "module.json", lambda d: d["assetReviewRecords"][10].update({"jsonPointer": "/questions/-1"}))
        result = validate_full(self.root)
        self.assertEqual(result["fullSchemaEngine"], "PASS")
        self.assertEqual(result["status"], "FAIL")
        self.assertTrue(any(e["code"] == "ASSET_POINTER_INVALID" for e in result["errors"]))

    def test_declared_practice_file_is_the_one_validated(self):
        alternate = self.base / "alternate-practice.json"
        shutil.copyfile(self.base / "practice.ko.json", alternate)
        self.change(alternate, lambda d: d.update({"publishable": True}))
        self.change(self.base / "module.json", lambda d: d["files"].update({"practice": alternate.name}))
        result = validate_full(self.root)
        self.assertEqual(result["fullSchemaEngine"], "FAIL")
        self.assertTrue(any(x["file"].endswith(alternate.name) for x in result["schemaEngine"]["documents"]))

    def test_missing_practice_fails_without_vacuous_success(self):
        (self.base / "practice.ko.json").unlink()
        result = validate_full(self.root)
        self.assertEqual(result["fullSchemaEngine"], "FAIL")
        self.assertTrue(any(e["code"] == "FULL_SCHEMA_INPUT_INVALID" for e in result["errors"]))

    def test_symlink_escape_fails(self):
        outside = self.root / "outside.json"
        outside.write_text("{}")
        path = self.base / "source.snapshot.json"
        path.unlink()
        path.symlink_to(outside)
        result = validate_full(self.root)
        self.assertEqual(result["status"], "FAIL")
        self.assertEqual(result["fullSchemaEngine"], "FAIL")

    def test_no_documents_fails(self):
        shutil.rmtree(self.root / "content/drafts")
        result = validate_full(self.root)
        self.assertEqual(result["fullSchemaEngine"], "FAIL")
        self.assertTrue(any(e["code"] == "FULL_SCHEMA_NO_DOCUMENTS" for e in result["errors"]))

    def test_unknown_shared_metadata_fails_instead_of_being_silently_excluded(self):
        path = self.base.parent / "shared-case/metadata.json"
        path.parent.mkdir()
        path.write_text("{}")
        result = validate_full(self.root)
        self.assertEqual(result["scopeExclusions"], [])
        self.assertEqual(result["status"], "FAIL")
        self.assertEqual(result["fullSchemaEngine"], "FAIL")
        self.assertTrue(any(e["code"] == "FULL_SCHEMA_INVALID" and e["file"].endswith("metadata.json")
                            for e in result["errors"]))

    def test_cli_without_site_packages_reports_not_run_and_nonzero(self):
        run = subprocess.run([sys.executable, "-S", str(ROOT / "scripts/content_schema_validation.py"),
                              "--root", str(self.root)], capture_output=True, text=True, check=False)
        self.assertEqual(run.returncode, 2, run.stderr)
        result = json.loads(run.stdout)
        self.assertEqual(result["fullSchemaEngine"], "NOT_RUN")
        self.assertEqual(result["errors"][0]["code"], "SCHEMA_ENGINE_UNAVAILABLE")


if __name__ == "__main__":
    unittest.main()
