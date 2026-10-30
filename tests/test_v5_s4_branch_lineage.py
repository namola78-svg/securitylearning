"""V5-S4 fail-closed lineage manifest and classifier regressions (no approval)."""
from __future__ import annotations

import copy
import importlib.util
import json
from pathlib import Path
import unittest

ROOT=Path(__file__).resolve().parents[1]
SPEC=importlib.util.spec_from_file_location("v5_s4_gate",
     ROOT/"scripts/verify_v5_s4_branch_lineage.py")
gate=importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(gate)

class V5S4LineageContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.manifest=gate.strict_json((ROOT/gate.MANIFEST).read_bytes())

    def invalid(self,action,reason):
        changed=copy.deepcopy(self.manifest)
        action(changed)
        with self.assertRaisesRegex(ValueError,reason):
            gate.check_manifest(changed)

    def test_01_manifest_is_scoped_hold(self):
        gate.check_manifest(self.manifest)
        self.assertFalse(self.manifest["safeguards"]["fullLegacyGatePass"])
        self.assertEqual(len(self.manifest["nonV5Lineage"]),3)

    def test_02_parent_head_tamper_rejected(self):
        self.invalid(lambda x:x.update(parentHead182="f"*40),"MANIFEST_IDENTITY_DRIFT")

    def test_03_non_v5_blob_tamper_rejected(self):
        self.invalid(lambda x:x["nonV5Lineage"][0].update(currentBlob="a"*40),
                     "NON_V5_LINEAGE_DRIFT")

    def test_04_commit_tamper_rejected(self):
        self.invalid(lambda x:x["nonV5Lineage"][2].update(introducingCommit="a"*40),
                     "NON_V5_LINEAGE_DRIFT")

    def test_05_s3_blob_tamper_rejected(self):
        self.invalid(lambda x:x["s3Contract"].update(blob="a"*40),
                     "S3_PIN_DRIFT")

    def test_06_legacy_tally_tamper_rejected(self):
        self.invalid(lambda x:x["manifestExpectations"][1].update(branchLineage=0),
                     "LEGACY_SUMMARY_DRIFT")

    def test_07_history_repin_claim_rejected(self):
        self.invalid(lambda x:x["safeguards"].update(legacyManifestsRepinned=True),
                     "SAFETY_ESCALATION")

    def test_08_legacy_gate_false_success_rejected(self):
        self.invalid(lambda x:x["safeguards"].update(fullLegacyGatePass=True),
                     "SAFETY_ESCALATION")

    def test_09_publication_escalation_rejected(self):
        self.invalid(lambda x:x["safeguards"].update(publishable=True),
                     "SAFETY_ESCALATION")

    def test_10_extra_file_outside_scope_rejected(self):
        self.invalid(lambda x:x["expectedChangedPaths"].append("content/forged.json"),
                     "FILE_SCOPE_DRIFT")

    def test_11_duplicate_manifest_json_rejected(self):
        with self.assertRaisesRegex(ValueError,"DUPLICATE_JSON_KEY"):
            gate.strict_json(b'{"x":1,"x":2}')

    def test_12_unsafe_relative_paths_rejected(self):
        for bad in ("/etc/passwd","../secret","a//b","a/./b","a\\b","C:/a","a\x00b"):
            with self.subTest(bad=bad),self.assertRaisesRegex(ValueError,"UNSAFE_PATH"):
                gate.safe_path(bad)

    def test_13_classification_requires_explicit_lineage(self):
        from tempfile import TemporaryDirectory
        with TemporaryDirectory() as folder:
            root=Path(folder)
            path="tests/a.py"
            original=b"old\n"
            newer=b"new\n"
            (root/"tests").mkdir()
            (root/path).write_bytes(newer)
            old=gate.blob_bytes(original)
            new=gate.blob_bytes(newer)
            row={"path":path,"gitBlobSha":old,"sha256":__import__("hashlib").sha256(original).hexdigest(),
                 "mode":"100644","type":"blob"}
            modern={path:{"blob":new,"kind":"blob","mode":"100644"}}
            counts,unknown,_=gate.historical_counts([row],modern,{}, {},root)
            self.assertEqual((counts["unclassified"],unknown),(1,[path]))
            counts,unknown,_=gate.historical_counts([row],modern,{}, {path:new},root)
            self.assertEqual((counts["branchLineage"],unknown),(1,[]))

    def test_14_original_history_byte_unmodified_is_exact(self):
        from tempfile import TemporaryDirectory
        with TemporaryDirectory() as folder:
            root=Path(folder)
            path="content/item.txt"
            original=b"record\n"
            (root/"content").mkdir()
            (root/path).write_bytes(original)
            old=gate.blob_bytes(original)
            row={"path":path,"gitBlobSha":old,"sha256":__import__("hashlib").sha256(original).hexdigest(),
                 "mode":"100644","type":"blob"}
            modern={path:{"blob":old,"kind":"blob","mode":"100644"}}
            counts,unknown,_=gate.historical_counts([row],modern,{}, {},root)
            self.assertEqual((counts["historical"],unknown),(1,[]))

if __name__=="__main__":
    unittest.main()
