"""V5-S2 manifest and scope negative regressions; no source approval or writes."""
from __future__ import annotations

import copy
from pathlib import Path
import importlib.util
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/verify_v5_s2_review_serialization.py"
spec = importlib.util.spec_from_file_location("s2_gate", SCRIPT)
gate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gate)

class S2SourceContractTests(unittest.TestCase):
    def setUp(self):
        self.obj = gate.strict_json((ROOT / gate.MANIFEST).read_bytes())

    def fail_mutation(self, fn, code):
        altered = copy.deepcopy(self.obj)
        fn(altered)
        with self.assertRaisesRegex(ValueError, code):
            gate.check_manifest(altered)

    def test_manifest_is_proposed_with_three_exact_sources(self):
        gate.check_manifest(self.obj)
        self.assertEqual(len(self.obj["carried"]), 3)
        self.assertEqual(self.obj["authority"]["rights"], "UNKNOWN")

    def test_root_duplicate_json_key_rejected(self):
        with self.assertRaisesRegex(ValueError, "DUPLICATE_JSON_KEY"):
            gate.strict_json(b'{"a":1,"a":2}')

    def test_source_head_tamper_rejected(self):
        self.fail_mutation(lambda x: x.update(sourceHead170="0" * 40),
                           "MANIFEST_IDENTITY_ESCALATION")

    def test_unapproved_source_carry_rejected(self):
        self.fail_mutation(lambda x: x["carried"].append(
            {"path":"scripts/unapproved.py","parentBlob":"0"*40,"sourceBlob":"f"*40}),
                           "SOURCE_CARRY_SCOPE_OR_BLOB_DRIFT")

    def test_source_blob_tamper_rejected(self):
        self.fail_mutation(lambda x: x["carried"][0].update(sourceBlob="0"*40),
                           "SOURCE_CARRY_SCOPE_OR_BLOB_DRIFT")

    def test_historical_selection_mutation_claim_rejected(self):
        self.fail_mutation(lambda x: x["unchanged"].update(reviewArtifactsModified=True),
                           "PRESERVED_CONTRACT_ESCALATION")

    def test_v2_v3_contract_carry_rejected(self):
        self.fail_mutation(lambda x: x["unchanged"].update(v2v3ContractsCarried=True),
                           "PRESERVED_CONTRACT_ESCALATION")

    def test_false_success_claim_rejected(self):
        self.fail_mutation(lambda x: x["evidence"].update(candidateWindows="PASS"),
                           "FALSE_TEST_EVIDENCE_CLAIM")

    def test_rights_promotion_rejected(self):
        self.fail_mutation(lambda x: x["authority"].update(rights="APPROVED"),
                           "AUTHORITY_ESCALATION")

    def test_source_path_scope_widening_rejected(self):
        self.fail_mutation(lambda x: x["expectedChangedPaths"].append("content/forged.json"),
                           "CHANGED_FILE_SCOPE_DRIFT")

if __name__ == "__main__":
    unittest.main()
