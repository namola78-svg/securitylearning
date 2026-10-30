"""Strict V5-S6 source contract and modern integrated metadata regression checks.

Legacy Seven/Six historic-source validation remains separate and unchanged.
"""
from __future__ import annotations

import copy
import importlib.util
from pathlib import Path
import unittest

ROOT=Path(__file__).resolve().parents[1]
SPEC=importlib.util.spec_from_file_location("v5_s6",
    ROOT/"scripts/verify_v5_s6_successor_integrations.py")
gate=importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(gate)

class S6SourceContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m=gate.history.strict_json((ROOT/gate.MANIFEST).read_bytes())

    def corrupt(self,modify,error):
        obj=copy.deepcopy(self.m)
        modify(obj)
        with self.assertRaisesRegex(ValueError,error):
            gate.check_contract(obj)

    def test_01_manifest_scoped_modern_only(self):
        gate.check_contract(self.m)
        self.assertEqual(len(self.m["scopes"]),2)
        self.assertFalse(self.m["limits"]["fullSemanticApproval"])

    def test_02_parent_source_revision_rejected(self):
        self.corrupt(lambda d:d.update(parentHead185="0"*40),
                     "CONTRACT_AUTHORITY_OR_SOURCE_ESCALATION")

    def test_03_false_historical_pass_record_rejected(self):
        self.corrupt(lambda d:d["historicalEvidence"].update(sevenFixtureTests=19),
                     "HISTORICAL_EVIDENCE_INFLATED")

    def test_04_legacy_modern_tree_pass_rejected(self):
        self.corrupt(lambda d:d["limits"].update(legacyModernTreeValidators="PASS"),
                     "APPROVAL_OR_TEST_INFLATION")

    def test_05_canonical_approval_rejected(self):
        self.corrupt(lambda d:d["limits"].update(canonicalAuthority="APPROVED"),
                     "APPROVAL_OR_TEST_INFLATION")

    def test_06_publishable_rejected(self):
        self.corrupt(lambda d:d["limits"].update(publishable=True),
                     "APPROVAL_OR_TEST_INFLATION")

    def test_07_modern_unrun_claim_rejected(self):
        self.corrupt(lambda d:d["limits"].update(modernWindows="PASS"),
                     "APPROVAL_OR_TEST_INFLATION")

    def test_08_s3_pin_rejected(self):
        self.corrupt(lambda d:d["priorContracts"][0].update(blob="f"*40),
                     "PRIOR_CONTRACT_DRIFT")

    def test_09_s4_pin_rejected(self):
        self.corrupt(lambda d:d["priorContracts"][1].update(blob="f"*40),
                     "PRIOR_CONTRACT_DRIFT")

    def test_10_six_manifest_count_escalation_rejected(self):
        self.corrupt(lambda d:d["scopes"][1].update(v5Successor=9),
                     "LEGACY_SOURCE_SCOPE_DRIFT")

    def test_11_extra_source_file_rejected(self):
        self.corrupt(lambda d:d["expectedChangedPaths"].append("content/x"),
                     "CANDIDATE_CHANGED_PATH_DRIFT")

    def test_12_hidden_extra_field_rejected(self):
        self.corrupt(lambda d:d.update(approved=True),
                     "CONTRACT_UNEXPECTED_FIELDS")

    def test_13_historical_repin_rejected(self):
        self.corrupt(lambda d:d["limits"].update(sourcePinsRewritten=True),
                     "APPROVAL_OR_TEST_INFLATION")

    def test_14_disable_legacy_guard_rejected(self):
        self.corrupt(lambda d:d["limits"].update(legacyValidatorsModified=True),
                     "APPROVAL_OR_TEST_INFLATION")

class S6RealModernEvaluationTests(unittest.TestCase):
    def test_15_current_six_generated_outputs_match(self):
        result=gate.validate_published_draft(ROOT,"six-package-sql",gate.six)
        self.assertEqual(result["status"],"PASS_SCOPED_MODERN_READ_ONLY_INDEX_SCHEMA_MARKDOWN_LINKS")
        self.assertFalse(result["publishable"])

    def test_16_current_seven_generated_outputs_match(self):
        result=gate.validate_published_draft(ROOT,"seven-package",gate.seven)
        self.assertEqual(result["status"],"PASS_SCOPED_MODERN_READ_ONLY_INDEX_SCHEMA_MARKDOWN_LINKS")
        self.assertFalse(result["publishable"])

if __name__=="__main__":
    unittest.main()
