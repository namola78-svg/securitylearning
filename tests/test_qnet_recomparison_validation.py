"""Current source-body comparison cannot rewrite history or grant authority."""
import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from qnet_review_validation import load_json
from qnet_revision_validation import DEFAULT_REVISION, validate_revision
from qnet_recomparison_validation import EXTENSIONS, initial_view, validate_recomparison


class QnetRecomparisonTests(unittest.TestCase):
    def setUp(self):
        self.original = load_json(DEFAULT_REVISION)
        self.data = copy.deepcopy(self.original)

    def records(self):
        return self.data['sourceBodyRecomparisonRounds'][0]['records']

    def live(self):
        return self.data['sourceBodyRecomparisonRounds'][0]

    def deny(self, fragment=None):
        errors = validate_recomparison(self.data)
        self.assertTrue(errors, 'Invalid current comparison passed')
        if fragment:
            self.assertTrue(any(fragment in e for e in errors), errors)

    def test_current_data_passes_without_mutation_or_writes(self):
        before = DEFAULT_REVISION.read_bytes()
        self.assertEqual(validate_recomparison(self.data), [])
        self.assertEqual(self.data, self.original)
        self.assertEqual(DEFAULT_REVISION.read_bytes(), before)
        self.assertEqual(len(self.records()), 10)
        self.assertEqual(sum(r['recommendedMatchKind'] == 'OVERLAPPING_SCOPE' for r in self.records()), 4)

    def test_record_order_and_coherent_current_commentary_can_change(self):
        r = self.records()[0]
        r['sourceObservationKo'] = '공식 뷰어 재대조에 관한 편집 설명.'
        r['rationale'] = '미해결 범위를 보존하는 편집 이유.'
        self.data['mappingCandidates'][2]['revisionAssessment']['rationale'] = r['rationale']
        self.records().reverse()
        self.data['mappingCandidates'].reverse()
        self.assertEqual(validate_recomparison(self.data), [])

    def test_historical_round_is_immutable_even_if_new_round_passes(self):
        for key, value in (('freshOfficialSourceBodyRead', True), ('newOfficialSourceCapture', True),
                           ('newOfficialSourceHashComputed', True), ('isHumanPersonalAttestation', True),
                           ('baselineBundleBlobSha', '0' * 40)):
            self.data = copy.deepcopy(self.original)
            self.data['scopeRecomparisonRounds'][0][key] = value
            self.deny('limitedHistory')
        self.data = copy.deepcopy(self.original)
        self.data['scopeRecomparisonRounds'][0]['records'][0]['rationale'] = '역사 변경'
        self.deny('limitedHistory')

    def test_rounds_cannot_be_omitted_duplicated_or_replaced(self):
        for key in EXTENSIONS:
            self.data = copy.deepcopy(self.original); self.data.pop(key); self.deny(':required')
        for key in EXTENSIONS[:2]:
            self.data = copy.deepcopy(self.original); self.data[key].append(copy.deepcopy(self.data[key][0])); self.deny()
        self.data = copy.deepcopy(self.original); self.live()['reviewRoundId'] = 'unknown-round'; self.deny()

    def test_record_identity_duplicates_renames_and_missing_records_fail(self):
        for kind in ('duplicate', 'rename', 'missing', 'extra'):
            self.data = copy.deepcopy(self.original)
            if kind == 'duplicate': self.records()[1]['mappingCandidateRef'] = 'M03'
            elif kind == 'rename': self.records()[0]['mappingCandidateRef'] = 'M99'
            elif kind == 'missing': self.records().pop()
            else:
                extra = copy.deepcopy(self.records()[0]); extra['mappingCandidateRef'] = 'M01'; self.records().append(extra)
            self.deny()

    def test_record_target_definition_and_revision_bind_to_inspected_snapshot(self):
        for key, value in (('candidateRef', 'C09-A'), ('candidateDefinitionText', '다른 정의'),
                           ('candidateDefinitionRevision', 'draft-3')):
            self.data = copy.deepcopy(self.original); self.records()[0][key] = value; self.deny('RECOMPARISON_MISMATCH')
        self.data = copy.deepcopy(self.original)
        self.data['conceptCandidates'][2]['definitionKo'] = '나중에 바뀐 정의'
        self.records()[0]['candidateDefinitionText'] = '나중에 바뀐 정의'
        self.deny('historicalDefinition')

    def test_source_locator_period_hash_and_source_cannot_change(self):
        for key, value in (('sourceId', 'qnet-info-process-engineer-2027-2029'),
                           ('effectiveStartInclusive', '2025-01-01'), ('effectiveEndInclusive', '2030-12-31'),
                           ('sourceSha256FromBaseline', '0' * 64)):
            self.data = copy.deepcopy(self.original); self.records()[0][key] = value; self.deny()
        self.data = copy.deepcopy(self.original)
        self.records()[0]['sourceLocatorFromBaseline']['detailPrintedOrdinalRaw'] = '9.'
        self.deny()

    def test_all_current_flags_preserve_personal_and_canonical_boundaries(self):
        for i in range(10):
            for key, value in (('isHumanPersonalAttestation', True), ('isCanonicalApproval', True),
                               ('judgmentAuthor', '이기영'), ('mappingStagePreserved', 'EXPERT_APPROVED'),
                               ('currentMatchKindPreserved', 'IDENTICAL_SCOPE'), ('publicationDecision', 'PUBLISH')):
                with self.subTest(record=i, key=key):
                    self.data = copy.deepcopy(self.original); self.records()[i][key] = value; self.deny()

    def test_current_mapping_annotations_cannot_be_hidden_by_projection(self):
        for key, value in (('revisedScopeComparisonCompleted', False), ('isCanonicalApproval', True),
                           ('canonicalMappingCreated', True), ('editorialDisposition', 'APPROVED'),
                           ('expertApprovalId', 'claimed:approval')):
            self.data = copy.deepcopy(self.original)
            self.data['mappingCandidates'][2]['revisionAssessment'][key] = value
            self.assertEqual(validate_revision(initial_view(self.data)), [])
            self.deny()

    def test_both_annotation_pointers_resolve_to_the_same_record(self):
        for key in ('latestLimitedComparisonRef', 'latestSourceBodyComparisonRef'):
            for part, value in (('reviewRoundId', 'unknown-round'), ('mappingCandidateRef', 'M08')):
                self.data = copy.deepcopy(self.original)
                self.data['mappingCandidates'][2]['revisionAssessment'][key][part] = value
                self.deny('currentAnnotation')
        self.data = copy.deepcopy(self.original)
        self.records()[0]['previousLimitedComparisonRoundRef'] = 'unknown-round'; self.deny()

    def test_prior_annotation_and_prior_recommendation_cannot_be_rewritten(self):
        self.records()[0]['priorRevisionAssessmentFromBaseline']['revisedScopeComparisonCompleted'] = True
        self.deny()
        self.data = copy.deepcopy(self.original)
        self.records()[0]['priorRevisionAssessmentFromBaseline']['latestLimitedComparisonRef']['mappingCandidateRef'] = 'M08'
        self.deny('priorAnnotation')
        self.data = copy.deepcopy(self.original)
        self.records()[3]['priorRecommendedMatchKind'] = 'OVERLAPPING_SCOPE'; self.deny('priorRecommendation')

    def test_recommendations_are_editorial_and_decisions_must_agree(self):
        for key, value in (('recommendedMatchKind', 'IDENTICAL_SCOPE'), ('assessmentDecision', 'RECOMMEND_MAPPING'),
                           ('recommendationChangedFromBaseline', True), ('epistemicKind', 'OFFICIAL_FACT')):
            self.data = copy.deepcopy(self.original); self.records()[0][key] = value; self.deny()
        self.data = copy.deepcopy(self.original)
        self.data['mappingCandidates'][2]['matchKind'] = 'OVERLAPPING_SCOPE'; self.deny()

    def test_technical_evidence_cannot_replace_official_source_or_wrong_basis(self):
        for refs in (['B99'], ['B06'], ['qnet-info-process-engineer-2026'], []):
            self.data = copy.deepcopy(self.original); self.records()[0]['technicalBasisIds'] = refs; self.deny()
        self.data = copy.deepcopy(self.original)
        self.data['scopeRecomparisonRounds'][0]['technicalReferenceRechecks'][0]['fileSha256'] = '0' * 64
        self.deny('limitedHistory')

    def test_viewer_identity_period_url_page_coverage_and_hash_history_are_fixed(self):
        for key, value in (('reportId', 1453), ('url', 'https://example.org/report'),
                           ('effectiveStartInclusiveObserved', '2025-01-01'), ('viewerTotalPagesObserved', 47),
                           ('inspectedViewerPages1Based', [1, 2, 3, 5, 12, 20]),
                           ('baselinePdfSha256ForHistoryOnly', '0' * 64), ('byteEqualityToBaselinePdf', 'IDENTICAL')):
            self.data = copy.deepcopy(self.original); self.live()['viewerSourceRechecks'][0][key] = value; self.deny()

    def test_download_failure_cannot_become_new_pdf_capture_or_hash_binding(self):
        for key, value in (('newOfficialSourceFileCaptured', True), ('newSourceFileSha256', '0' * 64),
                           ('freshOfficialSourceBodyRead', False)):
            self.data = copy.deepcopy(self.original); self.live()[key] = value; self.deny()
        for key, value in (('fileBytesAvailable', True), ('fileSha256', '0' * 64), ('result', 'SUCCESS')):
            self.data = copy.deepcopy(self.original); self.live()['viewerSourceRechecks'][0]['downloadAttempt'][key] = value; self.deny()
        self.data = copy.deepcopy(self.original)
        self.records()[0]['sourceEvidenceOrigin']['pdfByteHashBinding'] = 'ESTABLISHED'; self.deny()

    def test_record_origin_requires_exact_official_viewer_page(self):
        for key, value in (('viewerPage1Based', 2), ('url', 'https://example.org/report'),
                           ('kind', 'TECHNICAL_DEFINITION'), ('sourceLocatorFromBaselinePreserved', False)):
            self.data = copy.deepcopy(self.original); self.records()[0]['sourceEvidenceOrigin'][key] = value; self.deny()
        self.data = copy.deepcopy(self.original)
        self.data['mappingCandidates'][2]['sourceId'] = 'unknown-source'; self.deny('DANGLING_REFERENCE')

    def test_wording_equality_cannot_expand_to_whole_document_or_approval(self):
        self.live()['wordingComparisons'][0]['old']['performanceOrdinals'].append(4); self.deny()
        self.data = copy.deepcopy(self.original)
        self.live()['wordingComparisons'][0]['isCanonicalApproval'] = True; self.deny()
        self.data = copy.deepcopy(self.original)
        self.live()['collateralObservations'][0]['correctionIntent'] = 'VERIFIED'; self.deny()

    def test_scope_limits_inferences_and_sibling_context_cannot_disappear(self):
        for key in ('sourceOnly', 'conceptOnly', 'unresolved'):
            self.data = copy.deepcopy(self.original); self.records()[0]['scopeComparison'][key] = None; self.deny('SCOPE_LIMIT_REQUIRED')
        self.data = copy.deepcopy(self.original); self.records()[6]['scopeComparison']['overlap'] = None; self.deny('OVERLAP_REQUIRED')
        self.data = copy.deepcopy(self.original); self.records()[3]['notExplicitlyStatedInInspectedPassage'] = []; self.deny()
        self.data = copy.deepcopy(self.original); self.records()[3]['sourceContextObservations'] = []; self.deny()

    def test_summary_validation_claims_and_numeric_boolean_substitution_fail(self):
        for key in ('summary', 'validation'):
            self.data = copy.deepcopy(self.original)
            target = 'sourceBodyRecomparisonsCompleted' if key == 'summary' else 'checksPassed'
            self.live()[key][target] = 999; self.deny()
        self.data = copy.deepcopy(self.original)
        self.data['currentInspectionSummary']['newPdfFilesCaptured'] = False; self.deny(':type')
        self.data = copy.deepcopy(self.original)
        self.live()['viewerSourceRechecks'][0]['inspectedViewerPages1Based'][0] = True; self.deny()

    def test_unknown_fields_and_malformed_nested_objects_fail_without_traceback(self):
        for location in ('root', 'record', 'origin', 'prior', 'round', 'summary'):
            self.data = copy.deepcopy(self.original)
            target = {'root': self.data, 'record': self.records()[0],
                      'origin': self.records()[0]['sourceEvidenceOrigin'],
                      'prior': self.records()[0]['priorRevisionAssessmentFromBaseline'],
                      'round': self.live(), 'summary': self.data['currentInspectionSummary']}[location]
            target['humanApprovalId'] = 'claimed:approval'; self.deny()
        for value in (None, [], 1, 'text'):
            self.assertTrue(validate_recomparison(value))
        for value in ([], {}, None, 1):
            self.data = copy.deepcopy(self.original); self.records()[0]['mappingCandidateRef'] = value; self.deny()
        self.data = copy.deepcopy(self.original); self.live()['viewerSourceRechecks'][0] = []; self.deny()

    def test_mode_separation_and_cli_exit_codes(self):
        initial = initial_view(self.original)
        self.assertEqual(validate_revision(initial), [])
        self.assertTrue(validate_revision(self.original))
        self.assertTrue(validate_recomparison(initial))
        script = str(ROOT / 'scripts/qnet_revision_validation.py')
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / 'revision.json'
            for data, mode, code in ((self.original, 'current', 0), (initial, 'initial', 0),
                                     (self.original, 'initial', 1), (initial, 'current', 1),
                                     ({**self.original, 'officialMappingsCreated': 1}, 'current', 1)):
                path.write_text(json.dumps(data), encoding='utf-8')
                result = subprocess.run([sys.executable, script, str(path), '--mode', mode], cwd=d, capture_output=True, text=True)
                self.assertEqual(result.returncode, code, result.stderr)
                self.assertNotIn('Traceback', result.stderr)
            path.write_text(json.dumps(self.original), encoding='utf-8')
            result = subprocess.run([sys.executable, script, str(path), '--bundle', str(path) + '.missing'], capture_output=True, text=True)
            self.assertEqual(result.returncode, 2, result.stderr)


if __name__ == '__main__':
    unittest.main()
