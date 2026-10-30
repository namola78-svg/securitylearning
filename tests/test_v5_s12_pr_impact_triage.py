"""S12 source-only content/workflow priority contract regressions, no CI execution."""
from __future__ import annotations
import copy
import importlib.util
from pathlib import Path
import unittest

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location("v5_s12",
    ROOT/"scripts/verify_v5_s12_pr_impact_triage.py")
gate=importlib.util.module_from_spec(spec)
spec.loader.exec_module(gate)


class S12ImpactAndRightsHoldTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data=gate.unique_json((ROOT/gate.MANIFEST).read_bytes())

    def reject(self,change,code):
        data=copy.deepcopy(self.data)
        change(data)
        with self.assertRaisesRegex(ValueError,code):
            gate.validate_contract(data)

    def test_01_manifest_is_inventory_not_workflow_authorization(self):
        gate.validate_contract(self.data)
        self.assertEqual(sum(gate.GROUPS.values()),996)
        self.assertEqual(self.data["requiredGates"]["workflowRuns"],0)

    def test_02_duplicate_manifest_keys_rejected(self):
        with self.assertRaisesRegex(ValueError,"DUPLICATE_JSON_KEY"):
            gate.unique_json(b'{"x":1,"x":2}')

    def test_03_wrong_parent_head_rejected(self):
        self.reject(lambda m:m.update(parentHead194="0"*40),
                    "CONTRACT_PARENT_OR_SCOPE_DRIFT")

    def test_04_content_count_underreport_rejected(self):
        self.reject(lambda m:m["contentNew"].update(count=300),
                    "CONTENT_COUNTS_OR_RIGHTS_DRIFT")

    def test_05_evidence_file_classification_underreport_rejected(self):
        self.reject(lambda m:m["contentNew"]["classification"].update(
                    **{"validation/evidence":0}),
                    "CONTENT_COUNTS_OR_RIGHTS_DRIFT")

    def test_06_rights_approval_rejected(self):
        self.reject(lambda m:m["requiredGates"].update(rightsStatus="APPROVED"),
                    "GATE_APPROVAL_ESCALATION")

    def test_07_actions_execution_claim_rejected(self):
        self.reject(lambda m:m["requiredGates"].update(workflowRuns=1),
                    "GATE_APPROVAL_ESCALATION")

    def test_08_unfiltered_workflow_downgrade_rejected(self):
        self.reject(lambda m:m["priorityWorkflows"][0].update(
                    observation="FILTERED_PR"),"PRIORITY_WORKFLOW_BLOB_OR_RISK_DRIFT")

    def test_09_sha_pin_assumption_laundering_rejected(self):
        self.reject(lambda m:m["priorityWorkflows"][3].update(
                    observation="SHA_PINNED"),"PRIORITY_WORKFLOW_BLOB_OR_RISK_DRIFT")

    def test_10_modify_workflow_git_blob_rejected(self):
        self.reject(lambda m:m["priorityWorkflows"][2].update(
                    gitBlobSha="f"*40),"PRIORITY_WORKFLOW_BLOB_OR_RISK_DRIFT")

    def test_11_change_scope_expansion_rejected(self):
        self.reject(lambda m:m["expectedAddedPaths"].append(
                    ".github/workflows/seven-package-companions.yml"),
                    "CHANGED_FILES_SCOPE_DRIFT")

    def test_12_unreviewed_pr_filter_claim_rejected(self):
        self.reject(lambda m:m["workflowProposal"].update(
                    prFilterPolicy="FILTERED_AND_DONE"),
                    "WORKFLOW_REMEDIATION_AUTHORITY_DRIFT")

    def test_13_exact_content_group_classifier(self):
        cases={
            "content/validation/evidence/cases/report.json":"validation/evidence",
            "content/validation/README.md":"validation/other",
            "content/drafts/cppg/lesson.ko.md":"drafts",
            "content/reviews/group/README.md":"reviews",
            "content/integrations/project/inputs.json":"integrations",
            "content/bridges/handbook-v47/index.json":"bridges",
            "content/reused/cases/proof.json":"reused",
            "content/evidence/log.txt":"evidence",
            "content/ROOT.md":"top-level-other"}
        for path,expected in cases.items():
            with self.subTest(path=path):
                self.assertEqual(gate.category(path),expected)

    def test_14_actual_prioritized_workflow_sources_observed(self):
        for item in gate.PRIORITY:
            with self.subTest(path=item["path"]):
                raw=(ROOT/item["path"]).read_bytes()
                self.assertEqual(gate.blob(raw),item["gitBlobSha"])
                observed=gate.static_risk_observation(raw,item)
                self.assertEqual(observed["declaredTimeoutMinutes"],10)
                if item["observation"]=="UNFILTERED_PR":
                    self.assertFalse(observed["pathsFiltered"])
                else:
                    self.assertEqual(observed["nonShaCheckoutV4Occurrences"],2)

    def test_15_modified_manifest_workflow_source_rejected(self):
        for item in gate.PRIORITY[:3]:
            with self.subTest(path=item["path"]):
                raw=(ROOT/item["path"]).read_bytes()
                patched=raw.replace(b"  pull_request:",b"  push:",1)
                with self.assertRaisesRegex(ValueError,"EXPECTED_PULL_REQUEST_TRIGGER_MISSING"):
                    gate.static_risk_observation(patched,item)

    def test_16_partial_content_group_diff_fails_closed(self):
        previous={}
        current={"content/drafts/course/a.md":("100644","a"*40)}
        with self.assertRaisesRegex(ValueError,"UNEXPECTED_CONTENT_DIFF_OR_GROUPS"):
            gate.compare_content(previous,current)

    def test_17_no_yaml_changes_claim_is_fixed(self):
        self.reject(lambda m:m["workflowProposal"].update(
            changeStrategy="APPLY_ALL_FIXES_NOW"),"WORKFLOW_REMEDIATION_AUTHORITY_DRIFT")


if __name__=="__main__":
    unittest.main()
