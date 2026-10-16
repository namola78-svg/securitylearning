"""Local contract-v1 candidate tests. All input fixtures are synthetic."""

from __future__ import annotations

import copy
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from integration_contract_validation import (  # noqa: E402
    EXPECTED_PROGRAMMES,
    find_standard_version_overlaps,
    filter_public_response,
    load_fixture,
    load_schema,
    relation_review_gate_errors,
    question_mapping_errors,
    rights_gate_errors,
    validate_dto,
    validate_fixture,
    validate_progress_scope,
    validate_relation_orientation,
)


class IntegrationContractV1Tests(unittest.TestCase):
    def setUp(self):
        self.fixture = load_fixture()

    def test_01_schema_and_all_normal_synthetic_dtos_validate(self):
        schema = load_schema()
        self.assertEqual(schema["$schema"], "https://json-schema.org/draft/2020-12/schema")
        self.assertEqual(validate_fixture(self.fixture), [])

    def test_02_seven_programme_ids_and_kinds_are_distinct(self):
        summaries = self.fixture["credentialSummaries"]
        self.assertEqual({item["id"]: item["kind"] for item in summaries}, EXPECTED_PROGRAMMES)
        self.assertEqual(len(summaries), 7)
        self.assertEqual(validate_dto(self.fixture["credentialSummaries"][4], "credentialSummary"), [])

    def test_03_exam_standard_versions_are_separate_non_overlapping_records(self):
        versions = self.fixture["examStandardVersions"]
        self.assertEqual(len({item["id"] for item in versions}), 2)
        self.assertEqual(find_standard_version_overlaps(versions), [])
        overlapping = copy.deepcopy(versions)
        overlapping[0]["validTo"] = "2028-01-01"
        self.assertEqual(len(find_standard_version_overlaps(overlapping)), 1)

    def test_04_exam_item_and_concept_ids_use_different_namespaces(self):
        question = self.fixture["question"]
        self.assertTrue(question["examItemId"].startswith("item:"))
        self.assertTrue(all(value.startswith("concept:") for value in question["conceptIds"]))
        self.assertNotEqual(question["examItemId"], question["conceptIds"][0])
        self.assertNotIn("answerKey", question)

    def test_05_unsupported_relation_type_and_direction_fail_closed(self):
        relation = copy.deepcopy(self.fixture["conceptRelation"])
        relation["relationType"] = "similarEnoughToMerge"
        self.assertEqual(validate_dto(relation, "conceptRelation"), ["SCHEMA_VALIDATION_FAILED"])
        relation = copy.deepcopy(self.fixture["conceptRelation"])
        relation["direction"] = "SIDEWAYS"
        self.assertEqual(validate_dto(relation, "conceptRelation"), ["SCHEMA_VALIDATION_FAILED"])

    def test_06_direction_orientation_must_match_subject_and_object(self):
        relation = copy.deepcopy(self.fixture["conceptRelation"])
        self.assertEqual(validate_relation_orientation(relation), [])
        relation["direction"] = "INCOMING"
        self.assertEqual(validate_relation_orientation(relation), ["RELATION_DIRECTION_REVIEW_REQUIRED"])

    def test_07_unreviewed_relation_is_omitted_from_operational_response(self):
        relation = copy.deepcopy(self.fixture["conceptRelation"])
        self.assertEqual(relation_review_gate_errors(relation, source_is_current=True), ["PUBLIC_RELATION_GATE_BLOCKED"])

    def test_08_rights_hold_content_is_omitted_even_with_current_source(self):
        content = copy.deepcopy(self.fixture["learningContent"])
        self.assertEqual(
            rights_gate_errors(content, rights_are_current=True),
            ["PUBLIC_CONTENT_GATE_BLOCKED"],
        )
        content.update(dataLane="OPERATIONAL", sourceRefs=[{"sourceKind": "OPERATIONAL"}])
        response, denied = filter_public_response(
            [content], "OPERATIONS", {content["id"]: {"sourceCurrent": True, "rightsCurrent": True}}
        )
        self.assertEqual(response, [])
        self.assertIn("PUBLIC_CONTENT_GATE_BLOCKED", denied)

    def test_09_synthetic_content_never_enters_operational_response(self):
        content = copy.deepcopy(self.fixture["learningContent"])
        content.update(dataLane="SYNTHETIC", publicationStatus="PUBLISHABLE", rightsStatus="AUTHORIZED", reviewState="PUBLISHABLE")
        response, denied = filter_public_response(
            [content], "OPERATIONS", {content["id"]: {"sourceCurrent": True, "rightsCurrent": True}}
        )
        self.assertEqual(response, [])
        self.assertEqual(denied, ["SYNTHETIC_PUBLICATION_BLOCKED"])

    def test_10_demo_lane_is_explicit_and_never_used_for_operations(self):
        record = self.fixture["learningContent"]
        demo_response, _ = filter_public_response([record], "DEMO_SYNTHETIC", {})
        operation_response, denied = filter_public_response([record], "OPERATIONS", {})
        self.assertEqual(len(demo_response), 1)
        self.assertTrue(demo_response[0]["demoLabel"])
        self.assertEqual(operation_response, [])
        self.assertIn("SYNTHETIC_PUBLICATION_BLOCKED", denied)

    def test_11_client_approval_claims_do_not_change_server_gate(self):
        server_record = copy.deepcopy(self.fixture["learningContent"])
        server_record["dataLane"] = "OPERATIONAL"
        assertions = {server_record["id"]: {"rightsStatus": "AUTHORIZED", "publicationStatus": "PUBLISHABLE", "reviewState": "PUBLISHABLE"}}
        response, denied = filter_public_response(
            [server_record], "OPERATIONS", {server_record["id"]: {"sourceCurrent": True, "rightsCurrent": True}}, assertions
        )
        self.assertEqual(response, [])
        self.assertEqual(denied, ["SYNTHETIC_PUBLICATION_BLOCKED"])

    def test_12_evidence_is_not_mastery_and_projections_are_not_competence_claims(self):
        evidence = copy.deepcopy(self.fixture["learningEvidence"])
        evidence["masteryEstimate"] = 0.9
        self.assertEqual(validate_dto(evidence, "learningEvidence"), ["SCHEMA_VALIDATION_FAILED"])
        projection = copy.deepcopy(self.fixture["conceptMasteryProjection"])
        projection["competenceClaim"] = True
        self.assertEqual(validate_dto(projection, "conceptMasteryProjection"), ["SCHEMA_VALIDATION_FAILED"])

    def test_13_progress_from_another_credential_version_cannot_be_aggregated(self):
        row = copy.deepcopy(self.fixture["userCredentialProgress"])
        mixed = copy.deepcopy(row)
        mixed["programmeVersionId"] = "standard:isms_p_demo_2027"
        self.assertEqual(
            validate_progress_scope([row, mixed], row["learnerId"], row["programmeId"], row["programmeVersionId"]),
            ["CREDENTIAL_SCOPE_MISMATCH"],
        )

    def test_14_unknown_contract_version_is_rejected(self):
        concept = copy.deepcopy(self.fixture["conceptSummary"])
        concept["schemaVersion"] = "99"
        self.assertEqual(validate_dto(concept, "conceptSummary"), ["SCHEMA_VALIDATION_FAILED"])

    def test_15_missing_required_field_is_rejected(self):
        credential = copy.deepcopy(self.fixture["credentialSummaries"][0])
        del credential["kind"]
        self.assertEqual(validate_dto(credential, "credentialSummary"), ["SCHEMA_VALIDATION_FAILED"])

    def test_16_unknown_credential_concept_and_standard_references_fail_closed(self):
        bad_credential = copy.deepcopy(self.fixture)
        bad_credential["credentialSummaries"][0]["id"] = "cred:not-in-catalogue"
        self.assertIn("CREDENTIAL_ID_UNKNOWN_OR_CATALOGUE_MISMATCH", validate_fixture(bad_credential))
        self.assertIn("SCHEMA_VALIDATION_FAILED", validate_dto(bad_credential["credentialSummaries"][0], "credentialSummary"))

        bad_concept = copy.deepcopy(self.fixture)
        bad_concept["question"]["conceptIds"] = ["concept:not-in-fixture"]
        self.assertIn("UNKNOWN_CONCEPT_REFERENCE", validate_fixture(bad_concept))

        bad_version = copy.deepcopy(self.fixture)
        bad_version["question"]["examStandardVersionId"] = "standard:unknown"
        self.assertIn("UNKNOWN_EXAM_STANDARD_VERSION_REFERENCE", validate_fixture(bad_version))

    def test_17_invalidated_evidence_generation_blocks_old_mastery(self):
        projection = copy.deepcopy(self.fixture["conceptMasteryProjection"])
        projection.update(dataLane="OPERATIONAL", dirty=False)
        _, denied = filter_public_response(
            [projection],
            "OPERATIONS",
            {projection["id"]: {"learnerAuthorized": True, "currentGeneration": projection["inputGeneration"] + 1}},
        )
        self.assertIn("STALE_PROJECTION_BLOCKED", denied)

        projection["dirty"] = True
        _, denied = filter_public_response(
            [projection], "OPERATIONS", {projection["id"]: {"learnerAuthorized": True}}
        )
        self.assertIn("STALE_PROJECTION_BLOCKED", denied)

    def test_18_unknown_client_supplied_approval_fields_are_not_schema_fields(self):
        content = copy.deepcopy(self.fixture["learningContent"])
        content["clientApproved"] = True
        self.assertEqual(validate_dto(content, "learningContent"), ["SCHEMA_VALIDATION_FAILED"])

    def test_19_synthetic_unreviewed_exam_item_mapping_cannot_be_promoted(self):
        question = copy.deepcopy(self.fixture["question"])
        self.assertEqual(question_mapping_errors(question, mapping_sources_current=True), ["UNREVIEWED_MAPPING_NOT_PUBLISHABLE"])
        mapping = question["examItemMappings"][0]
        mapping.update(mappingState="PUBLISHABLE", dataLane="OPERATIONAL", reviewerId="reviewer:test", reviewRationale="test only")
        self.assertEqual(question_mapping_errors(question, mapping_sources_current=True), ["UNREVIEWED_MAPPING_NOT_PUBLISHABLE"])
        mapping["humanApprovalId"] = "approval:test"
        self.assertEqual(question_mapping_errors(question, mapping_sources_current=True), ["UNREVIEWED_MAPPING_NOT_PUBLISHABLE"])

    def test_20_declared_error_fixtures_match_the_denial_codes(self):
        targets = {
            "conceptRelation": ("conceptRelation", "conceptRelation"),
            "learningContent": ("learningContent", "learningContent"),
            "learningEvidence": ("learningEvidence", "learningEvidence"),
            "conceptSummary": ("conceptSummary", "conceptSummary"),
            "credentialSummary": ("credentialSummaries", "credentialSummary"),
            "question": ("question", "question"),
        }
        observed = set()
        for case in self.fixture["invalidCases"]:
            observed.add(case["id"])
            fixture_key, definition = targets[case["target"]]
            if fixture_key == "credentialSummaries":
                record = copy.deepcopy(self.fixture[fixture_key][0])
            else:
                record = copy.deepcopy(self.fixture[fixture_key])
            mutation = case.get("mutation", {})
            if "omit" in mutation:
                record.pop(mutation["omit"], None)
            else:
                record.update({key: value for key, value in mutation.items() if key != "omit"})

            if case["id"] == "reversed-relation-orientation":
                errors = validate_relation_orientation(record)
            elif case["id"] == "unreviewed-relation":
                errors = relation_review_gate_errors(record, source_is_current=True)
            elif case["id"] == "rights-hold-content":
                errors = rights_gate_errors(record, rights_are_current=True)
            elif case["id"] == "synthetic-production-content":
                record.update(publicationStatus="PUBLISHABLE", rightsStatus="AUTHORIZED", reviewState="PUBLISHABLE")
                _, errors = filter_public_response([record], "OPERATIONS", {})
            elif case["id"] == "unreviewed-question-mapping":
                errors = question_mapping_errors(record, mapping_sources_current=True)
            else:
                errors = validate_dto(record, definition)
            self.assertIn(case["expectedCode"], errors, case["id"])
        self.assertEqual(len(observed), 10)


if __name__ == "__main__":
    unittest.main()
