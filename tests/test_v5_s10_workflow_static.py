"""V5-S10 negative static risk audit regressions. No Actions execution."""
from __future__ import annotations
import copy
import importlib.util
from pathlib import Path
import unittest

ROOT=Path(__file__).resolve().parents[1]
SPEC=importlib.util.spec_from_file_location("s10_audit",
    ROOT/"scripts/verify_v5_s10_workflow_static.py")
audit=importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(audit)

class S10ManifestAndSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.manifest=audit.strict_json((ROOT/audit.MANIFEST).read_bytes())

    def reject(self,mutation,code):
        item=copy.deepcopy(self.manifest)
        mutation(item)
        with self.assertRaisesRegex(ValueError,code):
            audit.validate_contract(item)

    def test_01_original_contract_requires_hold(self):
        audit.validate_contract(self.manifest)
        self.assertEqual(len(self.manifest["workflows"]),24)
        self.assertEqual(self.manifest["limits"]["mainMerge"],"HOLD")

    def test_02_duplicate_json_key_rejected(self):
        with self.assertRaisesRegex(ValueError,"DUPLICATE_JSON_KEY"):
            audit.strict_json(b'{"x":1,"x":2}')

    def test_03_source_parent_tamper_rejected(self):
        self.reject(lambda m:m.update(baseHead192="0"*40),
                    "CONTRACT_IDENTITY_OR_PARENT_DRIFT")

    def test_04_remove_one_workflow_rejected(self):
        self.reject(lambda m:m["workflows"].pop(),"WORKFLOW_COUNT_DRIFT")

    def test_05_workflow_source_blob_change_rejected(self):
        self.reject(lambda m:m["workflows"][0].update(gitBlobSha="x"*40),
                    "WORKFLOW_ROW_INVALID")

    def test_06_unfiltered_pr_scope_hidden_rejected(self):
        self.reject(lambda m:m["specificFlags"].update(broadPRTriggerPaths=[]),
                    "TRIGGER_OR_UNPINNED_ACTION_HIDDEN")

    def test_07_underreported_workflow_job_count_rejected(self):
        self.reject(lambda m:m["expectedTotals"].update(hostedJobs=1),
                    "COUNTS_OR_RISK_UNDERREPORT")

    def test_08_manual_dispatch_hidden_rejected(self):
        self.reject(lambda m:m["workflows"][0].update(manualDispatch=False),
                    "WORKFLOW_ROW_COUNTS_DRIFT")

    def test_09_unpinned_action_hidden_rejected(self):
        self.reject(lambda m:m["workflows"][0].update(nonSHAActionRefs=0),
                    "WORKFLOW_ROW_COUNTS_DRIFT")

    def test_10_false_read_only_approval_rejected(self):
        self.reject(lambda m:m["limits"].update(mainMerge="READY"),
                    "CI_OR_APPROVAL_ESCALATION")

    def test_11_false_actions_execution_claim_rejected(self):
        self.reject(lambda m:m["limits"].update(workflowRuntimeBehavior="PASS"),
                    "CI_OR_APPROVAL_ESCALATION")

    def test_12_false_rights_approval_rejected(self):
        self.reject(lambda m:m["limits"].update(rightsStatus="APPROVED"),
                    "CI_OR_APPROVAL_ESCALATION")

    def test_13_added_code_outside_scoped_delta_rejected(self):
        self.reject(lambda m:m["expectedChangedPaths"].append(".github/workflows/enable.yml"),
                    "NEW_SOURCE_SCOPE_WIDENED")

    def test_14_duplicate_workflow_path_rejected(self):
        self.reject(lambda m:m["workflows"][1].update(path=self.manifest["workflows"][0]["path"]),
                    "WORKFLOW_PATH_SCOPE_DRIFT")

    def test_15_lexical_parse_rejects_unreviewed_pull_request_target(self):
        raw=b"""name: synthetic
on:
  pull_request:
  pull_request_target:
permissions:
  contents: read
jobs:
  read:
    runs-on: ubuntu-24.04
    timeout-minutes: 5
    steps:
      - uses: actions/checkout@d23441a48e516b6c34aea4fa41551a30e30af803
"""
        with self.assertRaisesRegex(ValueError,"UNREVIEWED_EVENT_TRIGGER"):
            audit.parse_workflow(raw)

    def test_16_lexical_parse_rejects_write_permission(self):
        raw=b"""on:
  pull_request:
permissions:
  contents: write
jobs:
  read:
    runs-on: ubuntu-latest
    timeout-minutes: 5
    steps:
      - uses: actions/checkout@d23441a48e516b6c34aea4fa41551a30e30af803
"""
        with self.assertRaisesRegex(ValueError,"EXPLICIT_TOKEN_PERMISSION_SCOPE_CHANGED"):
            audit.parse_workflow(raw)

    def test_17_lexical_parse_rejects_secret_ref(self):
        raw=b"""on:
  pull_request:
permissions:
  contents: read
jobs:
  read:
    runs-on: ubuntu-latest
    timeout-minutes: 5
    steps:
      - uses: actions/checkout@d23441a48e516b6c34aea4fa41551a30e30af803
      - run: echo '\x24{{ secrets.TEST_SECRET }}'
"""
        with self.assertRaisesRegex(ValueError,"EXPLICIT_SECRET_USE_NOT_REVIEWED"):
            audit.parse_workflow(raw)

    def test_18_synthetic_safe_manifest_has_scoped_read_permissions(self):
        raw=b"""name: test
on:
  pull_request:
    paths:
      - 'tests/**'
permissions:
  contents: read
jobs:
  scoped:
    runs-on: ubuntu-24.04
    timeout-minutes: 10
    steps:
      - uses: actions/checkout@d23441a48e516b6c34aea4fa41551a30e30af803
"""
        observed=audit.parse_workflow(raw)
        self.assertEqual(observed["nonSHAActionRefs"],0)
        self.assertTrue(observed["pathsFiltered"])
        self.assertEqual(observed["jobCount"],1)

if __name__=="__main__":
    unittest.main()
