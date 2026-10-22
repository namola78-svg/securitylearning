"""Body comparison, semantic resolution, approval and byte capture stay independent."""
import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from integration_contract_validation import schema_errors
from qnet_review_validation import load_json
from qnet_revision_validation import validate_revision
from qnet_recorded_snapshot_validation import (
    BASELINE_REVISION as DEFAULT_REVISION, DEFAULT_RECOMPARISON, TARGETS, validate_recomparison,
)


class RecomparisonTests(unittest.TestCase):
    def setUp(self):
        self.original = load_json(DEFAULT_RECOMPARISON)
        self.data = copy.deepcopy(self.original)

    def deny(self, fragment=None, **paths):
        errors = validate_recomparison(self.data, **paths)
        self.assertTrue(errors, 'Invalid comparison passed')
        if fragment:
            self.assertTrue(any(fragment in e for e in errors), errors)

    def current(self, mid='M03'):
        return next(r for r in self.data['sourceBodyRecomparisonRounds'][0]['records'] if r['mappingCandidateRef'] == mid)

    def mapping(self, mid='M03'):
        return next(r for r in self.data['mappingCandidates'] if r['mappingCandidateId'] == mid)

    def test_current_and_historical_source_pass_without_mutation(self):
        before = DEFAULT_RECOMPARISON.read_bytes(), DEFAULT_REVISION.read_bytes()
        self.assertEqual(validate_recomparison(self.data), [])
        self.assertEqual(self.data, self.original)
        self.assertEqual(before, (DEFAULT_RECOMPARISON.read_bytes(), DEFAULT_REVISION.read_bytes()))
        self.assertEqual(validate_revision(load_json(DEFAULT_REVISION)), [])
        self.assertTrue(validate_revision(self.data), 'Legacy gate must not drop new fields')

    def test_comparison_gate_requires_all_extensions_and_cannot_downgrade_to_legacy(self):
        self.assertTrue(validate_recomparison(load_json(DEFAULT_REVISION)))
        for key in ('scopeRecomparisonRounds', 'sourceBodyRecomparisonRounds', 'currentInspectionSummary'):
            self.data = copy.deepcopy(self.original)
            del self.data[key]
            self.deny(':required')

    def test_max_items_engine_checks_bounds_and_strict_integer_types(self):
        spec = {'type': 'array', 'items': {'type': 'integer'}, 'minItems': 1, 'maxItems': 2}
        self.assertEqual(schema_errors([1, 2], spec), [])
        self.assertIn('$:maxItems', schema_errors([1, 2, 3], spec))
        self.assertTrue(schema_errors([True], spec))

    def test_additional_round_cannot_be_ignored_after_first_round(self):
        for key in ('scopeRecomparisonRounds', 'sourceBodyRecomparisonRounds'):
            self.data = copy.deepcopy(self.original)
            extra = copy.deepcopy(self.data[key][0])
            extra['limits'].append('another recorded limit')
            self.data[key].append(extra)
            self.deny(':maxItems')

    def test_duplicate_missing_unknown_comparison_identifiers_fail_in_both_rounds(self):
        for field in ('scopeRecomparisonRounds', 'sourceBodyRecomparisonRounds'):
            for change in ('missing', 'duplicate', 'unknown'):
                with self.subTest(field=field, change=change):
                    self.data = copy.deepcopy(self.original)
                    rows = self.data[field][0]['records']
                    if change == 'missing': rows.pop()
                    elif change == 'duplicate': rows[1]['mappingCandidateRef'] = rows[0]['mappingCandidateRef']
                    else: rows[0]['mappingCandidateRef'] = 'M01'
                    self.deny()

    def test_every_record_and_round_cannot_impersonate_human_or_canonical_approval(self):
        for field in ('scopeRecomparisonRounds', 'sourceBodyRecomparisonRounds'):
            for index in range(-1, 10):
                for key, value in (('judgmentAuthor', '이기영'), ('method', 'HUMAN_EXPERT_REVIEW'),
                                   ('isHumanPersonalAttestation', True), ('isCanonicalApproval', True)):
                    self.data = copy.deepcopy(self.original)
                    round_ = self.data[field][0]
                    target = round_ if index == -1 else round_['records'][index]
                    target[key] = value
                    self.deny(':const')

    def test_current_annotations_cannot_hide_approval_when_projected(self):
        for mid in sorted(TARGETS):
            for key, value in (('isHumanPersonalAttestation', True), ('isCanonicalApproval', True),
                               ('canonicalMappingCreated', True), ('editorialDisposition', 'EXPERT_APPROVED'),
                               ('revisedScopeComparisonCompleted', False)):
                self.data = copy.deepcopy(self.original)
                self.mapping(mid)['revisionAssessment'][key] = value
                self.deny()

    def test_current_and_previous_pointers_must_resolve_to_same_row(self):
        for key in ('latestLimitedComparisonRef', 'latestSourceBodyComparisonRef'):
            for target in ('M08', 'M99'):
                self.data = copy.deepcopy(self.original)
                self.mapping()['revisionAssessment'][key]['mappingCandidateRef'] = target
                self.deny('BINDING_MISMATCH')
        self.data = copy.deepcopy(self.original)
        self.current()['previousLimitedComparisonRoundRef'] = 'unknown'
        self.deny(':const')

    def test_required_annotation_pointers_and_completion_meaning_cannot_disappear(self):
        for key in ('latestLimitedComparisonRef', 'latestSourceBodyComparisonRef', 'revisedScopeComparisonMeaning'):
            self.data = copy.deepcopy(self.original)
            self.mapping()['revisionAssessment'].pop(key)
            self.deny('BINDING_MISMATCH')

    def test_other_28_mappings_cannot_gain_a_comparison_or_completion_flag(self):
        for key, value in (('revisedScopeComparisonCompleted', True),
                           ('latestSourceBodyComparisonRef', {'reviewRoundId': 'official-viewer-recomparison-20261020-01', 'mappingCandidateRef': 'M01'})):
            self.data = copy.deepcopy(self.original)
            self.mapping('M01')['revisionAssessment'][key] = value
            self.deny('uninspectedAnnotation')

    def test_snapshot_definition_locator_source_hash_and_period_bindings(self):
        for key, value in (('candidateRef', 'C08'), ('candidateDefinitionRevision', 'draft-99'),
            ('candidateDefinitionText', 'different definition'), ('sourceId', 'qnet-info-process-engineer-2027-2029'),
            ('sourceSha256FromBaseline', '0' * 64), ('effectiveStartInclusive', '2025-01-01')):
            self.data = copy.deepcopy(self.original)
            self.current()[key] = value
            self.deny('BINDING_MISMATCH')
        self.data = copy.deepcopy(self.original)
        self.current()['sourceLocatorFromBaseline']['subjectRaw'] = 'different subject'
        self.deny('BINDING_MISMATCH')

    def test_basis_id_and_reference_role_are_bound_to_each_concept(self):
        for value in (['B99'], ['B06'], ['qnet-info-process-engineer-2026']):
            self.data = copy.deepcopy(self.original)
            self.current()['technicalBasisIds'] = value
            self.deny('BINDING_MISMATCH')

    def test_viewer_identity_url_page_count_period_and_history_hash(self):
        for key, value in (('sourceId', 'unknown'), ('reportId', 1453), ('url', 'https://example.com'),
                           ('viewerTotalPagesObserved', 47), ('effectiveEndInclusiveObserved', '2030-01-01'),
                           ('baselinePdfSha256ForHistoryOnly', '0' * 64)):
            self.data = copy.deepcopy(self.original)
            self.data['sourceBodyRecomparisonRounds'][0]['viewerSourceRechecks'][0][key] = value
            self.deny()

    def test_source_and_technical_duplicate_reference_ids_fail(self):
        for round_key, field, id_key in (('sourceBodyRecomparisonRounds', 'viewerSourceRechecks', 'sourceId'),
                                         ('scopeRecomparisonRounds', 'technicalReferenceRechecks', 'basisId')):
            self.data = copy.deepcopy(self.original)
            rows = self.data[round_key][0][field]
            rows[1][id_key] = rows[0][id_key]
            self.deny()

    def test_only_the_nine_recorded_pages_may_be_counted_as_read(self):
        self.data['sourceBodyRecomparisonRounds'][0]['viewerSourceRechecks'][0]['inspectedViewerPages1Based'].append(2)
        self.deny('BINDING_MISMATCH')
        for page in (2, 3, 25):
            self.data = copy.deepcopy(self.original)
            self.current()['sourceEvidenceOrigin']['viewerPage1Based'] = page
            self.deny('PAGE_NOT_READ')

    def test_live_viewer_body_read_does_not_establish_pdf_capture_or_hash_binding(self):
        for key, value in (('newOfficialSourceFileCaptured', True), ('newSourceFileSha256', '0' * 64)):
            self.data = copy.deepcopy(self.original)
            self.data['sourceBodyRecomparisonRounds'][0][key] = value
            self.deny()
        for key, value in (('fileBytesAvailable', True), ('fileSha256', '0' * 64)):
            self.data = copy.deepcopy(self.original)
            self.data['sourceBodyRecomparisonRounds'][0]['viewerSourceRechecks'][0]['downloadAttempt'][key] = value
            self.deny()
        self.data = copy.deepcopy(self.original)
        self.current()['sourceEvidenceOrigin']['pdfByteHashBinding'] = 'VERIFIED'
        self.deny(':const')

    def test_previous_failure_and_zero_body_reads_are_preserved_as_history(self):
        for change in ('read', 'observation', 'hash', 'claim'):
            self.data = copy.deepcopy(self.original)
            round_ = self.data['scopeRecomparisonRounds'][0]
            if change == 'read': round_['records'][0]['sourceBodyRecomparisonCompleted'] = True
            elif change == 'observation': round_['records'][0]['sourceObservationKo'] = 'rewritten history'
            elif change == 'hash': round_['newOfficialSourceHashComputed'] = True
            else: round_['evidenceAccessAttempts'][0]['result'] = 'CAPTURED'
            self.deny()

    def test_prior_annotation_is_exact_history_including_its_unfinished_flag(self):
        for key, value in (('revisedScopeComparisonCompleted', True), ('rationale', 'rewritten history'),
                           ('baselineRecommendedMatchKind', 'IDENTICAL_SCOPE')):
            self.data = copy.deepcopy(self.original)
            self.current()['priorRevisionAssessmentFromBaseline'][key] = value
            self.deny()

    def test_recommendations_never_become_actual_match_kind_or_semantic_resolution(self):
        for key, value in (('recommendedMatchKind', 'IDENTICAL_SCOPE'), ('assessmentDecision', 'APPROVED'),
                           ('currentMatchKindPreserved', 'OVERLAPPING_SCOPE'), ('mappingStagePreserved', 'EXPERT_APPROVED')):
            self.data = copy.deepcopy(self.original)
            self.current()[key] = value
            self.deny()
        self.data = copy.deepcopy(self.original)
        self.current()['recommendedMatchKind'] = 'OVERLAPPING_SCOPE'
        self.deny('BINDING_MISMATCH')
        self.data = copy.deepcopy(self.original)
        self.mapping('M29')['matchKind'] = 'OVERLAPPING_SCOPE'
        self.deny(':const')

    def test_missing_rationale_scope_and_next_evidence_fail(self):
        for key, value in (('rationale', ''), ('nextEvidenceRequired', []), ('sourceObservationKo', '')):
            self.data = copy.deepcopy(self.original)
            self.current()[key] = value
            self.deny()
        self.data = copy.deepcopy(self.original)
        del self.current()['scopeComparison']['unresolved']
        self.deny(':required')

    def test_summary_counts_cannot_replace_body_comparison_with_approvals(self):
        for field in ('scopeRecomparisonRounds', 'sourceBodyRecomparisonRounds'):
            for key in self.original[field][0]['summary']:
                self.data = copy.deepcopy(self.original)
                value = self.data[field][0]['summary'][key]
                self.data[field][0]['summary'][key] = value + 1 if type(value) is int else 'PUBLISHABLE'
                self.deny(':const')
        self.data = copy.deepcopy(self.original)
        self.data['currentInspectionSummary']['pendingSemanticResolutionsInInspectedMappings'] = 0
        self.deny(':const')

    def test_wording_equality_is_limited_to_exact_pages_sections_and_ordinals(self):
        for change in ('id', 'source', 'page', 'ordinals', 'mapping'):
            self.data = copy.deepcopy(self.original)
            round_ = self.data['sourceBodyRecomparisonRounds'][0]
            entry = round_['wordingComparisons'][0]
            if change == 'id': entry['comparisonId'] = 'WC02'
            elif change == 'source': entry['old']['sourceId'] = 'unknown'
            elif change == 'page': entry['old']['viewerPage1Based'] = 1
            elif change == 'ordinals': entry['old']['performanceOrdinals'] = [1, 2, 3, 4]
            else: round_['collateralObservations'][0]['createsNewMapping'] = True
            self.deny()

    def test_unknown_fields_fail_before_projection_at_each_new_layer(self):
        paths = ((), ('currentInspectionSummary',), ('sourceBodyRecomparisonRounds', 0),
                 ('sourceBodyRecomparisonRounds', 0, 'records', 0),
                 ('sourceBodyRecomparisonRounds', 0, 'records', 0, 'sourceEvidenceOrigin'),
                 ('mappingCandidates', 2, 'revisionAssessment'))
        for path in paths:
            self.data = copy.deepcopy(self.original)
            target = self.data
            for part in path: target = target[part]
            target['humanApprovalId'] = 'claimed'
            self.deny(':additionalProperties')

    def test_original_content_rights_and_operational_boundaries_are_not_hidden_by_projection(self):
        self.data['conceptCandidates'][2]['definitionKo'] = 'unrecorded definition'
        self.deny('BINDING_MISMATCH')
        self.data = copy.deepcopy(self.original)
        self.data['rightsReviewItems'][0]['allowedActions']['commercialUse'] = True
        self.deny('BINDING_MISMATCH')
        for key in ('canonicalWrites', 'officialMappingsCreated', 'canonicalApprovals', 'personalHumanAttestations'):
            self.data = copy.deepcopy(self.original)
            self.data[key] = 1
            self.deny(':const')

    def test_baseline_fixture_is_exact_bytes_not_a_mutable_claim(self):
        with tempfile.TemporaryDirectory() as directory:
            p = Path(directory) / 'baseline.json'
            p.write_bytes(DEFAULT_REVISION.read_bytes() + b'\n')
            self.deny('BASELINE_BYTES_CHANGED', baseline_path=p)

    def test_reordering_current_records_and_top_level_data_is_harmless(self):
        self.data['sourceBodyRecomparisonRounds'][0]['records'].reverse()
        self.data['sourceBodyRecomparisonRounds'][0]['viewerSourceRechecks'].reverse()
        for key in ('conceptCandidates', 'mappingCandidates', 'rightsReviewItems'):
            self.data[key].reverse()
        self.assertEqual(validate_recomparison(self.data), [])

    def test_cli_success_rejection_and_input_error_exit_codes(self):
        script = str(ROOT / 'scripts/qnet_recorded_snapshot_validation.py')
        with tempfile.TemporaryDirectory() as directory:
            p = Path(directory) / 'comparison.json'
            for value, code in ((self.original, 0), ({**self.original, 'canonicalWrites': 1}, 1)):
                p.write_text(json.dumps(value), encoding='utf-8')
                result = subprocess.run([sys.executable, script, str(p)], cwd=directory, capture_output=True, text=True)
                self.assertEqual(result.returncode, code, result.stderr)
                self.assertNotIn('Traceback', result.stderr)
            for raw in ('{broken', '{"x":0,"x":1}', '{"x":NaN}'):
                p.write_text(raw, encoding='utf-8')
                result = subprocess.run([sys.executable, script, str(p)], capture_output=True, text=True)
                self.assertEqual(result.returncode, 2)


if __name__ == '__main__':
    unittest.main()
