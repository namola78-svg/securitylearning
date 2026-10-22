"""C12/B18 supplement adversarial tests; no claim of independent source approval."""
import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from qnet_review_validation import DEFAULT_INPUT, load_json
from qnet_supplement_validation import DEFAULT_SUPPLEMENT, validate_supplement


def walk(value, path=()):
    if isinstance(value, dict):
        for key, child in value.items():
            yield path + (key,), child
            yield from walk(child, path + (key,))
    elif isinstance(value, list):
        for i, child in enumerate(value):
            yield from walk(child, path + (i,))


def set_at(data, path, value):
    target = data
    for key in path[:-1]:
        target = target[key]
    target[path[-1]] = value


class QnetSupplementTests(unittest.TestCase):
    def setUp(self):
        self.original = load_json(DEFAULT_SUPPLEMENT)
        self.data = copy.deepcopy(self.original)

    def deny(self, fragment=None, bundle_path=DEFAULT_INPUT):
        errors = validate_supplement(self.data, bundle_path)
        self.assertTrue(errors)
        if fragment:
            self.assertTrue(any(fragment in error for error in errors), errors)

    def test_actual_supplement_passes_and_both_files_remain_unchanged(self):
        before = (DEFAULT_INPUT.read_bytes(), DEFAULT_SUPPLEMENT.read_bytes())
        self.assertEqual(validate_supplement(self.data), [])
        self.assertEqual(self.data, self.original)
        self.assertEqual(before, (DEFAULT_INPUT.read_bytes(), DEFAULT_SUPPLEMENT.read_bytes()))

    def test_supported_clause_and_mapping_record_order_is_not_identity(self):
        self.data['definitionComparison']['supportedClauses'].reverse()
        self.data['mappingComparisons'].reverse()
        self.assertEqual(validate_supplement(self.data), [])

    def test_editorial_observation_prose_can_change_with_guards_preserved(self):
        self.data['technicalReference']['coverage'] = '핵심 설명에 관한 추가 검토.'
        self.data['definitionComparison']['supportedClauses'][0]['observationKo'] = '편집자가 수정한 관찰 설명.'
        self.assertEqual(validate_supplement(self.data), [])

    def test_baseline_repository_commit_blob_and_candidate_cannot_change(self):
        for field, value in (('repository', 'other/repo'), ('commit', '0' * 40),
                             ('bundleBlobSha', '0' * 40), ('bundlePath', '/tmp/other.json'),
                             ('candidateRef', 'C11'), ('definitionRevision', 'draft-2')):
            with self.subTest(field=field):
                self.data = copy.deepcopy(self.original)
                self.data['baseline'][field] = value
                self.deny()

    def test_actual_bundle_bytes_are_measured_instead_of_trusting_boolean(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'bundle.json'
            # Same parsed records, one additional byte: still not the pinned blob.
            path.write_bytes(DEFAULT_INPUT.read_bytes() + b'\n')
            self.deny('SUPPLEMENT_ORIGINAL_BUNDLE_BYTES_CHANGED', path)
            bundle = load_json(DEFAULT_INPUT)
            bundle['conceptCandidates'][0]['definitionKo'] = '다른 편집 정의.'
            path.write_text(json.dumps(bundle), encoding='utf-8')
            self.deny('SUPPLEMENT_ORIGINAL_BUNDLE_BYTES_CHANGED', path)

    def test_invalid_core_bundle_is_not_accepted_as_supplement_authority(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'bundle.json'
            bundle = load_json(DEFAULT_INPUT)
            bundle['conceptCandidates'][11]['definitionReviewState'] = 'EXPERT_APPROVED'
            path.write_text(json.dumps(bundle), encoding='utf-8')
            self.deny('SUPPLEMENT_BASE_BUNDLE_INVALID', path)

    def test_preserved_definition_text_cannot_be_rewritten(self):
        self.data['definitionComparison']['definitionTextPreserved'] = '수정된 정의.'
        self.deny('SUPPLEMENT_DEFINITION_BASELINE_MISMATCH')

    def test_b18_ubuntu_identity_is_not_gnu_body_or_qnet_source(self):
        for field, value in (('supplementLocalReferenceId', 'B10'), ('requestedUrl', 'https://www.gnu.org/'),
                             ('resolvedUrl', 'https://www.q-net.or.kr/'),
                             ('packageVersionDisplayed', '999.0'), ('sourceRole', 'OFFICIAL_QNET_SOURCE'),
                             ('inspectionStatus', 'BODY_READ'), ('fileSha256', '0' * 64)):
            with self.subTest(field=field):
                self.data = copy.deepcopy(self.original)
                self.data['technicalReference'][field] = value
                self.deny()

    def test_inspected_sections_cannot_be_deleted_replaced_or_duplicated(self):
        for value in ([], ['DESCRIPTION'] * 3, ['DESCRIPTION', 'ARGUMENTS', 'UNREAD SECTION']):
            with self.subTest(value=value):
                self.data = copy.deepcopy(self.original)
                self.data['technicalReference']['sectionsRead'] = value
                self.deny()

    def test_claim_ids_must_be_exact_unique_and_bound_to_read_sections(self):
        for change in ('duplicate', 'rename', 'remove', 'swap_pinpoint'):
            with self.subTest(change=change):
                self.data = copy.deepcopy(self.original)
                rows = self.data['definitionComparison']['supportedClauses']
                if change == 'duplicate': rows[1]['claimId'] = 'SC01'
                elif change == 'rename': rows[0]['claimId'] = 'SC99'
                elif change == 'remove': rows.pop()
                else: rows[0]['pinpoint'] = 'ARGUMENTS'
                self.deny()

    def test_mapping_ids_missing_duplicate_or_unrelated_fail(self):
        for change in ('duplicate', 'missing', 'other', 'dangling'):
            with self.subTest(change=change):
                self.data = copy.deepcopy(self.original)
                rows = self.data['mappingComparisons']
                if change == 'duplicate': rows[1]['mappingCandidateRef'] = 'M12'
                elif change == 'missing': rows.pop()
                elif change == 'other': rows[0]['mappingCandidateRef'] = 'M11'
                else: rows[0]['mappingCandidateRef'] = 'M99'
                self.deny()

    def test_mapping_edition_raw_locator_and_page_must_match_baseline(self):
        for change in ('source', 'leaf', 'page', 'ordinal'):
            with self.subTest(change=change):
                self.data = copy.deepcopy(self.original)
                row = self.data['mappingComparisons'][0]
                if change == 'source': row['sourceId'] = 'qnet-info-process-engineer-2027-2029'
                elif change == 'leaf': row['sourceLocatorFromBaseline']['leafRaw'] = '5. 쉘 스크립트'
                elif change == 'page': row['sourceLocatorFromBaseline']['pdfPhysicalPages'] = [7]
                else: row['sourceLocatorFromBaseline']['detailPrintedOrdinalRaw'] = '2.'
                self.deny('SUPPLEMENT_MAPPING_BASELINE_MISMATCH')

    def test_b10_failed_retrievals_cannot_be_upgraded_or_erased(self):
        for change in ('status', 'flag', 'erase', 'success', 'url'):
            with self.subTest(change=change):
                self.data = copy.deepcopy(self.original)
                history = self.data['retrievalHistory']
                if change == 'status': history['earlierB10Status'] = 'BODY_READ'
                elif change == 'flag': history['earlierB10StatusPreserved'] = False
                elif change == 'erase': history['currentRetries'] = []
                elif change == 'success': history['currentRetries'][0]['result'] = 'BODY_READ'
                else: history['currentRetries'][0]['url'] = 'https://example.com/'
                self.deny()

    def test_explanatory_finding_is_not_a_lifecycle_promotion(self):
        for field, value in (('finding', 'EXPERT_APPROVED'), ('findingIsLifecycleState', True),
                             ('definitionReviewState', 'SOURCE_VERIFIED'), ('adoptedDefinitionChange', True)):
            with self.subTest(field=field):
                self.data = copy.deepcopy(self.original)
                self.data['definitionComparison'][field] = value
                self.deny()

    def test_every_human_rights_and_canonical_claim_remains_null(self):
        fields = {'expertReviewer', 'expertDecision', 'canonicalConceptId', 'officialExamItemId',
                  'verifiedRightsHolder', 'permissionEvidence', 'allowedReuseActions', 'territory',
                  'expiresOn', 'rightsReviewer', 'decision'}
        for path, value in walk(self.original):
            if path[-1] in fields:
                with self.subTest(path=path):
                    self.data = copy.deepcopy(self.original)
                    set_at(self.data, path, 'claimed:approval')
                    self.deny(':type')

    def test_rights_hold_and_mapping_states_cannot_be_promoted(self):
        replacements = {'rightsStatus': 'AUTHORIZED', 'publicationDecision': 'PUBLISHABLE',
                        'mappingStage': 'EXPERT_APPROVED', 'matchKind': 'EXACT', 'licenseAssessment': 'AUTHORIZED'}
        for path, _ in walk(self.original):
            if path[-1] in replacements:
                with self.subTest(path=path):
                    self.data = copy.deepcopy(self.original)
                    set_at(self.data, path, replacements[path[-1]])
                    self.deny(':const')

    def test_change_counts_and_original_bundle_claims_cannot_be_changed(self):
        for field, value in self.original['changeBoundary'].items():
            with self.subTest(field=field):
                self.data = copy.deepcopy(self.original)
                self.data['changeBoundary'][field] = not value if type(value) is bool else value + 1
                self.deny(':const')
        self.data = copy.deepcopy(self.original)
        self.data['changeBoundary']['canonicalWrites'] = False
        self.deny(':type')

    def test_unknown_approval_and_operational_fields_fail_closed(self):
        for path in (('humanApprovalId',), ('technicalReference', 'officialSourceId'),
                     ('mappingComparisons', 0, 'humanApprovalId'), ('rightsReview', 'rightsEvidenceId')):
            with self.subTest(path=path):
                self.data = copy.deepcopy(self.original)
                set_at(self.data, path, 'claimed:approval')
                self.deny(':additionalProperties')

    def test_required_records_and_shapes_cannot_disappear(self):
        for key in self.original:
            with self.subTest(key=key):
                self.data = copy.deepcopy(self.original)
                del self.data[key]
                self.deny(':required')
        for value in (None, [], 0, 'text'):
            self.assertTrue(validate_supplement(value))

    def test_observation_date_and_copyright_observation_are_pinned(self):
        self.data['checkedOn'] = '2026-10-21'
        self.deny('SUPPLEMENT_OBSERVATION_DATE_CHANGED')
        self.data = copy.deepcopy(self.original)
        self.data['rightsReview']['copyrightNoticeObservation']['namedOrganization'] = 'claimed:holder'
        self.deny('SUPPLEMENT_COPYRIGHT_OBSERVATION_CHANGED')

    def test_cli_success_violation_malformed_and_missing_file(self):
        script = str(ROOT / 'scripts/qnet_supplement_validation.py')
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'supplement.json'
            for value, expected in ((self.original, 0), ({**self.original, 'publicationDecision': 'PUBLISHABLE'}, 1)):
                with self.subTest(expected=expected):
                    path.write_text(json.dumps(value), encoding='utf-8')
                    result = subprocess.run([sys.executable, script, str(path)], cwd=directory, capture_output=True, text=True)
                    self.assertEqual(result.returncode, expected, result.stderr)
            for raw in ('{broken', '{"x":NaN}', '{"x":0,"x":1}'):
                path.write_text(raw, encoding='utf-8')
                result = subprocess.run([sys.executable, script, str(path)], capture_output=True, text=True)
                self.assertEqual(result.returncode, 2)
                self.assertNotIn('Traceback', result.stderr)
            result = subprocess.run([sys.executable, script, str(path) + '.missing'], capture_output=True, text=True)
            self.assertEqual(result.returncode, 2)


if __name__ == '__main__':
    unittest.main()
