"""S11 regression: preserve two existing main workflows and 24 new workflows.

This is static source-only; no Actions execution or merge permission.
"""
from __future__ import annotations

import copy
import importlib.util
from pathlib import Path
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT/"scripts/verify_v5_s10_workflow_static.py"
spec=importlib.util.spec_from_file_location("s11_gate",SOURCE)
gate=importlib.util.module_from_spec(spec)
spec.loader.exec_module(gate)


def records(mapping):
    return b"".join((f"100644 blob {sha}\t{path}\0").encode("utf-8")
                    for path,sha in sorted(mapping.items()))


class S11OriginalPlusNewWorkflowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.manifest=gate.strict_json((ROOT/gate.S11_MANIFEST).read_bytes())
        cls.s10=gate.strict_json((ROOT/gate.MANIFEST).read_bytes())
        cls.old={r["path"]:r["gitBlobSha"] for r in gate.MAIN_BASELINE}
        cls.added={r["path"]:r["gitBlobSha"] for r in cls.s10["workflows"]}
        cls.new={**cls.old,**cls.added}

    def bad_manifest(self,mutate,expected_code):
        m=copy.deepcopy(self.manifest)
        mutate(m)
        with self.assertRaisesRegex(ValueError,expected_code):
            gate.validate_s11_contract(m)

    def test_01_s11_manifest_is_strictly_holding(self):
        gate.validate_s11_contract(self.manifest)
        self.assertEqual(self.manifest["counts"]["originalExisting"],2)
        self.assertEqual(self.manifest["counts"]["newAudited"],24)
        self.assertEqual(self.manifest["holds"]["mainMerge"],"HOLD")

    def test_02_exact_2_plus_24_tree_reconciles(self):
        result=gate.compare_workflow_tree_lineage(
            records(self.old),records(self.new),records(self.new),
            self.s10["workflows"])
        self.assertEqual(result,gate.S11_COUNTS)

    def test_03_no_false_empty_main_assumption(self):
        self.assertEqual(len(self.old),2)
        self.assertEqual(len(self.added),24)
        self.assertFalse(set(self.old)&set(self.added))

    def test_04_main_original_workflow_missing_must_fail(self):
        broken=dict(self.old)
        broken.pop(next(iter(broken)))
        with self.assertRaisesRegex(ValueError,"S11_MAIN_TWO_ORIGINAL_WORKFLOWS_DRIFT"):
            gate.compare_workflow_tree_lineage(
                records(broken),records(self.new),records(self.new),
                self.s10["workflows"])

    def test_05_main_original_workflow_blob_changed_must_fail(self):
        broken=dict(self.old)
        path=next(iter(broken))
        broken[path]="f"*40
        with self.assertRaisesRegex(ValueError,"S11_MAIN_TWO_ORIGINAL_WORKFLOWS_DRIFT"):
            gate.compare_workflow_tree_lineage(
                records(broken),records(self.new),records(self.new),
                self.s10["workflows"])

    def test_06_parent_original_workflow_removed_must_fail(self):
        broken=dict(self.new)
        broken.pop(next(iter(self.old)))
        with self.assertRaisesRegex(ValueError,"S11_PARENT_26_WORKFLOW_BLOBS_DRIFT"):
            gate.compare_workflow_tree_lineage(
                records(self.old),records(broken),records(self.new),
                self.s10["workflows"])

    def test_07_parent_24th_added_workflow_removed_must_fail(self):
        broken=dict(self.new)
        broken.pop(next(iter(self.added)))
        with self.assertRaisesRegex(ValueError,"S11_PARENT_26_WORKFLOW_BLOBS_DRIFT"):
            gate.compare_workflow_tree_lineage(
                records(self.old),records(broken),records(self.new),
                self.s10["workflows"])

    def test_08_parent_unexpected_added_workflow_rejected(self):
        broken=dict(self.new)
        broken[".github/workflows/unknown.yml"]="e"*40
        with self.assertRaisesRegex(ValueError,"S11_PARENT_26_WORKFLOW_BLOBS_DRIFT"):
            gate.compare_workflow_tree_lineage(
                records(self.old),records(broken),records(self.new),
                self.s10["workflows"])

    def test_09_current_candidate_workflow_changed_must_fail(self):
        broken=dict(self.new)
        broken[next(iter(self.added))]="0"*40
        with self.assertRaisesRegex(ValueError,"S11_CANDIDATE_WORKFLOW_BLOBS_CHANGED"):
            gate.compare_workflow_tree_lineage(
                records(self.old),records(self.new),records(broken),
                self.s10["workflows"])

    def test_10_duplicate_git_workflow_path_is_rejected(self):
        entry=records(self.old)
        with self.assertRaisesRegex(ValueError,"S11_WORKFLOW_TREE_ENTRY_INVALID"):
            gate.parse_workflow_tree(entry+entry)

    def test_11_nonblob_or_executable_workflow_is_rejected(self):
        raw=b"100755 blob "+b"a"*40+b"\t.github/workflows/bad.yml\0"
        with self.assertRaisesRegex(ValueError,"S11_WORKFLOW_TREE_ENTRY_INVALID"):
            gate.parse_workflow_tree(raw)

    def test_12_s11_parent_revision_tamper_rejected(self):
        self.bad_manifest(lambda m:m.update(parentHead193="f"*40),"S11_IDENTITY_DRIFT")

    def test_13_s10_gate_original_blob_tamper_rejected(self):
        self.bad_manifest(
            lambda m:m["originalS10Source"].update(gateGitBlob="0"*40),
            "S11_SOURCE_REF_DRIFT")

    def test_14_existent_main_workflow_gitblob_tamper_rejected(self):
        self.bad_manifest(
            lambda m:m["baselineWorkflows"][0].update(gitBlobSha="0"*40),
            "S11_ORIGINAL_WORKFLOW_BLOB_DRIFT")

    def test_15_false_windows_pass_rejected(self):
        self.bad_manifest(
            lambda m:m["evidence"].update(newWindows="PASS"),
            "S11_FALSE_TEST_CLAIM")

    def test_16_workflow_activation_rejected(self):
        self.bad_manifest(
            lambda m:m["holds"].update(workflowActivation="APPROVED"),
            "S11_APPROVAL_ESCALATION")

    def test_17_new_file_scope_widening_rejected(self):
        self.bad_manifest(
            lambda m:m["changeScope"].append(".github/workflows/enable.yml"),
            "S11_CHANGED_SCOPE_DRIFT")


if __name__=="__main__":
    unittest.main()
