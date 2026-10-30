"""Residual JSON classification and candidate cross-context reference tests."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import audit_residual_editorial_json as audit

CONN = ("content/drafts/info-process-industrial-engineer/"
        "process-basics/concept-connections.json")
PKG = ("content/drafts/info-process-industrial-engineer/"
       "process-basics/learning-supplement.json")
SRC = ("content/drafts/info-process-industrial-engineer/"
       "process-basics/source-review.json")
CATALOG = audit.CATALOG
MODULE_INDEX = audit.CANDIDATE_INDEX
MODULE = "content/drafts/info-process-engineer/c01/module.json"
ID = "editorial:concept:local"
TARGET = "editorial:objective:external"


class ResidualAuditTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.paths = set()
        self.value = {"id": "LO1", "sourceEntityId": TARGET, "text": "example"}
        self.put(PKG, {"entities": [{"id": ID, "kind": "concept"}]})
        self.put(SRC, {"selectedValues": [
            {"entityId": TARGET, "entityIdField": "sourceEntityId",
             "value": self.value, "valueSha256": audit.digest(self.value)},
        ]})
        self.put(CONN, self.connection())
        self.put(CATALOG, self.catalog())
        self.put(MODULE, {"moduleId": "editorial:module:C01"})
        self.put(MODULE_INDEX, {"modules": [
            {"candidateId": "C01", "moduleId": "editorial:module:C01",
             "files": {"metadata": {"path": MODULE.removeprefix("content/")}},
             "publishable": False, "publicationDecision": "HOLD"},
        ], "publishable": False, "publicationDecision": "HOLD"})

    def put(self, path, obj):
        target = self.root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(obj, ensure_ascii=False),
                          encoding="utf-8")
        self.paths.add(path)

    def read(self, path):
        return json.loads((self.root / path).read_text(encoding="utf-8"))

    def connection(self):
        return {"format": "securitylearning.editorial-concept-connections",
                "snapshot": "source-review.json",
                "rightsStatus": "UNKNOWN", "publicationDecision": "HOLD",
                "publishable": False, "officialMappings": [],
                "connections": [{
                    "source": ID, "target": TARGET,
                    "predicate": "relatedEditorialContext",
                    "targetSnapshotPointer": "/selectedValues/0/value",
                    "targetValueSha256": audit.digest(self.value),
                    "targetEntityIdField": "sourceEntityId",
                    "state": "PROPOSED", "canonicalRelationId": None,
                    "officialMapping": False,
                }]}

    def catalog(self):
        return {"format": "securitylearning.pinned-editorial-ontology-catalog",
                "concepts": [{"candidateId": "C01", "canonicalConceptId": None,
                              "definitionReviewState": "PROPOSED"}],
                "sources": [{"sourceId": "official-src"}],
                "mappings": [{"mappingCandidateId": "M01",
                              "candidateConceptRef": "C01", "sourceId": "official-src",
                              "canonicalConceptId": None, "officialExamItemId": None,
                              "mappingStage": "PROPOSED",
                              "publicationDecision": "HOLD"}],
                "rightsStatus": "UNKNOWN", "publicationDecision": "HOLD",
                "publishable": False}

    def run_audit(self):
        return audit.audit(self.root, self.paths, enforce_baseline=False)

    def test_all_typed_profiles_pass(self):
        report = self.run_audit()
        self.assertEqual(report["status"], "PASS_SCOPED")
        self.assertEqual(report["typedProfiles"]["candidateCatalog"]["conceptCandidates"], 1)
        self.assertEqual(report["typedProfiles"]["candidateModules"]["indexedModules"], 1)
        self.assertEqual(report["typedProfiles"]["contextConnections"]["details"][0]["validatedTargetPins"], 1)
        self.assertFalse(report["boundaries"]["allResidualJsonSemanticsValidated"])

    def test_repeated_mirror_does_not_create_new_owner(self):
        self.put("content/integrations/old.json",
                 {"entities": [{"id": ID}], "relations": [
                     {"source": ID, "predicate": "same", "target": ID}]})
        result = self.run_audit()
        self.assertIn("content/integrations/old.json",
                      result["unadjudicatedStructuralCandidates"]["topLevelEntities"])
        self.assertEqual(result["unadjudicatedStructuralCandidates"]["interpretation"],
                         "NOT_NEW_OWNED_DEFINITIONS_UNTIL_SOURCE_AUTHORITY_PROVEN")

    def test_missing_local_source_fails(self):
        obj = self.connection()
        obj["connections"][0]["source"] = "editorial:concept:not-owned"
        self.put(CONN, obj)
        with self.assertRaisesRegex(ValueError, "CONNECTION_UNOWNED_LOCAL_SOURCE"):
            self.run_audit()

    def test_unknown_target_reference_fails(self):
        obj = self.connection()
        obj["connections"][0]["target"] = "editorial:objective:missing"
        self.put(CONN, obj)
        with self.assertRaisesRegex(ValueError, "CONNECTION_TARGET_ID_UNBOUND"):
            self.run_audit()

    def test_snapshot_value_sha_drift_fails(self):
        obj = self.read(SRC)
        obj["selectedValues"][0]["value"]["text"] = "mutated"
        self.put(SRC, obj)
        with self.assertRaisesRegex(ValueError, "CONNECTION_TARGET_HASH_DRIFT"):
            self.run_audit()

    def test_explicit_relation_promoted_fails(self):
        obj = self.connection()
        obj["connections"][0]["canonicalRelationId"] = "canonical:rel:1"
        self.put(CONN, obj)
        with self.assertRaisesRegex(ValueError, "CONNECTION_SEMANTIC_PROMOTION"):
            self.run_audit()

    def test_snapshot_pointer_out_of_range_fails(self):
        obj = self.connection()
        obj["connections"][0]["targetSnapshotPointer"] = "/selectedValues/4/value"
        self.put(CONN, obj)
        with self.assertRaisesRegex(ValueError, "CONNECTION_SNAPSHOT_POINTER_MISSING"):
            self.run_audit()

    def test_source_snapshot_path_escape_rejected(self):
        obj = self.connection()
        obj["snapshot"] = "../other.json"
        self.put(CONN, obj)
        with self.assertRaisesRegex(ValueError, "CONNECTION_SNAPSHOT_NAME_INVALID"):
            self.run_audit()

    def test_duplicate_candidate_mapping_id_fails(self):
        obj = self.catalog()
        obj["mappings"].append(dict(obj["mappings"][0]))
        self.put(CATALOG, obj)
        with self.assertRaisesRegex(ValueError, "CATALOG_DUPLICATE_CANDIDATE_ID"):
            self.run_audit()

    def test_dangling_candidate_mapping_fails(self):
        obj = self.catalog()
        obj["mappings"][0]["candidateConceptRef"] = "C99"
        self.put(CATALOG, obj)
        with self.assertRaisesRegex(ValueError, "CATALOG_DANGLING_CANDIDATE_MAPPING"):
            self.run_audit()

    def test_candidate_module_id_mismatch_fails(self):
        obj = self.read(MODULE)
        obj["moduleId"] = "editorial:module:C99"
        self.put(MODULE, obj)
        with self.assertRaisesRegex(ValueError, "CANDIDATE_MODULE_BINDING_MISMATCH"):
            self.run_audit()

    def test_candidate_module_duplicate_id_fails(self):
        obj = self.read(MODULE_INDEX)
        obj["modules"].append(dict(obj["modules"][0]))
        self.put(MODULE_INDEX, obj)
        with self.assertRaisesRegex(ValueError, "CANDIDATE_MODULE_ID_DUPLICATE"):
            self.run_audit()

    def test_external_target_id_field_fallback(self):
        value = {"id": "editorial:concept:remote", "text": "external"}
        self.put(SRC, {"selectedValues": [{"value": value,
                                           "valueSha256": audit.digest(value)}]})
        obj = self.connection()
        obj["connections"][0].update({
            "target": value["id"],
            "targetValueSha256": audit.digest(value),
        })
        obj["connections"][0].pop("targetEntityIdField")
        self.put(CONN, obj)
        self.assertEqual(self.run_audit()["typedProfiles"]["contextConnections"]["details"][0]["connections"], 1)

    def test_evidence_is_classified_not_entity_owner(self):
        self.put("content/validation/evidence/test-case/output.json",
                 {"candidateId": "C01", "result": "PASS"})
        result = self.run_audit()
        self.assertEqual(result["classification"]["VALIDATION_EVIDENCE_OR_RECEIPT"], 1)


    def test_connection_rights_escalation(self):
        obj = self.read(CONN)
        obj["rightsStatus"] = "APPROVED"
        self.put(CONN, obj)
        with self.assertRaisesRegex(ValueError, "CONNECTION_AUTHORITY_ESCALATION"):
            self.run_audit()

    def test_connection_publication_escalation(self):
        obj = self.read(CONN)
        obj["publishable"] = True
        self.put(CONN, obj)
        with self.assertRaisesRegex(ValueError, "CONNECTION_AUTHORITY_ESCALATION"):
            self.run_audit()

    def test_catalog_official_mapping_escalation(self):
        obj = self.read(CATALOG)
        obj["mappings"][0]["mappingStage"] = "APPROVED"
        self.put(CATALOG, obj)
        with self.assertRaisesRegex(ValueError, "CATALOG_MAPPING_PROMOTION"):
            self.run_audit()

    def test_connection_target_hash_tampering(self):
        obj = self.read(CONN)
        obj["connections"][0]["targetValueSha256"] = "0" * 64
        self.put(CONN, obj)
        with self.assertRaisesRegex(ValueError, "CONNECTION_TARGET_HASH_DRIFT"):
            self.run_audit()


if __name__ == "__main__":
    unittest.main(verbosity=2)
