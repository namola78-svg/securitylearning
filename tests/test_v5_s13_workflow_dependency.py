"""S13 source-only dependency closure and checkout v4 reference regressions."""
from __future__ import annotations
import copy
import importlib.util
from pathlib import Path
import unittest

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location("s13",ROOT/"scripts/verify_v5_s13_workflow_dependency.py")
gate=importlib.util.module_from_spec(spec)
spec.loader.exec_module(gate)

class S13DependencyContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data=gate.json_strict((ROOT/gate.MANIFEST).read_bytes())

    def tamper(self,fn,code):
        obj=copy.deepcopy(self.data)
        fn(obj)
        with self.assertRaisesRegex(ValueError,code):
            gate.validate_contract(obj)

    def test_01_fixed_source_contract_and_hold(self):
        gate.validate_contract(self.data)
        self.assertEqual(self.data["expectedRelations"]["unionCount"],1230)
        self.assertEqual(self.data["guidance"]["workflowSourceEdits"],"NONE")

    def test_02_duplicate_json_keys_fail(self):
        with self.assertRaisesRegex(ValueError,"DUPLICATE_JSON_KEY"):
            gate.json_strict(b'{"x":1,"x":2}')

    def test_03_fake_parent_head_rejected(self):
        self.tamper(lambda m:m.update(parentHead195="f"*40),
                    "IDENTITY_OR_PARENT_DRIFT")

    def test_04_manifest_git_blob_tamper_rejected(self):
        self.tamper(lambda m:m["historicalInputManifests"][0].update(gitBlobSha="f"*40),
                    "PINNED_INPUT_MANIFEST_METADATA_DRIFT")

    def test_05_historic_count_underreport_rejected(self):
        self.tamper(lambda m:m["historicalInputManifests"][2].update(pins=8),
                    "PINNED_INPUT_MANIFEST_METADATA_DRIFT")

    def test_06_web_152_coverage_cannot_be_omitted(self):
        self.tamper(lambda m:m["historicalInputManifests"][1]["pathsByCategory"].update(web=0),
                    "PINNED_INPUT_MANIFEST_METADATA_DRIFT")

    def test_07_nested_subset_claim_tamper_rejected(self):
        self.tamper(lambda m:m["expectedRelations"].update(sevenContainsSix=False),
                    "SUBSET_OR_PIN_COUNTS_DRIFT")

    def test_08_root_and_diagnostics_pins_rejected_on_removal(self):
        self.tamper(lambda m:m["rootOtherPins"].pop(),"ROOT_OTHER_PINS_SCOPE_DRIFT")

    def test_09_conservative_path_selector_tamper_rejected(self):
        self.tamper(lambda m:m["conservativeCoveragePrefixes"].remove("web/"),
                    "COVERAGE_POLICY_DRIFT")

    def test_10_checkout_commit_cannot_be_fake_approved(self):
        self.tamper(lambda m:m["upstreamCheckoutV4"].update(compatibility="PASS"),
                    "UPSTREAM_ACTION_TAG_OBSERVATION_DRIFT")

    def test_11_checkout_sha_cannot_be_replaced_without_new_source_check(self):
        self.tamper(lambda m:m["upstreamCheckoutV4"].update(observedCommit="0"*40),
                    "UPSTREAM_ACTION_TAG_OBSERVATION_DRIFT")

    def test_12_cannot_claim_actions_ran(self):
        self.tamper(lambda m:m["guidance"].update(workflowsExecuted=1),
                    "UNAUTHORIZED_CI_OR_RIGHTS_APPROVAL")

    def test_13_cannot_approve_merge(self):
        self.tamper(lambda m:m["guidance"].update(mainMerge="READY"),
                    "UNAUTHORIZED_CI_OR_RIGHTS_APPROVAL")

    def test_14_cannot_extend_changed_file_scope(self):
        self.tamper(lambda m:m["expectedChangedPaths"].append(".github/workflows/change.yml"),
                    "S13_CHANGED_FILE_SCOPE_DRIFT")

    def test_15_direct_import_chain_is_explicit(self):
        scheduling=gate.imported_local_modules(
            (ROOT/gate.CHAIN[0]).read_text(encoding="utf-8"))
        seven=gate.imported_local_modules(
            (ROOT/gate.CHAIN[1]).read_text(encoding="utf-8"))
        six=gate.imported_local_modules(
            (ROOT/gate.CHAIN[2]).read_text(encoding="utf-8"))
        self.assertIn("seven_package_companion_integration",scheduling)
        self.assertIn("six_package_sql_integration",seven)
        self.assertIn("six_package_navigation",six)

    def test_16_candidate_frozen_scope_covers_web_and_root_and_github(self):
        for p in ("web/package-lock.json",
                  "content/drafts/cppg/course.md",
                  ".github/workflows/pr-ci.yml",
                  "ci-evidence/pr10-ci60-ci62-expected.json",
                  "diagnostics/http-transport.mjs",
                  "AGENTS.md",".gitattributes"):
            with self.subTest(path=p):
                self.assertTrue(gate.path_covered(p,self.data["rootOtherPins"]))
        self.assertFalse(gate.path_covered("random-unknown-root.txt",
                                           self.data["rootOtherPins"]))

if __name__=="__main__":
    unittest.main()
