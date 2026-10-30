"""V5-S15 synthetic future CI lane design and permission HOLD regressions."""
from __future__ import annotations
import copy
import importlib.util
from pathlib import Path
import unittest

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location("s15",
    ROOT/"scripts/verify_v5_s15_ci_lane_transition.py")
gate=importlib.util.module_from_spec(spec)
spec.loader.exec_module(gate)

def receipts(head="f"*40):
    return {
        "historical":{
            "identity":"HISTORICAL_ISOLATED_FIXTURE",
            "sourceHead":gate.HIST,
            "harnessOrigin":"PR185_NOT_FULL_HISTORIC_COMMIT",
            "testCases":39,
            "status":"SCOPED_PASS","exitCode":0},
        "modern":{
            "identity":"MODERN_SUCCESSOR_CURRENT_TREE",
            "candidateHead":head,"testCases":63,"exitCode":0,
            "status":"SCOPED_PASS",
            "originalLegacyValidators":"HOLD_4_ERRORS_PRESERVED"}
    }

class V5S15ContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m=gate.strict_json((ROOT/gate.MANIFEST).read_bytes())

    def tamper(self,fn,code):
        m=copy.deepcopy(self.m)
        fn(m)
        with self.assertRaisesRegex(ValueError,code):
            gate.validate_contract(m)

    def test_01_contract_preserves_nonexecuting_design(self):
        gate.validate_contract(self.m)
        self.assertEqual(self.m["gates"]["mainMerge"],"HOLD")
        self.assertEqual(self.m["gates"]["githubActionsRuns"],0)

    def test_02_reject_duplicate_manifest_keys(self):
        with self.assertRaisesRegex(ValueError,"DUPLICATE_JSON_KEY"):
            gate.strict_json(b'{"a":1,"a":2}')

    def test_03_parent_head_tamper(self):
        self.tamper(lambda x:x.update(parentHead197="0"*40),
                    "S15_PARENT_OR_AUTHORITY_DRIFT")

    def test_04_prior_s14_manifest_pin_tamper(self):
        self.tamper(lambda x:x["referenceS14"].update(manifestGitBlob="0"*40),
                    "S14_EVIDENCE_SOURCE_OR_HEAD_DRIFT")

    def test_05_unfiltered_workflow_hidden(self):
        self.tamper(lambda x:x["oldWorkflows"][0].update(
                    currentTrigger="PULL_REQUEST_FILTERED"),
                    "LEGACY_WORKFLOW_OR_TRIGGER_AUTHORITY_DRIFT")

    def test_06_historical_runner_marked_ready_without_evidence(self):
        self.tamper(lambda x:x["lanes"]["historical"].update(
                    runtimeEntry="scripts/run_historic_ci.py"),
                    "HISTORICAL_TEST_HARNESS_OR_PROVENANCE_DRIFT")

    def test_07_history_wrong_head(self):
        self.tamper(lambda x:x["lanes"]["historical"].update(
                    priorEvidenceHead=gate.MODERN),
                    "HISTORICAL_TEST_HARNESS_OR_PROVENANCE_DRIFT")

    def test_08_history_claimed_full_commit(self):
        self.tamper(lambda x:x["lanes"]["historical"].update(
                    fixtureHarnessOrigin="FULL_HISTORICAL_COMMIT"),
                    "HISTORICAL_TEST_HARNESS_OR_PROVENANCE_DRIFT")

    def test_09_modern_gate_mutated(self):
        self.tamper(lambda x:x["lanes"]["modern"].update(
                    runtimeEntryGitBlob="e"*40),
                    "MODERN_SUCCESSOR_SCOPE_OR_APPROVAL_DRIFT")

    def test_10_modern_validator_falsely_passed(self):
        self.tamper(lambda x:x["lanes"]["modern"].update(
                    historicalValidatorStatus="PASS"),
                    "MODERN_SUCCESSOR_SCOPE_OR_APPROVAL_DRIFT")

    def test_11_old_evidence_falsely_fresh(self):
        self.tamper(lambda x:x["aggregation"].update(
                    previousPS27PS30PS31NotFreshRunEvidence=False),
                    "AGGREGATE_LANE_IDENTITY_OR_CI_ESCALATION")

    def test_12_no_remote_ci_approval(self):
        self.tamper(lambda x:x["gates"].update(githubActionsRuns=1),
                    "CI_OR_RIGHTS_APPROVAL_ESCALATION")

    def test_13_no_workflow_changes(self):
        self.tamper(lambda x:x["gates"].update(workflowYamlChanges=3),
                    "CI_OR_RIGHTS_APPROVAL_ESCALATION")

    def test_14_no_main_merge_approval(self):
        self.tamper(lambda x:x["gates"].update(mainMerge="APPROVED"),
                    "CI_OR_RIGHTS_APPROVAL_ESCALATION")

    def test_15_no_undocumented_paths(self):
        self.tamper(lambda x:x["expectedAddedPaths"].append(
                    ".github/workflows/dual-lane.yml"),
                    "UNEXPECTED_ADDITIONAL_SOURCE_FILES")

class V5S15SyntheticAggregationTests(unittest.TestCase):
    def test_16_synthetic_complete_receipts_are_not_ci_pass(self):
        result=gate.simulate_proposed_aggregation(receipts(),"f"*40)
        self.assertEqual(result["status"],"DESIGN_SIMULATION_ONLY")
        self.assertEqual(result["remoteCI"],"NOT_RUN")
        self.assertEqual(result["mainMerge"],"HOLD")

    def test_17_mismatched_head_is_hold(self):
        result=gate.simulate_proposed_aggregation(receipts(),"0"*40)
        self.assertEqual(result["status"],"HOLD")

    def test_18_missing_lanes_fail_closed(self):
        with self.assertRaisesRegex(ValueError,"MISSING_LANE"):
            gate.simulate_proposed_aggregation({"historical":receipts()["historical"]},"f"*40)

    def test_19_historical_fixture_identity_must_not_be_overstated(self):
        r=receipts()
        r["historical"]["harnessOrigin"]="FULL_HISTORICAL_COMMIT"
        self.assertEqual(gate.simulate_proposed_aggregation(r,"f"*40)["status"],"HOLD")

    def test_20_preserved_modern_legacy_error_status_is_required(self):
        r=receipts()
        r["modern"]["originalLegacyValidators"]="PASS"
        self.assertEqual(gate.simulate_proposed_aggregation(r,"f"*40)["status"],"HOLD")

    def test_21_nonzero_exit_is_hold(self):
        r=receipts()
        r["modern"]["exitCode"]=1
        self.assertEqual(gate.simulate_proposed_aggregation(r,"f"*40)["status"],"HOLD")

if __name__=="__main__":
    unittest.main()
