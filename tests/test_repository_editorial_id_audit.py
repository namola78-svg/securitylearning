"""Read-only repository inventory/identity regression fixtures."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import repository_editorial_id_audit as audit

P = "content/drafts/example/one/learning-package.json"
Q = "content/drafts/example/two/learning-supplement.json"
M = "content/drafts/example/one/module.json"


def package(package_id="editorial:package:test-1",
            entity_id="editorial:lesson:test-1"):
    return {
        "packageId": package_id,
        "entities": [{"id": entity_id, "kind": "lesson", "canonicalId": None,
                      "reviewState": "PROPOSED", "rightsStatus": "UNKNOWN",
                      "publicationDecision": "HOLD", "publishable": False}],
        "relations": [],
        "canonicalWrites": 0, "learnerEvidenceWrites": 0,
        "officialMappings": [], "rightsStatus": "UNKNOWN",
        "publicationDecision": "HOLD", "publishable": False,
    }


class RepositoryEditorialIdAuditTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.paths = set()
        self.put(P, package())

    def put(self, path, value):
        full = self.root / path
        full.parent.mkdir(parents=True, exist_ok=True)
        full.write_text(json.dumps(value, ensure_ascii=False), encoding="utf-8")
        self.paths.add(path)

    def check(self):
        return audit.audit(self.root, self.paths)

    def rejects(self, reason):
        with self.assertRaisesRegex(ValueError, reason):
            self.check()

    def test_base_owned_package(self):
        result = self.check()
        self.assertEqual(result["owned"]["entityIds"], 1)
        self.assertEqual(result["owned"]["internalRelations"], 0)
        self.assertFalse(result["boundaries"]["allJsonSemanticallyClassified"])

    def test_second_distinct_package(self):
        self.put(Q, package("editorial:package:test-2", "editorial:concept:test-2"))
        self.assertEqual(self.check()["owned"]["entityIds"], 2)

    def test_cross_package_definition_collision(self):
        self.put(Q, package("editorial:package:test-2"))
        self.rejects("CROSS_PACKAGE_DEFINITION_COLLISION")

    def test_duplicate_package_id(self):
        self.put(Q, package("editorial:package:test-1", "editorial:concept:test-2"))
        self.rejects("PACKAGE_ID_COLLISION")

    def test_duplicate_local_definition(self):
        obj = package()
        obj["entities"].append(dict(obj["entities"][0]))
        self.put(P, obj)
        self.rejects("DUPLICATE_LOCAL_ENTITY_ID")

    def test_dangling_internal_relation(self):
        obj = package()
        obj["relations"].append({
            "source": "editorial:lesson:test-1", "target": "editorial:concept:missing",
            "predicate": "usesConcept", "state": "PROPOSED",
            "canonicalRelationId": None, "officialMapping": False,
        })
        self.put(P, obj)
        self.rejects("DANGLING_OR_EXTERNAL_INTERNAL_RELATION")

    def test_internal_relation_promotion(self):
        obj = package()
        obj["relations"].append({
            "source": "editorial:lesson:test-1", "target": "editorial:lesson:test-1",
            "predicate": "contains", "state": "PROPOSED",
            "canonicalRelationId": "canonical:relation:1", "officialMapping": False,
        })
        self.put(P, obj)
        self.rejects("RELATION_AUTHORITY_ESCALATION")

    def test_held_fields_missing(self):
        obj = package()
        del obj["entities"][0]["rightsStatus"]
        self.put(P, obj)
        self.rejects("ENTITY_AUTHORITY_ESCALATION")

    def test_module_local_source_binding(self):
        self.put(M, {
            "moduleId": "editorial:module:test-1",
            "learningObjectives": [{"sourceEntityId": "editorial:lesson:test-1"}],
            "contentBlocks": [],
        })
        result = self.check()
        self.assertEqual(result["modules"]["locallyResolved"], 1)

    def test_module_unresolved_local_binding(self):
        self.put(M, {
            "moduleId": "editorial:module:test-1",
            "learningObjectives": [{"sourceEntityId": "editorial:objective:missing"}],
            "contentBlocks": [],
        })
        self.rejects("MODULE_LOCAL_SOURCE_UNRESOLVED")

    def test_unintegrated_module_is_external_not_duplicate(self):
        different = "content/drafts/example/three/module.json"
        self.put(different, {
            "moduleId": "editorial:module:test-2",
            "learningObjectives": [{"sourceEntityId": "editorial:lesson:test-1"}],
            "contentBlocks": [],
        })
        result = self.check()
        self.assertEqual(result["modules"]["externallyScopedNotAdjudicated"], 1)
        self.assertEqual(result["owned"]["entityIds"], 1)

    def test_duplicate_module_identifier(self):
        self.put(M, {"moduleId": "editorial:module:test-1",
                     "learningObjectives": [], "contentBlocks": []})
        self.put("content/drafts/example/three/module.json",
                 {"moduleId": "editorial:module:test-1",
                  "learningObjectives": [], "contentBlocks": []})
        self.rejects("MODULE_ID_COLLISION")

    def test_index_pinned_binding(self):
        self.put(audit.INDEX, {"packages": [
            {"path": P, "packageId": "editorial:package:test-1",
             "programmeId": "cred:test"}],
            "publishable": False, "publicationDecision": "HOLD",
            "canonicalWrites": 0, "learnerEvidenceWrites": 0,
        })
        obj = package()
        obj["programme"] = {"id": "cred:test"}
        self.put(P, obj)
        self.assertEqual(self.check()["integration"]["status"], "PASS_SCOPED")

    def test_index_wrong_package_path(self):
        self.put(audit.INDEX, {"packages": [
            {"path": Q, "packageId": "editorial:package:test-1",
             "programmeId": "cred:test"}],
            "publishable": False, "publicationDecision": "HOLD",
            "canonicalWrites": 0, "learnerEvidenceWrites": 0,
        })
        self.rejects("INDEX_PACKAGE_BINDING_DRIFT")

    def test_invalid_join_declaration_endpoint(self):
        preserved = ["editorial:sql-join-question:q1", "editorial:objective:o1"]
        refs = []
        for i in range(33):
            refs.append({"source": preserved[0], "target": preserved[1],
                         "predicate": "DECLARED_OBJECTIVE_REFERENCE",
                         "sourcePointer": "/row/" + str(i),
                         "projectionState": "PROPOSED",
                         "semanticApproval": False,
                         "canonicalRelationId": None})
        refs[0]["target"] = "editorial:objective:outside"
        self.put(audit.JOIN, {"preservedEditorialIds": preserved,
                             "projectedReferences": refs,
                             "publishable": False, "publicationDecision": "HOLD",
                             "canonicalWrites": 0, "learnerEvidenceWrites": 0})
        self.put(audit.VALUES, {"records": [
            {"value": {"id": preserved[0]}}]})
        self.rejects("JOIN_REFERENCE_UNBOUND")

    def test_report_does_not_grant_authority(self):
        result = self.check()
        self.assertEqual(result["boundaries"]["canonicalAuthority"], "HOLD")
        self.assertEqual(result["boundaries"]["wholeRepositorySemanticAuthority"], "NOT_RUN")
        self.assertFalse(result["boundaries"]["publishable"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
