"""Negative contract tests for the single-source V5-S1 successor."""
import copy
import importlib.util
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "scripts/verify_v5_s1_input_stability.py"
spec = importlib.util.spec_from_file_location("v5_s1_contract", SOURCE)
gate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gate)

class V5S1ManifestTests(unittest.TestCase):
    def setUp(self):
        self.original=gate.strict_json((ROOT/gate.MANIFEST).read_bytes())

    def mutate(self, fn, code):
        m=copy.deepcopy(self.original)
        fn(m)
        with self.assertRaisesRegex(ValueError,code):
            gate.validate_contract(m)

    def test_unchanged_manifest_is_scoped_not_approved(self):
        gate.validate_contract(self.original)
        self.assertEqual(self.original["changeScope"]["carriedSourceFiles"],1)
        self.assertFalse(self.original["authority"]["publishable"])

    def test_parent_sha_tamper_rejected(self):
        self.mutate(lambda m:m.update(parentHead179="0"*40),"CONTRACT_IDENTITY_ESCALATION")

    def test_source_blob_tamper_rejected(self):
        self.mutate(lambda m:m["carry"].update(sourceGitBlobSha="0"*40),"SOURCE_CARRY_PROVENANCE_DRIFT")

    def test_unauthorized_second_source_rejected(self):
        self.mutate(lambda m:m["changeScope"].update(carriedSourceFiles=2),
                    "UNEXPECTED_IMPLEMENTATION_SCOPE")

    def test_v2_v3_copy_claim_rejected(self):
        self.mutate(lambda m:m["changeScope"].update(referenceOnlyContractsCarried=1),
                    "UNEXPECTED_IMPLEMENTATION_SCOPE")

    def test_authority_approval_rejected(self):
        self.mutate(lambda m:m["authority"].update(publishable=True),"AUTHORITY_ESCALATION")

    def test_historical_baseline_claim_rejected(self):
        self.mutate(lambda m:m["preserved"].update(content68="PASS"),
                    "HISTORICAL_CLAIM_PROMOTION")

    def test_unverified_windows_pass_claim_rejected(self):
        self.mutate(lambda m:m["testing"].update(newHeadWindows="PASS"),
                    "TEST_EVIDENCE_LAUNDERING")

    def test_unexpected_extra_field_rejected(self):
        self.mutate(lambda m:m.update(approval="GRANTED"),"UNEXPECTED_CONTRACT_KEYS")

    def test_duplicate_json_keys_rejected(self):
        with self.assertRaisesRegex(ValueError,"DUPLICATE_JSON_KEY"):
            gate.strict_json(b'{"status":"HOLD","status":"PASS"}')

    def test_nonfinite_json_rejected(self):
        with self.assertRaises(ValueError):
            gate.strict_json(b'{"value":NaN}')

    def test_wrong_new_head_diff_scope_rejected(self):
        self.mutate(lambda m:m["changeScope"].update(expectedChangedPaths=["scripts/editorial_input_stability.py"]),
                    "UNEXPECTED_IMPLEMENTATION_SCOPE")

if __name__=="__main__":
    unittest.main()
