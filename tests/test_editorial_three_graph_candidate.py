"""Fail-closed structural regression tests for the read-only scoped audit.

The fixtures are synthetic and intentionally do not stand in for the pinned
#141/#145 three-graph execution. No production, rights or canonical writes.
"""
from __future__ import annotations

import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import audit_editorial_three_graph_candidate as audit


class EditorialAuditFixtureTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.paths = []
        self.packages = []
        local = sorted(audit.C02_LOCAL)
        for k in range(8):
            count = 37 if k == 7 else 38
            nodes = []
            for i in range(count):
                local_id = local[i - 24] if k == 7 and i >= 24 else None
                uid = local_id or f"editorial:fixture:{k}:{i}"
                node = {"id": uid, "kind": "explanation" if local_id else "concept",
                        "canonicalId": None, "reviewState": "PROPOSED",
                        "publishable": False}
                if local_id:
                    node["sourceAssetId"] = uid
                nodes.append(node)
            edges = []
            for j in range(113 if k == 7 else 114):
                edges.append({
                    "source": nodes[j // count]["id"],
                    "predicate": "usesConcept",
                    "target": nodes[j % count]["id"],
                    "state": "PROPOSED",
                    "canonicalRelationId": None,
                    "officialMapping": False,
                })
            rel = (audit.C02_PATH if k == 7
                   else f"content/drafts/synthetic-{k}/learning-package.json")
            programme = f"programme:{min(k, 6)}"
            document = {
                "packageId": f"package:{k}", "programme": {"id": programme},
                "entities": nodes, "relations": edges,
                "canonicalWrites": 0, "learnerEvidenceWrites": 0,
                "publicationDecision": "HOLD", "publishable": False,
            }
            path = self.root / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(document), encoding="utf-8")
            self.paths.append(rel)
            self.packages.append(document)
        index = self.root / audit.EIGHT_INDEX
        index.parent.mkdir(parents=True, exist_ok=True)
        index.write_text(json.dumps({
            "independentPackages": 8,
            "packages": [
                {"path": rel, "packageId": pkg["packageId"],
                 "programmeId": pkg["programme"]["id"]}
                for rel, pkg in zip(self.paths, self.packages)
            ],
        }), encoding="utf-8")
        subprocess.run(["git", "init", "-q", str(self.root)], check=True)
        subprocess.run(["git", "-C", str(self.root), "add", "content"], check=True)

    def change(self, index, change):
        target = self.root / self.paths[index]
        value = copy.deepcopy(self.packages[index])
        change(value)
        target.write_text(json.dumps(value), encoding="utf-8")

    def test_eight_package_valid_scope_and_thirteen_local_ids(self):
        result = audit.audit_ids(self.root)
        self.assertEqual(result["status"], "PASS_SCOPED")
        self.assertEqual(result["eightPackageCounts"],
                         {"entities": 303, "relations": 911,
                          "programmes": 7, "uniqueIds": 303})
        self.assertEqual(result["c02SourceLocalExplanationIds"],
                         sorted(audit.C02_LOCAL))

    def test_primary_duplicate_across_packages_rejected(self):
        self.change(1, lambda p: p["entities"][0].update(
            id=self.packages[0]["entities"][0]["id"]))
        with self.assertRaisesRegex(ValueError, "DUPLICATE_PRIMARY_ID"):
            audit.audit_ids(self.root)

    def test_local_id_outside_c02_rejected(self):
        self.change(0, lambda p: p["entities"][0].update(
            id="Q1-EXPLANATION", kind="explanation",
            sourceAssetId="Q1-EXPLANATION"))
        with self.assertRaisesRegex(ValueError, "UNKNOWN_SOURCE_LOCAL_ID"):
            audit.audit_ids(self.root)

    def test_c02_unknown_local_explanation_rejected(self):
        self.change(7, lambda p: p["entities"][-1].update(
            id="Q12-EXPLANATION", sourceAssetId="Q12-EXPLANATION"))
        with self.assertRaisesRegex(ValueError, "UNKNOWN_SOURCE_LOCAL_ID"):
            audit.audit_ids(self.root)

    def test_c02_explanation_kind_or_source_id_cannot_change(self):
        for mutation in (
            {"kind": "concept"},
            {"sourceAssetId": "invented"},
        ):
            self.change(7, lambda p: p["entities"][-1].update(mutation))
            with self.assertRaisesRegex(ValueError, "UNKNOWN_SOURCE_LOCAL_ID"):
                audit.audit_ids(self.root)

    def test_missing_original_local_id_set_rejected(self):
        def replace_id(package):
            old = package["entities"][-1]["id"]
            new = "editorial:invented:replacement"
            package["entities"][-1]["id"] = new
            for relation in package["relations"]:
                if relation["source"] == old:
                    relation["source"] = new
                if relation["target"] == old:
                    relation["target"] = new
        self.change(7, replace_id)
        with self.assertRaisesRegex(ValueError, "C02_LOCAL_EXPLANATIONS_DRIFT"):
            audit.audit_ids(self.root)

    def test_other_entity_container_is_candidate_not_auto_approval(self):
        path = self.root / "content/drafts/other-container.json"
        path.write_text(json.dumps({
            "entities": [{"id": self.packages[0]["entities"][0]["id"],
                          "kind": "concept"}]
        }), encoding="utf-8")
        subprocess.run(["git", "-C", str(self.root), "add",
                        "content/drafts/other-container.json"], check=True)
        result = audit.audit_ids(self.root)
        self.assertEqual(result["reuseCandidateCount"], 1)
        self.assertEqual(result["reuseCandidates"][0]["classification"],
                         "REUSE_CANDIDATE_NOT_AUTO_COLLISION")
        self.assertTrue(result["reuseCandidates"][0]["withinEightPackages"])

    def test_duplicate_json_key_is_rejected(self):
        path = self.root / self.paths[7]
        path.write_text('{"entities":[], "entities":[]}', encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "DUPLICATE_JSON_KEY"):
            audit.audit_ids(self.root)

    def test_non_authoritative_explanation_id_exact_contract(self):
        self.assertEqual(len(audit.C02_LOCAL), 13)
        self.assertFalse(audit.valid_local_id(
            "content/drafts/other/learning-package.json",
            {"id": "Q1-EXPLANATION", "kind": "explanation",
             "sourceAssetId": "Q1-EXPLANATION"}))
        self.assertTrue(audit.valid_local_id(
            audit.C02_PATH,
            {"id": "EX2-EXPLANATION", "kind": "explanation",
             "sourceAssetId": "EX2-EXPLANATION"}))


if __name__ == "__main__":
    unittest.main()
