"""Source-only extraction guards; all policy records below are hypothetical.

These checks do not authenticate a reviewer or certify DB/runtime enforcement.
Run from the repository root: python3 -m unittest discover -s tests -v
"""

from __future__ import annotations

import copy
import hashlib
import re
import sys
import unittest
from datetime import date, timedelta
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from integration_contract_validation import (  # noqa: E402
    filter_public_response,
    load_fixture,
    question_mapping_errors,
)
from ontology_validation import (  # noqa: E402
    is_active,
    publishability_errors,
    source_is_current,
)

REGISTRY = ROOT / "ontology" / "official-source-registry.md"
EVIDENCE = ROOT / "ontology" / "QNET_INFO_PROCESS_ENGINEER_SOURCE_VERIFICATION_20261022.md"
EXPECTED = {
    "qnet-info-process-engineer-2026": {
        "report": "991", "period": "2026-01-01–2026-12-31",
        "attachment": "Official Crownix report saved as a generated PDF; 24 pages, 144,421 bytes; written pp. 1–10 and practical pp. 11–24 inspected, 2026-10-20",
        "sha256": "B101E42B1736790EF9DF54B10F2900BF933C3D68348675A5E1EF37843291C91B",
    },
    "qnet-info-process-engineer-2027-2029": {
        "report": "1453", "period": "2027-01-01–2029-12-31",
        "attachment": "Official Crownix report saved as a generated PDF; 23 pages, 141,897 bytes; written pp. 1–9 and practical pp. 10–23 inspected, 2026-10-20",
        "sha256": "1FE8466BE9B169A68CF87FDC27DF66C931B8B84B041ACAB4A34B07BEC1ECCF4F",
    },
}
# SHA-256 of each untouched main row, including its original CRLF.
OTHER_ROW_DIGESTS = {
    "kca-sec-engineer-2023-2026": "501b0c40bf4a421efeab306764c5745cabdf27d9e88bdfc7be8ca7516cbe266e",
    "kca-sec-industrial-2023-2026": "1f9d2a440e71bb95950e0107a0fc055fc82bc02c98354d9cb7ba956ab7bd1a42",
    "kca-sec-engineer-2027-2029": "b968031a4fd781840ed9808682529ffd9c27de14fe037b73acd447056edcd6c5",
    "kca-sec-industrial-2027-2029": "7dcdb8debc6248cbd75e39aa4437a5ced47b074016cd2e36cdf291ca99b3a1e9",
    "qnet-info-process-industrial-2025-2027": "a7bcb8c66101f325b9a6f15c664581b0d6a9c4dd8b766bf5e95e21fa0011699f",
}


def rows():
    return [line for line in REGISTRY.read_bytes().splitlines(keepends=True)
            if line.startswith(b"| `")]


def row_id(raw):
    return raw.decode().split("|")[1].strip().strip("`")


def cells(raw):
    return [cell.strip() for cell in raw.decode().strip().split("|")[1:-1]]


def version(source_id):
    """Test-only conversion of inclusive catalogue dates; no DTO is written."""
    row = next(cells(raw) for raw in rows() if row_id(raw) == source_id)
    start, end = row[4].split("–")
    return {"validFrom": start,
            "validTo": (date.fromisoformat(end) + timedelta(days=1)).isoformat()}


def hypothetical_facts(source_id):
    return {
        "source": {"reviewState": "SOURCE_VERIFIED", **version(source_id)},
        "sourceLocatorId": "test:locator", "datasetLane": "OPERATIONAL",
        "domainRangeValid": True, "recordKind": "content",
        "automationOrigin": True,
    }


def hypothetical_question():
    record = copy.deepcopy(load_fixture()["question"])
    record.update(dataLane="OPERATIONAL", publicationStatus="PUBLISHABLE",
                  reviewState="PUBLISHABLE", rightsStatus="AUTHORIZED",
                  sourceRefs=[{"sourceKind": "OFFICIAL"}])
    record["examItemMappings"] = [{
        "examItemId": record["examItemId"], "conceptId": record["conceptIds"][0],
        "programmeVersionId": record["examStandardVersionId"],
        "mappingState": "PROPOSED", "dataLane": "OPERATIONAL",
        "mappingOrigin": "automated", "sourceRefs": [{"sourceKind": "OFFICIAL"}],
    }]
    return record


