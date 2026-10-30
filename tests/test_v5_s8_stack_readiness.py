"""V5-S8 merge-readiness contract negatives: no repository writes."""
from __future__ import annotations

import copy
import importlib.util
from pathlib import Path
import unittest

ROOT=Path(__file__).resolve().parents[1]
SCRIPT=ROOT/"scripts/verify_v5_s8_stack_readiness.py"
spec=importlib.util.spec_from_file_location("s8_readiness",SCRIPT)
audit=importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)

class V5S8StackReadinessTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source=audit.strict_json((ROOT/audit.MANIFEST).read_bytes())

    def reject(self,change,code):
        manifest=copy.deepcopy(self.source)
        change(manifest)
        with self.assertRaisesRegex(ValueError,code):
            audit.check_contract(manifest)

    def test_01_initial_contract_no_merge_approval(self):
        audit.check_contract(self.source)
        self.assertEqual(self.source["cumulative"]["uniqueChangedPaths"],34)
        self.assertEqual(self.source["gates"]["mergeToMain"],"HOLD")

    def test_02_duplicate_json_keys_rejected(self):
        with self.assertRaisesRegex(ValueError,"DUPLICATE_JSON_KEY"):
            audit.strict_json(b'{"format":"a","format":"b"}')

    def test_03_parent_head_tamper_rejected(self):
        self.reject(lambda x:x.update(verifiedParentHead189="a"*40),
                    "AUDIT_SOURCE_IDENTITY_DRIFT")

    def test_04_main_change_claim_rejected(self):
        self.reject(lambda x:x["mainComparison"].update(integrationApproval="PASS"),
                    "MAIN_READINESS_ESCALATION")

    def test_05_main_comparison_300_file_cap_not_full_inventory(self):
        self.reject(lambda x:x["mainComparison"].update(
            completeChangedFileInventory="COMPLETE"),"MAIN_READINESS_ESCALATION")

    def test_06_merge_claim_rejected(self):
        self.reject(lambda x:x["gates"].update(mergeToMain="READY"),
                    "APPROVAL_OR_MERGE_ESCALATION")

    def test_07_publication_escalation_rejected(self):
        self.reject(lambda x:x["gates"].update(publishable=True),
                    "APPROVAL_OR_MERGE_ESCALATION")

    def test_08_canonical_approval_escalation_rejected(self):
        self.reject(lambda x:x["gates"].update(canonicalApproval="APPROVED"),
                    "APPROVAL_OR_MERGE_ESCALATION")

    def test_09_remote_actions_pass_laundering_rejected(self):
        self.reject(lambda x:x["evidence"].update(githubActions="PASS"),
                    "EVIDENCE_INFLATION")

    def test_10_legacy_modern_tree_failure_not_ignored(self):
        self.reject(lambda x:x["evidence"].update(legacyModernTree="PASS"),
                    "EVIDENCE_INFLATION")

    def test_11_missing_pr_stage_rejected(self):
        self.reject(lambda x:x["stages"].pop(),"STAGE_COUNT_DRIFT")

    def test_12_source_head_forgery_rejected(self):
        self.reject(lambda x:x["stages"][3].update(head="f"*40),
                    "STAGE_SCOPE_OR_HEAD_DRIFT")

    def test_13_unknown_file_added_to_stage_rejected(self):
        self.reject(lambda x:x["stages"][2]["changedPaths"].append("content/fake.json"),
                    "STAGE_SCOPE_OR_HEAD_DRIFT")

    def test_14_content_change_claim_rejected(self):
        self.reject(lambda x:x["cumulative"].update(contentEdits=1),
                    "CUMULATIVE_SCOPE_DRIFT")

    def test_15_extra_audit_file_rejected(self):
        self.reject(lambda x:x["auditDelta"].append("scripts/force_merge.py"),
                    "AUDIT_FILE_SCOPE_DRIFT")

    def test_16_prior_manifest_blob_missing_rejected(self):
        self.reject(lambda x:x["previousManifests"].pop(),
                    "PRIOR_MANIFEST_SCOPE_DRIFT")

    def test_17_new_hidden_approval_field_rejected(self):
        self.reject(lambda x:x.update(authorized=True),
                    "EXTRA_OR_MISSING_CONTRACT_KEYS")

if __name__=="__main__":
    unittest.main()
