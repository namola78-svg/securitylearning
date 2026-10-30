"""V5-S9 full main tree audit contract: explicit release HOLD and regressions."""
from __future__ import annotations
import copy
import importlib.util
from pathlib import Path
import unittest

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location("v5_s9",
    ROOT/"scripts/verify_v5_s9_main_tree_diff.py")
gate=importlib.util.module_from_spec(spec)
spec.loader.exec_module(gate)

class V5S9TreeAuditContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m=gate.load((ROOT/gate.MANIFEST).read_bytes())

    def invalid(self,fn,reason):
        m=copy.deepcopy(self.m)
        fn(m)
        with self.assertRaisesRegex(ValueError,reason):
            gate.check_contract(m)

    def test_01_baseline_is_full_inventory_not_approval(self):
        gate.check_contract(self.m)
        self.assertEqual(self.m["fullDiff"]["total"],1223)
        self.assertEqual(self.m["mainReleaseGates"]["mainMerge"],"HOLD")

    def test_02_duplicate_json_root_keys_rejected(self):
        with self.assertRaisesRegex(ValueError,"DUPLICATE_JSON_KEY"):
            gate.load(b'{"x":1,"x":2}')

    def test_03_main_head_tamper_rejected(self):
        self.invalid(lambda x:x.update(mainSnapshot="0"*40),"SOURCE_IDENTITY_ESCALATION")

    def test_04_parent_head_tamper_rejected(self):
        self.invalid(lambda x:x.update(parentAudit191="f"*40),"SOURCE_IDENTITY_ESCALATION")

    def test_05_tree_count_tamper_rejected(self):
        self.invalid(lambda x:x["expectedTreeObjectCounts"].update(candidateBlobs=1421),
                     "TREE_COUNT_DRIFT")

    def test_06_1223_total_tamper_rejected(self):
        self.invalid(lambda x:x["fullDiff"].update(total=300),"FULL_DIFF_SCOPE_ESCALATION")

    def test_07_content_scope_underreport_rejected(self):
        self.invalid(lambda x:x["fullDiff"]["categories"].update(content=0),
                     "FULL_DIFF_SCOPE_ESCALATION")

    def test_08_24_workflow_scope_underreport_rejected(self):
        self.invalid(lambda x:x["fullDiff"]["categories"].update(**{".github":0}),
                     "FULL_DIFF_SCOPE_ESCALATION")

    def test_09_drop_workflow_path_rejected(self):
        self.invalid(lambda x:x["workflowsAdded"].pop(),"WORKFLOW_LIST_OR_COUNT_DRIFT")

    def test_10_add_unknown_workflow_rejected(self):
        self.invalid(lambda x:x["workflowsAdded"].append(".github/workflows/unknown.yml"),
                     "WORKFLOW_LIST_OR_COUNT_DRIFT")

    def test_11_modified_package_lock_git_blob_tamper_rejected(self):
        self.invalid(lambda x:x["modifiedExisting"][1].update(currentGitBlob="0"*40),
                     "EXISTING_FILE_BLOB_DRIFT")

    def test_12_web_new_file_tamper_rejected(self):
        self.invalid(lambda x:x["webNew"].append("web/malicious.js"),
                     "WEB_NEW_FILES_DRIFT")

    def test_13_false_rights_approval_rejected(self):
        self.invalid(lambda x:x["mainReleaseGates"].update(rightsStatus="APPROVED"),
                     "MERGE_OR_RIGHTS_APPROVAL_ESCALATION")

    def test_14_false_merge_authorization_rejected(self):
        self.invalid(lambda x:x["mainReleaseGates"].update(mainMerge="READY"),
                     "MERGE_OR_RIGHTS_APPROVAL_ESCALATION")

    def test_15_false_actions_success_rejected(self):
        self.invalid(lambda x:x["mainReleaseGates"].update(remoteCI="PASS"),
                     "MERGE_OR_RIGHTS_APPROVAL_ESCALATION")

    def test_16_extra_changed_path_rejected(self):
        self.invalid(lambda x:x["expectedAddedPaths"].append("content/source.json"),
                     "ADDED_PATH_ALLOWLIST_DRIFT")

    def test_17_diff_uses_blob_hash_and_mode_not_filename_alone(self):
        a={"web/a":{"mode":"not-used"}} # overwritten by exact Git-like tuples
        old={"content/x":("100644","a"*40),"tests/t":("100644","b"*40)}
        new={"content/x":("100644","a"*40),"tests/t":("100755","b"*40),
             "ontology/p":("100644","c"*40)}
        changes=gate.classify(old,new)
        self.assertEqual([(x["path"],x["status"]) for x in changes],
                         [("ontology/p","added"),("tests/t","modified")])
        self.assertEqual(gate.count(changes)["total"],2)

if __name__=="__main__":
    unittest.main()
