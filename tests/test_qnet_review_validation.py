"""Adversarial edits to the actual PR #3 review bundle, never production data."""
import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from qnet_review_validation import DEFAULT_INPUT, load_json, validate_review


def walk(value, path=()):
    if isinstance(value, dict):
        for key, child in value.items():
            yield path + (key,), child
            yield from walk(child, path + (key,))
    elif isinstance(value, list):
        for i, child in enumerate(value):
            yield from walk(child, path + (i,))


def set_at(data, path, value):
    parent = data
    for part in path[:-1]:
        parent = parent[part]
    parent[path[-1]] = value


class QnetReviewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.original = load_json(DEFAULT_INPUT)

    def setUp(self):
        self.data = copy.deepcopy(self.original)

    def deny(self, fragment=None):
        errors = validate_review(self.data)
        self.assertTrue(errors, 'Dangerous edit passed')
        if fragment:
            self.assertTrue(any(fragment in error for error in errors), errors)

    def test_actual_bundle_passes_without_mutation_or_file_write(self):
        before = DEFAULT_INPUT.read_bytes()
        snapshot = copy.deepcopy(self.data)
        self.assertEqual(validate_review(self.data), [])
        self.assertEqual(self.data, snapshot)
        self.assertEqual(DEFAULT_INPUT.read_bytes(), before)

    def test_editorial_definition_scope_and_comparison_edits_remain_possible(self):
        self.data['conceptCandidates'][0]['definitionKo'] = '검토자가 수정한 정의 초안.'
        self.data['conceptCandidates'][0]['includedScope'].append('새 범위 제안')
        self.data['conceptCandidates'][0]['definitionRevision'] = 'draft-2-proposed'
        self.data['mappingCandidates'][0]['scopeComparisonNote'] = '연결 범위의 추가 검토 질문.'
        self.assertEqual(validate_review(self.data), [])

    def test_order_is_not_identity(self):
        for field in ('conceptCandidates', 'mappingCandidates', 'conceptRelationCandidates',
                      'officialSources', 'technicalDefinitionReferences'):
            self.data[field].reverse()
        self.assertEqual(validate_review(self.data), [])

    def test_duplicate_ids_in_all_namespaces(self):
        for field, key in (
            ('conceptCandidates', 'candidateId'), ('mappingCandidates', 'mappingCandidateId'),
            ('conceptRelationCandidates', 'relationCandidateId'), ('officialSources', 'sourceId'),
            ('technicalDefinitionReferences', 'basisId'),
        ):
            with self.subTest(field=field):
                self.data = copy.deepcopy(self.original)
                self.data[field][1][key] = self.data[field][0][key]
                self.deny('DUPLICATE_')

    def test_renamed_missing_and_extra_ids_in_all_namespaces(self):
        for field, key in (
            ('conceptCandidates', 'candidateId'), ('mappingCandidates', 'mappingCandidateId'),
            ('conceptRelationCandidates', 'relationCandidateId'), ('officialSources', 'sourceId'),
            ('technicalDefinitionReferences', 'basisId'),
        ):
            for edit in ('rename', 'remove', 'add'):
                with self.subTest(field=field, edit=edit):
                    self.data = copy.deepcopy(self.original)
                    rows = self.data[field]
                    if edit == 'rename':
                        rows[0][key] += '-new'
                    elif edit == 'remove':
                        rows.pop()
                    else:
                        row = copy.deepcopy(rows[0]); row[key] += '-new'; rows.append(row)
                    self.deny()

    def test_swapping_valid_concept_ids_does_not_transfer_identity(self):
        a, b = self.data['conceptCandidates'][:2]
        a['candidateId'], b['candidateId'] = b['candidateId'], a['candidateId']
        self.deny('CONCEPT_IDENTITY_CHANGED')

    def test_mapping_cannot_silently_rebind_to_another_valid_concept_or_edition(self):
        for field, value in (('candidateConceptRef', 'C16'), ('sourceId', 'qnet-info-process-engineer-2027-2029')):
            with self.subTest(field=field):
                self.data = copy.deepcopy(self.original)
                self.data['mappingCandidates'][0][field] = value
                self.deny('MAPPING_IDENTITY_CHANGED')

    def test_dangling_mapping_concept_and_source(self):
        for field, value, code in (
            ('candidateConceptRef', 'C99', 'DANGLING_CONCEPT_REFERENCE'),
            ('sourceId', 'qnet-missing', 'DANGLING_OFFICIAL_SOURCE_REFERENCE'),
            ('sourceId', 'B01', 'DANGLING_OFFICIAL_SOURCE_REFERENCE'),
        ):
            with self.subTest(field=field, value=value):
                self.data = copy.deepcopy(self.original)
                self.data['mappingCandidates'][0][field] = value
                self.deny(code)

    def test_definition_basis_must_reference_technical_material_not_official_document(self):
        for value in ('B99', 'qnet-info-process-engineer-2026'):
            with self.subTest(value=value):
                self.data = copy.deepcopy(self.original)
                self.data['conceptCandidates'][0]['definitionBasisIds'] = [value]
                self.deny('DANGLING_BASIS_REFERENCE')

    def test_existing_demo_reference_is_not_a_new_canonical_id(self):
        self.data['conceptCandidates'][9]['duplicateReviewCandidates'][0]['existingId'] = 'concept:unknown'
        self.deny('DANGLING_EXISTING_CONCEPT_REFERENCE')

    def test_relation_endpoints_missing_reversed_or_rebound(self):
        for field, value, code in (
            ('sourceCandidateRef', 'C99', 'DANGLING_CONCEPT_REFERENCE'),
            ('targetCandidateRef', 'C99', 'DANGLING_CONCEPT_REFERENCE'),
            ('sourceCandidateRef', 'C06', 'RELATION_DIRECTION_REVIEW_REQUIRED'),
            ('targetCandidateRef', 'C05', 'RELATION_DIRECTION_REVIEW_REQUIRED'),
        ):
            with self.subTest(field=field, value=value):
                self.data = copy.deepcopy(self.original)
                self.data['conceptRelationCandidates'][0][field] = value
                self.deny(code)
        self.data = copy.deepcopy(self.original)
        row = self.data['conceptRelationCandidates'][0]
        row['sourceCandidateRef'], row['targetCandidateRef'] = row['targetCandidateRef'], row['sourceCandidateRef']
        self.deny('RELATION_DIRECTION_REVIEW_REQUIRED')

    def test_relation_type_change_and_cycle_fail(self):
        self.data['conceptRelationCandidates'][0]['proposedRelationType'] = 'related'
        self.deny('RELATION_TYPE_CHANGED')
        self.data = copy.deepcopy(self.original)
        self.data['conceptRelationCandidates'][1].update(sourceCandidateRef='C04', targetCandidateRef='C05')
        self.deny('PROPOSED_HIERARCHY_CYCLE')

    def test_each_source_period_and_exclusive_end_is_pinned(self):
        for index in range(2):
            for field, value in (
                ('effectiveStartInclusive', '2025-01-01'),
                ('effectiveEndInclusive', '2030-01-01'),
                ('canonicalEndExclusiveProposal', '2026-12-31'),
            ):
                with self.subTest(index=index, field=field):
                    self.data = copy.deepcopy(self.original)
                    self.data['officialSources'][index][field] = value
                    self.deny('SOURCE_IDENTITY_OR_PERIOD_CHANGED')

    def test_reversed_interval_overlap_and_inclusive_off_by_one(self):
        for change, code in (
            ({'effectiveStartInclusive': '2027-01-02'}, 'INVALID_SOURCE_INTERVAL'),
            ({'effectiveEndInclusive': '2027-01-01', 'canonicalEndExclusiveProposal': '2027-01-02'}, 'SOURCE_INTERVAL_OVERLAP'),
            ({'canonicalEndExclusiveProposal': '2026-12-31'}, 'INVALID_SOURCE_INTERVAL'),
        ):
            with self.subTest(change=change):
                self.data = copy.deepcopy(self.original)
                self.data['officialSources'][0].update(change)
                self.deny(code)

    def test_invalid_calendar_dates_and_non_iso_dates_fail_without_exception(self):
        for value in ('2026-02-30', '20261020', '2026-W01-1', '0000-01-01', 'not-a-date'):
            with self.subTest(value=value):
                self.data = copy.deepcopy(self.original)
                self.data['officialSources'][0]['effectiveStartInclusive'] = value
                self.deny()

    def test_future_edition_is_reviewable_without_claiming_it_is_current(self):
        self.assertEqual(self.data['officialSources'][1]['effectiveStartInclusive'], '2027-01-01')
        self.assertEqual(validate_review(self.data), [])

    def test_official_document_identity_is_not_interchangeable(self):
        for field, value in (('reportId', 1453), ('pages', 23), ('sha256', '0' * 64),
                             ('url', 'https://example.com/'), ('version', '2027-2029')):
            with self.subTest(field=field):
                self.data = copy.deepcopy(self.original)
                self.data['officialSources'][0][field] = value
                self.deny('SOURCE_IDENTITY_OR_PERIOD_CHANGED')

    def test_pages_must_be_positive_integer_unique_and_within_edition(self):
        for value in ([0], [-1], [True], [1.0], ['1'], [1, 1], [], [25]):
            with self.subTest(value=value):
                self.data = copy.deepcopy(self.original)
                self.data['mappingCandidates'][0]['sourceLocator']['pdfPhysicalPages'] = value
                self.deny()

    def test_extracted_row_page_must_belong_to_locator(self):
        self.data['mappingCandidates'][0]['sourceLocator']['extractedLeafTableRows'][0]['page'] = 2
        self.deny('EXTRACTED_ROW_OUTSIDE_LOCATOR_PAGES')

    def test_raw_numbering_is_not_automatically_normalized(self):
        # 2026 prints ordinal 1 twice; 2027 removes one ordinal entirely.
        for index, value in ((10, '2.'), (19, '1.')):
            with self.subTest(index=index):
                self.data = copy.deepcopy(self.original)
                self.data['mappingCandidates'][index]['sourceLocator']['detailPrintedOrdinalRaw'] = value
                self.deny('MAPPING_IDENTITY_CHANGED')

    def test_unverified_and_partial_technical_material_cannot_be_upgraded(self):
        for index in (9, 14, 15, 16):
            with self.subTest(index=index):
                self.data = copy.deepcopy(self.original)
                self.data['technicalDefinitionReferences'][index]['inspectionStatus'] = 'BODY_READ'
                self.deny('TECHNICAL_REFERENCE_PROVENANCE_CHANGED')

    def test_technical_reference_url_and_excerpt_extent_are_pinned(self):
        self.data['technicalDefinitionReferences'][0]['url'] = 'https://example.com/replacement'
        self.deny('TECHNICAL_REFERENCE_PROVENANCE_CHANGED')
        self.data = copy.deepcopy(self.original)
        self.data['technicalDefinitionReferences'][16]['publicationMetadata']['pdfPhysicalPages'] = 28
        self.deny('TECHNICAL_REFERENCE_PROVENANCE_CHANGED')

    def test_every_review_state_is_fixed_at_proposed(self):
        keys = {'definitionReviewState', 'mappingStage', 'reviewState', 'state'}
        for path, value in walk(self.original):
            if path[-1] in keys and value == 'PROPOSED':
                for promoted in ('SOURCE_VERIFIED', 'EXPERT_APPROVED', 'PUBLISHABLE'):
                    with self.subTest(path=path, promoted=promoted):
                        self.data = copy.deepcopy(self.original)
                        set_at(self.data, path, promoted)
                        self.deny(':const')

    def test_no_exact_match_or_duplicate_merge_decision(self):
        self.data['mappingCandidates'][0]['matchKind'] = 'EXACT'
        self.deny(':const')
        self.data = copy.deepcopy(self.original)
        self.data['conceptCandidates'][9]['duplicateReviewCandidates'][0]['decision'] = 'SAME_AS'
        self.deny(':const')

    def test_each_rights_and_publication_decision_stays_unknown_hold(self):
        for path, value in walk(self.original):
            if path[-1] in ('rightsStatus', 'publicationDecision'):
                with self.subTest(path=path):
                    self.data = copy.deepcopy(self.original)
                    set_at(self.data, path, 'AUTHORIZED' if value == 'UNKNOWN' else 'PUBLISHABLE')
                    self.deny(':const')

    def test_no_claimed_human_approval_or_canonical_id_anywhere(self):
        keys = {'canonicalConceptId', 'officialExamItemId', 'expertReviewer', 'expertDecision',
                'humanExpertReviewer', 'humanExpertDecision'}
        for path, _ in walk(self.original):
            if path[-1] in keys:
                with self.subTest(path=path):
                    self.data = copy.deepcopy(self.original)
                    set_at(self.data, path, 'claimed:approval-or-id')
                    self.deny(':type')

    def test_official_mapping_and_canonical_write_counters_cannot_change(self):
        for path, value in walk(self.original):
            if path[-1] in ('canonicalWrites', 'officialMappingsCreated', 'mappingPromotions'):
                for replacement in (1, True, False, 0.0, '0'):
                    with self.subTest(path=path, replacement=replacement):
                        self.data = copy.deepcopy(self.original)
                        set_at(self.data, path, replacement)
                        self.deny()

    def test_unknown_import_approval_and_operational_fields_fail_closed(self):
        for path, value in (
            (('officialMappings',), [{'officialExamItemId': 'exam:claimed'}]),
            (('mappingCandidates', 0, 'humanApprovalId'), 'claimed:approval'),
            (('mappingCandidates', 0, 'rightsStatus'), 'AUTHORIZED'),
            (('conceptCandidates', 0, 'dataLane'), 'OPERATIONAL'),
            (('conceptCandidates', 0, 'validFrom'), '2026-01-01'),
            (('dtoType',), 'Concept'), (('schemaVersion',), '1'),
        ):
            with self.subTest(path=path):
                self.data = copy.deepcopy(self.original)
                set_at(self.data, path, value)
                self.deny(':additionalProperties')

    def test_missing_guard_fields_do_not_default_to_safe(self):
        for key in ('canonicalWrites', 'officialMappingsCreated', 'rightsStatus', 'publicationDecision'):
            with self.subTest(key=key):
                self.data = copy.deepcopy(self.original)
                del self.data[key]
                self.deny(':required')

    def test_malformed_shapes_fail_closed_without_traceback(self):
        for invalid in (None, [], 'text', 0):
            with self.subTest(invalid=invalid):
                self.assertTrue(validate_review(invalid))
        for field in ('conceptCandidates', 'mappingCandidates', 'officialSources', 'editorialReviewRounds'):
            for invalid in (None, {}, [None], [{'candidateId': []}]):
                with self.subTest(field=field, invalid=invalid):
                    self.data = copy.deepcopy(self.original)
                    self.data[field] = invalid
                    self.deny()

    def test_editorial_references_missing_and_cross_candidate_fail(self):
        for key, value, code in (
            ('candidateRef', 'C99', 'IDENTIFIER_SET_CHANGED'),
            ('additionalBasisIds', ['B99'], 'DANGLING_BASIS_REFERENCE'),
            ('mappingCandidateRefs', ['M99'], 'DANGLING_MAPPING_REFERENCE'),
            ('boundaryProposalRefs', ['BR99'], 'DANGLING_BOUNDARY_REFERENCE'),
            ('mappingCandidateRefs', ['M02'], 'EDITORIAL_MAPPING_SCOPE_MISMATCH'),
            ('boundaryProposalRefs', ['BR01'], 'EDITORIAL_BOUNDARY_SCOPE_MISMATCH'),
        ):
            with self.subTest(key=key, value=value):
                self.data = copy.deepcopy(self.original)
                self.data['editorialReviewRounds'][0]['records'][0][key] = value
                self.deny(code)

    def test_editorial_and_boundary_duplicate_missing_or_new_ids_fail(self):
        for field, key in (('records', 'candidateRef'), ('boundaryProposals', 'proposalId')):
            for mode in ('duplicate', 'missing', 'new'):
                with self.subTest(field=field, mode=mode):
                    self.data = copy.deepcopy(self.original)
                    rows = self.data['editorialReviewRounds'][0][field]
                    if mode == 'duplicate': rows[1][key] = rows[0][key]
                    elif mode == 'missing': rows.pop()
                    else: rows[0][key] += '-new'
                    self.deny()
        self.data = copy.deepcopy(self.original)
        self.data['editorialReviewRounds'][0]['boundaryProposals'][0]['options'][1]['optionId'] = 'BR01-A'
        self.deny('DUPLICATE_OPTION_ID')

    def test_boundary_references_and_context_pages_fail_closed(self):
        for key, value, code in (
            ('candidateRef', 'C99', 'DANGLING_CONCEPT_REFERENCE'),
            ('mappingCandidateRefs', ['M99'], 'DANGLING_MAPPING_REFERENCE'),
            ('mappingCandidateRefs', ['M02'], 'BOUNDARY_MAPPING_SCOPE_MISMATCH'),
            ('relationCandidateRefs', ['R99'], 'DANGLING_RELATION_REFERENCE'),
            ('relationCandidateRefs', ['R01'], 'BOUNDARY_RELATION_SCOPE_MISMATCH'),
        ):
            with self.subTest(key=key):
                self.data = copy.deepcopy(self.original)
                self.data['editorialReviewRounds'][0]['boundaryProposals'][0][key] = value
                self.deny(code)
        self.data = copy.deepcopy(self.original)
        b = self.data['editorialReviewRounds'][0]['boundaryProposals'][2]
        b['contextOnlySourceLocators'][0]['pdfPhysicalPages'] = [25]
        self.deny('SOURCE_PAGE_OUT_OF_RANGE')
        self.data = copy.deepcopy(self.original)
        b = self.data['editorialReviewRounds'][0]['boundaryProposals'][0]
        b['options'][0]['basisIds'] = ['qnet-info-process-engineer-2026']
        self.deny('DANGLING_BASIS_REFERENCE')

    def test_unadopted_alternatives_and_replacement_stay_unadopted(self):
        for path, value in walk(self.original):
            if path[-1] == 'adopted':
                with self.subTest(path=path):
                    self.data = copy.deepcopy(self.original)
                    set_at(self.data, path, True)
                    self.deny(':const')
        self.data = copy.deepcopy(self.original)
        self.data['editorialReviewRounds'][0]['boundaryProposals'][0]['decision'] = 'APPROVED'
        self.deny(':const')

    def test_failed_retrieval_cannot_be_removed_or_claimed_as_body_read(self):
        self.data['editorialReviewRounds'][0]['failedRetrievalAttempts'].pop()
        self.deny('FAILED_RETRIEVAL_PROVENANCE_CHANGED')
        self.data = copy.deepcopy(self.original)
        self.data['editorialReviewRounds'][0]['failedRetrievalAttempts'][0]['result'] = 'BODY_READ'
        self.deny(':enum')

    def test_inspected_pinpoints_and_inspection_date_are_provenance(self):
        for index, field, value in (
            (0, 'pinpoint', 'Unverified replacement section'),
            (0, 'checkedOn', '2026-10-21'),
            (6, 'additionalInspectedPinpoints', ['Unverified section']),
            (6, 'additionalInspectedPinpoints', None),
        ):
            with self.subTest(field=field, value=value):
                self.data = copy.deepcopy(self.original)
                row = self.data['technicalDefinitionReferences'][index]
                if value is None:
                    del row[field]
                else:
                    row[field] = value
                self.deny('TECHNICAL_REFERENCE_PROVENANCE_CHANGED')

    def test_context_locator_cannot_silently_switch_to_a_valid_other_edition(self):
        row = self.data['editorialReviewRounds'][0]['boundaryProposals'][2]
        row['contextOnlySourceLocators'][0]['sourceId'] = 'qnet-info-process-engineer-2027-2029'
        self.deny('CONTEXT_SOURCE_EVIDENCE_CHANGED')

    def test_context_evidence_cannot_disappear_or_change_within_page_range(self):
        for change in ('remove', 'page', 'detail'):
            with self.subTest(change=change):
                self.data = copy.deepcopy(self.original)
                row = self.data['editorialReviewRounds'][0]['boundaryProposals'][2]
                if change == 'remove':
                    del row['contextOnlySourceLocators']
                elif change == 'page':
                    row['contextOnlySourceLocators'][0]['pdfPhysicalPages'] = [1]
                else:
                    row['contextOnlySourceLocators'][0]['detail'] = '다른 항목'
                self.deny('CONTEXT_SOURCE_EVIDENCE_CHANGED')

    def test_unadopted_replacement_record_cannot_disappear_or_move(self):
        for change in ('remove', 'move', 'copy'):
            with self.subTest(change=change):
                self.data = copy.deepcopy(self.original)
                records = self.data['editorialReviewRounds'][0]['records']
                if change == 'remove':
                    del records[9]['proposedReplacementDefinition']
                elif change == 'move':
                    records[0]['proposedReplacementDefinition'] = records[9].pop('proposedReplacementDefinition')
                else:
                    records[0]['proposedReplacementDefinition'] = copy.deepcopy(records[9]['proposedReplacementDefinition'])
                self.deny('REPLACEMENT_DEFINITION_RECORDS_CHANGED')

    def test_bundle_and_editorial_baseline_provenance_is_pinned(self):
        for path, replacement, code in (
            (('snapshotCommit',), '0' * 40, 'BUNDLE_PROVENANCE_CHANGED'),
            (('createdOn',), '2026-10-21', 'BUNDLE_PROVENANCE_CHANGED'),
            (('editorialReviewRounds', 0, 'baselineCommit'), '0' * 40, 'EDITORIAL_PROVENANCE_CHANGED'),
            (('editorialReviewRounds', 0, 'checkedOn'), '2026-10-21', 'EDITORIAL_PROVENANCE_CHANGED'),
        ):
            with self.subTest(path=path):
                self.data = copy.deepcopy(self.original)
                set_at(self.data, path, replacement)
                self.deny(code)

    def test_valid_option_ids_cannot_be_swapped_or_relabelled(self):
        for change in ('swap', 'label'):
            with self.subTest(change=change):
                self.data = copy.deepcopy(self.original)
                options = self.data['editorialReviewRounds'][0]['boundaryProposals'][0]['options']
                if change == 'swap':
                    options[0]['optionId'], options[1]['optionId'] = options[1]['optionId'], options[0]['optionId']
                else:
                    options[0]['labelKo'] = '다른 대안'
                self.deny('OPTION_IDENTITY_CHANGED')

    def test_boundary_kind_and_evidence_links_cannot_silently_disappear(self):
        for key, replacement, code in (
            ('kind', 'SCOPE_ALTERNATIVES', 'BOUNDARY_KIND_CHANGED'),
            ('mappingCandidateRefs', [], 'BOUNDARY_EVIDENCE_LINKS_CHANGED'),
            ('relationCandidateRefs', [], 'BOUNDARY_EVIDENCE_LINKS_CHANGED'),
        ):
            with self.subTest(key=key):
                self.data = copy.deepcopy(self.original)
                row = self.data['editorialReviewRounds'][0]['boundaryProposals'][1]
                row[key] = replacement
                self.deny(code)

    def test_alternative_definition_and_editorial_prose_remain_editable(self):
        review = self.data['editorialReviewRounds'][0]
        review['records'][9]['proposedReplacementDefinition']['textKo'] = '수정된 미채택 대체 정의.'
        review['boundaryProposals'][0]['options'][0]['definitionKo'] = '추가 검토를 위한 하위안 정의.'
        review['records'][0]['reason'] = '수정된 편집 검토 이유.'
        self.assertEqual(validate_review(self.data), [])

    def test_cli_valid_invalid_and_malformed_exit_codes(self):
        script = str(ROOT / 'scripts/qnet_review_validation.py')
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'candidate.json'
            for value, expected in ((self.original, 0), ({**self.original, 'officialMappingsCreated': 1}, 1)):
                with self.subTest(expected=expected):
                    path.write_text(json.dumps(value), encoding='utf-8')
                    before = path.read_bytes()
                    result = subprocess.run([sys.executable, script, str(path)], capture_output=True, text=True, cwd=directory)
                    self.assertEqual(result.returncode, expected, result.stderr)
                    self.assertEqual(path.read_bytes(), before)
            for raw in ('{"canonicalWrites":0,"canonicalWrites":1}', '{broken', '{"x":NaN}', '{"x":Infinity}'):
                with self.subTest(raw=raw):
                    path.write_text(raw, encoding='utf-8')
                    result = subprocess.run([sys.executable, script, str(path)], capture_output=True, text=True)
                    self.assertEqual(result.returncode, 2, result.stderr)
                    self.assertNotIn('Traceback', result.stderr)
            result = subprocess.run([sys.executable, script, str(path) + '.missing'], capture_output=True, text=True)
            self.assertEqual(result.returncode, 2)


if __name__ == '__main__':
    unittest.main()