class QnetSourceOnlyTests(unittest.TestCase):
    def test_01_exact_ids_and_other_five_rows_are_preserved(self):
        raw_rows = rows()
        self.assertEqual(len(raw_rows), 7)
        self.assertEqual({row_id(raw) for raw in raw_rows},
                         set(EXPECTED) | set(OTHER_ROW_DIGESTS))
        for raw in raw_rows:
            if row_id(raw) in OTHER_ROW_DIGESTS:
                self.assertEqual(hashlib.sha256(raw).hexdigest(),
                                 OTHER_ROW_DIGESTS[row_id(raw)])

    def test_02_source_identity_period_hash_and_full_scope_are_preserved(self):
        for source_id, expected in EXPECTED.items():
            with self.subTest(source=source_id):
                row = next(cells(raw) for raw in rows() if row_id(raw) == source_id)
                self.assertEqual(len(row), 9)
                link = re.search(r"\]\((https://[^)]+)\)", row[2]).group(1)
                url = urlsplit(link)
                self.assertEqual((url.scheme, url.netloc, url.path),
                                 ("https", "www.q-net.or.kr", "/pageLink.do"))
                self.assertEqual(parse_qs(url.query), {
                    "link": ["cst/cstReport"], "jmCd": ["1320"],
                    "mcrtrNo": [expected["report"]],
                })
                self.assertEqual(row[4], expected["period"])
                self.assertEqual(row[5], expected["attachment"])
                self.assertEqual(row[6], "`" + expected["sha256"] + "`")
                self.assertTrue(row[7].startswith("`SOURCE_DOCUMENT_VERIFIED`;"))
                self.assertIn("QNET_INFO_PROCESS_ENGINEER_SOURCE_VERIFICATION_20261022.md", row[7])
                self.assertEqual(row[8], "Reuse permission not established; publication HOLD")

    def test_03_posted_dates_keep_unknown_and_modified_date_limits(self):
        by_id = {row_id(raw): cells(raw) for raw in rows()}
        self.assertEqual(by_id["qnet-info-process-engineer-2026"][3],
                         "Item-specific post/last-modified date not verified in this follow-up")
        self.assertEqual(by_id["qnet-info-process-engineer-2027-2029"][3],
                         "2026-10-01 (catalogue last-modified date, rechecked 2026-10-20; not an asserted initial publication date)")

    def test_04_registry_keeps_original_line_endings_and_valid_local_links(self):
        data = REGISTRY.read_bytes()
        self.assertNotIn(b"\n", data.replace(b"\r\n", b""))
        for target in re.findall(r"\]\(([^)]+)\)", data.decode()):
            if not urlsplit(target).scheme:
                self.assertTrue((REGISTRY.parent / target).is_file(), target)

    def test_05_source_note_pins_history_and_distinguishes_approval_axes(self):
        note = EVIDENCE.read_text(encoding="utf-8")
        for token in ["0026f3bd3ca9d53aab732cad796a4f19ac514215",
                      "55bcbeb9c6c790c9059344828e9d11d50d6020a6",
                      "33768cbb379dccdffc8751c8b687851f76270ef6",
                      "e5e582d91e294f45f29ff215880da0cb5367afee",
                      "260fa247a726bfa7e6f87921e2c92b36618091a3",
                      "전문가 승인: **NOT_GRANTED**", "재이용 권한: **NOT_ESTABLISHED**",
                      "학습 콘텐츠 공개: **HOLD**", "전체 47쪽을 새로 의미 검토한 결과가 아니다"]:
            self.assertIn(token, note)

    def test_06_document_tag_is_not_a_mapping_lifecycle_state(self):
        for source_id in EXPECTED:
            self.assertFalse(source_is_current({
                "reviewState": "SOURCE_DOCUMENT_VERIFIED", **version(source_id),
            }, date.fromisoformat(version(source_id)["validFrom"])))

    def test_07_current_and_future_boundary_dates_use_existing_half_open_contract(self):
        old, new = EXPECTED
        self.assertEqual(version(old), {"validFrom": "2026-01-01", "validTo": "2027-01-01"})
        self.assertEqual(version(new), {"validFrom": "2027-01-01", "validTo": "2030-01-01"})
        for day, expected_active in [
            ("2025-12-31", []), ("2026-01-01", [old]), ("2026-10-22", [old]),
            ("2026-12-31", [old]), ("2027-01-01", [new]),
            ("2029-12-31", [new]), ("2030-01-01", []),
        ]:
            with self.subTest(day=day):
                self.assertEqual([sid for sid in EXPECTED
                                  if is_active(version(sid), date.fromisoformat(day))],
                                 expected_active)

    def test_08_document_verification_cannot_skip_mapping_lifecycle_stages(self):
        for source_id in EXPECTED:
            facts = hypothetical_facts(source_id)
            for current, target in [("PROPOSED", "EXPERT_APPROVED"),
                                    ("PROPOSED", "PUBLISHABLE"),
                                    ("SOURCE_VERIFIED", "PUBLISHABLE")]:
                self.assertEqual(publishability_errors(current, target, facts,
                                 date.fromisoformat(version(source_id)["validFrom"])),
                                 ["INVALID_REVIEW_STATE_TRANSITION"])

    def test_09_current_verified_source_still_needs_human_approval_and_rights(self):
        for source_id in EXPECTED:
            facts = hypothetical_facts(source_id)
            errors = publishability_errors("EXPERT_APPROVED", "PUBLISHABLE", facts,
                        date.fromisoformat(version(source_id)["validFrom"]))
            self.assertNotIn("SOURCE_NOT_CURRENT", errors)
            for code in ["EXPERT_APPROVAL_REQUIRED", "RIGHTS_NOT_CURRENT",
                         "UNREVIEWED_MAPPING_NOT_PUBLISHABLE"]:
                self.assertIn(code, errors)

    def test_10_named_ai_assessment_is_not_a_human_approval_event(self):
        facts = hypothetical_facts(next(iter(EXPECTED)))
        facts.update(reviewerId="test:named-reviewer", approvalRationale="test:AI recommendation",
                     assessmentMethod="AI_DELEGATED_BY_NAMED_REVIEWER")
        self.assertIn("UNREVIEWED_MAPPING_NOT_PUBLISHABLE", publishability_errors(
            "EXPERT_APPROVED", "PUBLISHABLE", facts, date(2026, 10, 22)))

    def test_11_rights_hold_cannot_be_overridden_by_hypothetical_human_approval(self):
        facts = hypothetical_facts(next(iter(EXPECTED)))
        facts.update(reviewerId="test:human", approvalRationale="test:semantic review",
                     humanApprovalId="test:approval")
        for state in ["UNKNOWN", "PENDING", "RESTRICTED", "DENIED", "EXPIRED"]:
            facts["rights"] = {"state": state, "evidenceId": "test:rights",
                               "reviewerId": "test:rights-reviewer"}
            self.assertEqual(publishability_errors("EXPERT_APPROVED", "PUBLISHABLE",
                             facts, date(2026, 10, 22)), [
                                 "DIRECT_HUMAN_APPROVAL_REQUIRED", "RIGHTS_NOT_CURRENT",
                                 "SOURCE_EVIDENCE_REQUIRED",
                             ])

    def test_12_unreviewed_mapping_is_hidden_even_with_other_publication_gates_open(self):
        record = hypothetical_question()
        for state in ["PROPOSED", "SOURCE_VERIFIED", "EXPERT_APPROVED", "PUBLISHABLE"]:
            record["examItemMappings"][0]["mappingState"] = state
            result, denied = filter_public_response([record], "OPERATIONS", {
                record["id"]: {"sourceCurrent": True, "rightsCurrent": True,
                               "mappingSourcesCurrent": True},
            })
            self.assertEqual(result, [])
            self.assertIn("UNREVIEWED_MAPPING_NOT_PUBLISHABLE", denied)

    def test_13_mapping_gate_has_a_hypothetical_positive_control(self):
        record = hypothetical_question()
        record["examItemMappings"][0].update(mappingState="PUBLISHABLE",
            reviewerId="test:human", reviewRationale="test:semantic review",
            humanApprovalId="test:approval")
        self.assertEqual(question_mapping_errors(record, True), [])
        del record["examItemMappings"][0]["humanApprovalId"]
        self.assertEqual(question_mapping_errors(record, True),
                         ["UNREVIEWED_MAPPING_NOT_PUBLISHABLE"])

    def test_14_rights_are_independent_of_current_official_source(self):
        record = copy.deepcopy(load_fixture()["learningContent"])
        record.update(dataLane="OPERATIONAL", reviewState="PUBLISHABLE",
                      publicationStatus="PUBLISHABLE", sourceRefs=[{"sourceKind": "OFFICIAL"}])
        for state in ["UNKNOWN", "PENDING", "RESTRICTED", "DENIED", "EXPIRED"]:
            record["rightsStatus"] = state
            result, denied = filter_public_response([record], "OPERATIONS", {
                record["id"]: {"sourceCurrent": True, "rightsCurrent": True},
            })
            self.assertEqual(result, [])
            self.assertIn("PUBLIC_CONTENT_GATE_BLOCKED", denied)

    def test_15_client_approval_claims_neither_publish_nor_mutate_records(self):
        record = hypothetical_question()
        record.update(rightsStatus="UNKNOWN", reviewState="PROPOSED", publicationStatus="HOLD")
        before = copy.deepcopy(record)
        registry_before = REGISTRY.read_bytes()
        result, denied = filter_public_response([record], "OPERATIONS", {
            record["id"]: {"sourceCurrent": True, "rightsCurrent": False,
                           "mappingSourcesCurrent": True},
        }, client_assertions={record["id"]: {
            "sourceVerified": True, "reviewState": "PUBLISHABLE", "rightsStatus": "AUTHORIZED",
            "publishable": True, "reviewerId": "test:claimed-reviewer",
            "humanApprovalId": "test:claimed-approval", "mappingState": "PUBLISHABLE",
        }})
        self.assertEqual(result, [])
        self.assertIn("PUBLIC_CONTENT_GATE_BLOCKED", denied)
        self.assertIn("UNREVIEWED_MAPPING_NOT_PUBLISHABLE", denied)
        self.assertEqual(record, before)
        self.assertEqual(REGISTRY.read_bytes(), registry_before)


if __name__ == "__main__":
    unittest.main()
