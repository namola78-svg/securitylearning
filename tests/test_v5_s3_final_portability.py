"""V5-S3 negative provenance checks; not product acceptance or publication."""
from __future__ import annotations

import copy
import importlib.util
import json
from pathlib import Path
import unittest

ROOT=Path(__file__).resolve().parents[1]
VERIFIER=ROOT/"scripts/verify_v5_s3_final_portability.py"
spec=importlib.util.spec_from_file_location("s3_final_portability",VERIFIER)
gate=importlib.util.module_from_spec(spec)
spec.loader.exec_module(gate)

class S3PortabilityContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.original=gate.strict_json((ROOT/gate.MANIFEST).read_bytes())

    def mutated(self,change,reason):
        doc=copy.deepcopy(self.original)
        change(doc)
        with self.assertRaisesRegex(ValueError,reason):
            gate.validate_manifest(doc)

    def test_original_manifest_is_only_scoped_candidate(self):
        gate.validate_manifest(self.original)
        self.assertEqual(len(self.original["carried"]),5)
        self.assertEqual(len(self.original["cumulativeSourceBlobs"]),9)
        self.assertFalse(self.original["preservation"]["publishable"])

    def test_contract_parent_tamper_rejected(self):
        self.mutated(lambda x:x.update(parentHead181="0"*40),"MANIFEST_IDENTITY_DRIFT")

    def test_source_blob_tamper_rejected(self):
        self.mutated(lambda x:x["carried"][0].update(sourceGitBlobSha="0"*40),
                     "CARRIED_SOURCE_SCOPE_OR_BLOB_DRIFT")

    def test_eight_other_sources_cannot_be_underreported(self):
        self.mutated(lambda x:x["cumulativeSourceBlobs"].pop(),
                     "CUMULATIVE_SOURCE_OR_BLOB_DRIFT")

    def test_historical_contract_pin_tamper_rejected(self):
        self.mutated(lambda x:x["priorContracts"][0].update(gitBlobSha="0"*40),
                     "HISTORICAL_CONTRACT_DRIFT")

    def test_silent_extra_source_rejected(self):
        self.mutated(lambda x:x["carried"].append(
            {"path":"scripts/forged.py","parentGitBlobSha":"0"*40,
             "sourceGitBlobSha":"f"*40,"changedLines":2}),
                     "CARRIED_SOURCE_SCOPE_OR_BLOB_DRIFT")

    def test_authority_promotion_rejected(self):
        self.mutated(lambda x:x["preservation"].update(publishable=True),
                     "PRESERVATION_OR_AUTHORITY_ESCALATION")

    def test_false_windows_pass_claim_rejected(self):
        self.mutated(lambda x:x["execution"].update(newHeadWindows="PASS"),
                     "UNSUPPORTED_EXECUTION_CLAIM")

    def test_unknown_path_scope_rejected(self):
        self.mutated(lambda x:x["expectedChangedPaths"].append("content/forged.json"),
                     "EXPECTED_DIFF_DRIFT")

    def test_changed_line_contract_rejects_wrong_expected_count(self):
        self.mutated(lambda x:x["carried"][0].update(changedLines=3),
                     "CARRIED_SOURCE_SCOPE_OR_BLOB_DRIFT")

    def test_duplicate_json_keys_rejected(self):
        with self.assertRaisesRegex(ValueError,"DUPLICATE_JSON_KEY"):
            gate.strict_json(b'{"version":5,"version":3}')

    def test_traversal_and_windows_paths_rejected(self):
        for value in ("../a","a/../b","a\\b","C:/x","a//b","/tmp","a/./b"):
            with self.subTest(value=value),self.assertRaisesRegex(ValueError,"UNSAFE_PATH"):
                gate.safe_path(value)

    def test_line_delta_counts_replacements_without_leaking_content(self):
        self.assertEqual(gate.changed_line_count(b"A\nB\n",b"A\nC\n"),(1,1))
        self.assertEqual(gate.changed_line_count(b"A\nB\n",b"A\nB\n"),(0,0))

    def test_index_duplicate_path_rejected(self):
        modules=[]
        for i in range(17):
            files={role:{"path":f"drafts/c{i:02d}/{role}.txt","blobSha":"a"*40}
                   for role in ("lesson","practice","answers","metadata")}
            modules.append({"files":files})
        self.assertEqual(len(gate.index_paths(json.dumps({"modules":modules}).encode())),68)
        modules[1]["files"]["lesson"]["path"]=modules[0]["files"]["lesson"]["path"]
        with self.assertRaisesRegex(ValueError,"DUPLICATE_INDEX_PATH"):
            gate.index_paths(json.dumps({"modules":modules}).encode())

if __name__=="__main__":
    unittest.main()
