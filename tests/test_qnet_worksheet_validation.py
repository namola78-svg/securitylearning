"""Adversarial edits to the unfilled 62-meaning/20-rights review worksheet."""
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
from qnet_supplement_validation import DEFAULT_SUPPLEMENT
from qnet_worksheet_validation import DEFAULT_WORKSHEET, validate_worksheet
from qnet_delegated_validation import pending_view

FIELDS = ('conceptReviewItems', 'mappingReviewItems', 'relationReviewItems', 'boundaryReviewItems', 'rightsReviewItems')


class QnetWorksheetTests(unittest.TestCase):
    def setUp(self):
        self.original = pending_view(load_json(DEFAULT_WORKSHEET))
        self.data = copy.deepcopy(self.original)

    def deny(self, fragment=None, **paths):
        errors = validate_worksheet(self.data, **paths)
        self.assertTrue(errors, 'Invalid empty worksheet passed')
        if fragment:
            self.assertTrue(any(fragment in error for error in errors), errors)

    def test_actual_empty_template_passes_without_writes_or_decisions(self):
        paths = (DEFAULT_INPUT, DEFAULT_SUPPLEMENT, DEFAULT_WORKSHEET)
        before = [p.read_bytes() for p in paths]
        self.assertEqual(validate_worksheet(self.data), [])
        self.assertEqual(self.data, self.original)
        self.assertEqual(before, [p.read_bytes() for p in paths])

    def test_record_reordering_preserves_identity(self):
        for field in FIELDS + ('priorityGroups',):
            self.data[field].reverse()
        self.assertEqual(validate_worksheet(self.data), [])

    def test_editorial_instructions_and_priority_explanation_can_change(self):
        self.data['instructions'].append('편집 검토 설명 추가.')
        self.data['priorityGroups'][0]['reason'] = '순서를 설명하는 편집 메모.'
        self.assertEqual(validate_worksheet(self.data), [])

    def test_item_ids_cannot_be_duplicated_removed_or_renamed(self):
        for field in FIELDS:
            for change in ('duplicate', 'missing', 'renamed'):
                with self.subTest(field=field, change=change):
                    self.data = copy.deepcopy(self.original)
                    rows = self.data[field]
                    if change == 'duplicate': rows[1]['worksheetItemId'] = rows[0]['worksheetItemId']
                    elif change == 'missing': rows.pop()
                    else: rows[0]['worksheetItemId'] += '-new'
                    self.deny()

    def test_reference_namespace_sets_cannot_change(self):
        for field, key in (('conceptReviewItems', 'candidateRef'), ('mappingReviewItems', 'mappingCandidateRef'),
                           ('relationReviewItems', 'relationCandidateRef'), ('boundaryReviewItems', 'boundaryProposalRef')):
            for change in ('unknown', 'duplicate', 'swap'):
                with self.subTest(field=field, change=change):
                    self.data = copy.deepcopy(self.original)
                    rows = self.data[field]
                    if change == 'unknown': rows[0][key] = 'UNKNOWN'
                    elif change == 'duplicate': rows[1][key] = rows[0][key]
                    else: rows[0][key], rows[1][key] = rows[1][key], rows[0][key]
                    self.deny()

    def test_baseline_paths_and_blob_claims_cannot_be_changed(self):
        for key in self.original['baseline']:
            with self.subTest(key=key):
                self.data = copy.deepcopy(self.original)
                self.data['baseline'][key] = 'forged-baseline'
                self.deny(':const')

    def test_actual_core_and_supplement_bytes_are_checked(self):
        with tempfile.TemporaryDirectory() as directory:
            for source, arg in ((DEFAULT_INPUT, 'core_path'), (DEFAULT_SUPPLEMENT, 'supplement_path')):
                with self.subTest(arg=arg):
                    path = Path(directory) / source.name
                    path.write_bytes(source.read_bytes() + b'\n')
                    self.deny(**{arg: path})

    def test_invalid_source_states_cannot_support_a_clean_worksheet(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'supplement.json'
            s = load_json(DEFAULT_SUPPLEMENT)
            s['publicationDecision'] = 'PUBLISHABLE'
            path.write_text(json.dumps(s), encoding='utf-8')
            self.deny('WORKSHEET_SOURCE_INVALID', supplement_path=path)

    def test_copied_concept_definition_scope_alias_and_editorial_links_match(self):
        for key, value in (
            ('baselineDefinitionRevision', 'draft-2'), ('baselineDefinitionText', 'changed definition'),
            ('baselineIncludedScope', ['changed']), ('baselineExcludedScope', ['changed']),
            ('baselineAliasCandidates', ['approved-alias']), ('baselineDuplicateReviewCandidates', []),
            ('editorialOpinionRef', {'reviewRoundId': 'missing', 'candidateRef': 'C11'}),
            ('boundaryProposalRefs', ['BR99']), ('supplementReferences', []),
        ):
            with self.subTest(key=key):
                self.data = copy.deepcopy(self.original)
                index = 9 if key == 'baselineDuplicateReviewCandidates' else 11
                self.data['conceptReviewItems'][index][key] = value
                self.deny('WORKSHEET_BASELINE_MISMATCH')

    def test_mapping_copy_must_match_edition_locator_interval_and_hash(self):
        for key, value in (('candidateRef', 'C02'), ('sourceId', 'qnet-info-process-engineer-2027-2029'),
                           ('effectiveStartInclusive', '2025-01-01'), ('effectiveEndInclusive', '2027-01-01'),
                           ('sourceSha256FromBaseline', '0' * 64)):
            with self.subTest(key=key):
                self.data = copy.deepcopy(self.original)
                self.data['mappingReviewItems'][0][key] = value
                self.deny('WORKSHEET_BASELINE_MISMATCH')
        self.data = copy.deepcopy(self.original)
        self.data['mappingReviewItems'][19]['sourceLocatorFromBaseline']['detailPrintedOrdinalRaw'] = '1.'
        self.deny('WORKSHEET_BASELINE_MISMATCH')

    def test_relation_orientation_and_type_copies_cannot_change(self):
        for key, value in (('sourceCandidateRef', 'C04'), ('targetCandidateRef', 'C05'),
                           ('proposedRelationTypeFromBaseline', 'related')):
            with self.subTest(key=key):
                self.data = copy.deepcopy(self.original)
                self.data['relationReviewItems'][0][key] = value
                self.deny('WORKSHEET_BASELINE_MISMATCH')

    def test_boundary_option_and_affected_evidence_copies_are_preserved(self):
        for key, value in (('candidateRef', 'C10'), ('proposalKind', 'SCOPE_ALTERNATIVES'),
                           ('optionRefs', ['BR01-B']), ('affectedMappingRefs', []),
                           ('affectedRelationRefs', []), ('unresolvedScopesFromBaseline', ['changed'])):
            with self.subTest(key=key):
                self.data = copy.deepcopy(self.original)
                index = 1 if key == 'affectedRelationRefs' else 0
                self.data['boundaryReviewItems'][index][key] = value
                self.deny('WORKSHEET_BASELINE_MISMATCH')

    def test_rights_subjects_and_origin_metadata_cannot_be_swapped(self):
        for index in (0, 2, 17, 19):
            for key, value in (('rightsSubjectRef', 'B18'), ('sourceUrl', 'https://example.com/'),
                               ('sourcePinpoint', 'unread section'), ('metadataOrigin', 'OFFICIAL_PERMISSION'),
                               ('workVersionFromBaseline', 'changed')):
                if index == 19 and key == 'rightsSubjectRef': continue
                with self.subTest(index=index, key=key):
                    self.data = copy.deepcopy(self.original)
                    self.data['rightsReviewItems'][index][key] = value
                    self.deny('WORKSHEET_BASELINE_MISMATCH')
        self.data = copy.deepcopy(self.original)
        self.data['rightsReviewItems'][18]['workVersionFromBaseline']['volume'] = True
        self.deny('WORKSHEET_BASELINE_MISMATCH')

    def test_c16_and_m38_cannot_repeat_or_disappear_in_priority_partition(self):
        for key, value in (('candidateRefs', 'C16'), ('mappingCandidateRefs', 'M38')):
            with self.subTest(key=key):
                self.data = copy.deepcopy(self.original)
                self.data['priorityGroups'][0][key].append(value)
                self.deny('WORKSHEET_PRIORITY_PARTITION_CHANGED')
                self.data = copy.deepcopy(self.original)
                self.data['priorityGroups'][-1][key].remove(value)
                self.deny('WORKSHEET_PRIORITY_PARTITION_CHANGED')

    def test_priority_group_identity_and_assignment_are_preserved(self):
        self.data['priorityGroups'][0]['priorityGroupId'] = 'P02'
        self.deny('DUPLICATE_PRIORITY_GROUP_ID')
        self.data = copy.deepcopy(self.original)
        a, b = self.data['priorityGroups'][:2]
        a['candidateRefs'][0], b['candidateRefs'][0] = b['candidateRefs'][0], a['candidateRefs'][0]
        self.deny('WORKSHEET_PRIORITY_BINDING_CHANGED')

    def test_all_human_review_fields_remain_empty(self):
        for field in FIELDS:
            for key, value in self.original[field][0]['humanReview'].items():
                with self.subTest(field=field, key=key):
                    self.data = copy.deepcopy(self.original)
                    self.data[field][0]['humanReview'][key] = ['claimed:evidence'] if isinstance(value, list) else 'claimed:human-review'
                    self.deny()

    def test_all_other_blank_decision_id_scope_and_permission_fields_stay_null(self):
        for field in FIELDS:
            for key, value in self.original[field][0].items():
                if value is None:
                    with self.subTest(field=field, key=key):
                        self.data = copy.deepcopy(self.original)
                        self.data[field][0][key] = 'claimed:decision-or-permission'
                        self.deny(':type')
        for key in self.original['rightsReviewItems'][0]['allowedActions']:
            with self.subTest(action=key):
                self.data = copy.deepcopy(self.original)
                self.data['rightsReviewItems'][0]['allowedActions'][key] = True
                self.deny(':type')

    def test_states_counts_vocabulary_and_publication_flags_cannot_claim_completion(self):
        for field in FIELDS:
            self.data = copy.deepcopy(self.original)
            self.data[field][0]['worksheetStatus'] = 'APPROVED'
            self.deny(':const')
        for key, value in self.original['completionSnapshot'].items():
            self.data = copy.deepcopy(self.original)
            self.data['completionSnapshot'][key] = value + 1
            self.deny(':const')
        for key, value in self.original['publicationBoundary'].items():
            self.data = copy.deepcopy(self.original)
            self.data['publicationBoundary'][key] = not value if type(value) is bool else 'PUBLISHABLE'
            self.deny(':const')
        for key, value in (('decisionVocabularyIsLifecycle', True), ('canonicalWrites', 1), ('mappingPromotions', True)):
            self.data = copy.deepcopy(self.original); self.data[key] = value; self.deny()
        self.data = copy.deepcopy(self.original)
        self.data['decisionVocabulary']['concept'].append('EXPERT_APPROVED')
        self.deny(':const')
        self.data = copy.deepcopy(self.original)
        self.data['rightsReviewItems'][0]['currentRightsStatus'] = 'AUTHORIZED'
        self.deny(':const')
        self.data = copy.deepcopy(self.original)
        self.data['boundaryReviewItems'][0]['adopted'] = True
        self.deny(':const')

    def test_unknown_fields_missing_records_and_malformed_shapes_fail_closed(self):
        self.data['humanApprovalId'] = 'claimed:approval'
        self.deny(':additionalProperties')
        for key in self.original:
            with self.subTest(key=key):
                self.data = copy.deepcopy(self.original); del self.data[key]; self.deny(':required')
        for value in (None, [], 0, 'text'):
            self.assertTrue(validate_worksheet(value))

    def test_cli_valid_invalid_malformed_and_missing_source(self):
        script = str(ROOT / 'scripts/qnet_worksheet_validation.py')
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'worksheet.json'
            for value, expected in ((self.original, 0), ({**self.original, 'canonicalWrites': 1}, 1)):
                path.write_text(json.dumps(value), encoding='utf-8')
                result = subprocess.run([sys.executable, script, str(path), '--mode', 'empty'], cwd=directory, capture_output=True, text=True)
                self.assertEqual(result.returncode, expected, result.stderr)
            for raw in ('{broken', '{"x":NaN}', '{"x":0,"x":1}'):
                path.write_text(raw, encoding='utf-8')
                result = subprocess.run([sys.executable, script, str(path), '--mode', 'empty'], capture_output=True, text=True)
                self.assertEqual(result.returncode, 2)
            path.write_text(json.dumps(self.original), encoding='utf-8')
            result = subprocess.run([sys.executable, script, str(path), '--mode', 'empty', '--bundle', str(path) + '.missing'], capture_output=True, text=True)
            self.assertEqual(result.returncode, 2)
            self.assertNotIn('Traceback', result.stderr)


if __name__ == '__main__':
    unittest.main()
