"""New-record regressions are separate from the preserved 291-test baseline."""
import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from qnet_review_validation import load_json, _digest, git_blob_sha
from qnet_c12_current_context_validation import recorded_fixture
from qnet_c01_c12_record_validation import (
    C01, C12, C01_MD, REVISION, REVISION_MD, SUPPLEMENT, CONTRACT, FIXTURE,
    record_errors, validate_files,
)


class NewRecordTests(unittest.TestCase):
    def setUp(self):
        fixture = load_json(FIXTURE)
        self.a = fixture['records'][C01]
        self.b = fixture['records'][C12]
        self.md = fixture['markdown']
        self.prior = fixture['priorMarkdown']
        self.r, self.s = recorded_fixture()

    def errors(self):
        return record_errors(self.a, self.b, self.r, self.s, self.md, self.prior)

    def mutations(self, root, cases):
        original = copy.deepcopy(getattr(self, root))
        for path, value in cases:
            with self.subTest(path=path, value=value):
                setattr(self, root, copy.deepcopy(original))
                target = getattr(self, root)
                for key in path[:-1]:
                    target = target[key]
                target[path[-1]] = value
                self.assertTrue(self.errors(), path)
        setattr(self, root, original)

    def test_01_frozen_records_pass_without_mutating_records_or_history(self):
        before = _digest([self.a, self.b, self.r, self.s, self.md, self.prior])
        self.assertEqual(self.errors(), [])
        self.assertEqual(before, _digest([self.a, self.b, self.r, self.s, self.md, self.prior]))

    def test_02_c01_partial_evidence_cannot_become_full_validation(self):
        self.mutations('a', [(['definitionAssessment', k], v) for k, v in (
            ('finding', 'FULL_CONCEPT_VERIFIED'), ('definitionScopeApproved', True),
            ('definitionReviewState', 'EXPERT_APPROVED'), ('adoptedDefinitionChange', True))])

    def test_03_c01_all_five_partial_areas_and_business_gap_remain_limited(self):
        self.mutations('a', [(['coverageMatrix', i, 'status'], 'FULLY_VERIFIED') for i in range(6)] +
            [(['coverageMatrix', i, 'isOfficialScopeDecision'], True) for i in range(6)])

    def test_04_c01_srs_cannot_be_equated_with_as_is_analysis_in_prose(self):
        self.mutations('a', [(['claimComparisons', 1, 'limitKo'], 'SRS is the complete as-is analysis process.'),
            (['definitionAssessment', 'boundaryQuestion'], 'All analysis boundaries are resolved.')])

    def test_05_c01_nasa_version_sections_capture_and_hash_claims_are_preserved(self):
        self.mutations('a', [(['references', 1, k], v) for k, v in (
            ('versionObserved', 'Ver D latest normative standard'), ('sectionsReadKo', ['ALL']),
            ('fullDocumentRead', True), ('publisherChecksumVerified', True),
            ('referencedUnderlyingStandardsRead', True), ('normativeCurrentEditionVerified', True))] +
            [(['references', 1, 'responseCapture', 'sha256'], '0' * 64)])

    def test_06_equal_srs_sizes_do_not_make_changed_hashes_equal_or_prove_revision(self):
        self.mutations('a', [(['references', 1, 'sameResponseHashAcrossTwoRequests'], True),
            (['references', 1, 'earlierResponseCapture', 'sha256'], self.a['references'][1]['responseCapture']['sha256']),
            (['references', 1, 'limits'], ['NASA document revision independently proved.'])])

    def test_07_b15_recheck_does_not_create_a_new_global_reference(self):
        self.mutations('a', [(['references', 0, 'existingGlobalReferenceRef'], 'B19'),
            (['references', 0, 'referenceRelationship'], 'NEW_INDEPENDENT_GLOBAL_SOURCE'),
            (['changeBoundary', 'baselineGlobalTechnicalReferenceCount'], 20)])

    def test_08_c01_ids_references_and_missing_claims_fail_closed(self):
        self.mutations('a', [(['references', 1, 'localReferenceId'], 'C01-REF-01'),
            (['claimComparisons', 0, 'referenceIds'], ['C01-MISSING']),
            (['coverageMatrix', 0, 'claimIds'], ['C01-MISSING']), (['claimComparisons'], [])])

    def test_09_c01_definition_and_three_mapping_snapshots_are_exact(self):
        self.mutations('a', [(['definitionSnapshot', 'definitionKo'], 'Replacement definition'),
            (['mappingSnapshots'], self.a['mappingSnapshots'][:2]),
            (['mappingSnapshots', 0, 'sourceLocator', 'leafRaw'], 'Other official wording'),
            (['mappingSnapshots', 1, 'effectiveEndInclusive'], '2030-12-31'),
            (['mappingSnapshots', 2, 'sourceSha256FromBaseline'], '0' * 64)])

    def test_10_c01_no_new_qnet_read_or_2027_written_mapping(self):
        self.mutations('a', [(['mappingEffect', k], v) for k, v in (
            ('qnetBodiesRereadInThisPass', True), ('new2027WrittenMappingCreated', True),
            ('newOfficialMappingCreated', True), ('mappingPromotions', 1))])

    def test_11_c01_rights_cannot_follow_from_public_nasa_access(self):
        self.mutations('a', [(['rightsReviews', 0, k], v) for k, v in (
            ('rightsStatus', 'APPROVED'), ('permissionEvidence', 'Public NASA URL'),
            ('allowedReuseActions', ['commercialUse']), ('rightsReviewer', '이기영'), ('decision', 'ALLOW'))] +
            [(['derivedEditorialUse', 'publicationDecision'], 'PUBLISH')])

    def test_12_c01_ai_assignment_cannot_be_personal_human_attestation(self):
        self.mutations('a', [(['reviewAssignment', k], v) for k, v in (
            ('assessmentAuthor', '이기영'), ('method', 'PERSONAL_EXPERT_REVIEW'), ('personalHumanAttestation', True))])

    def test_13_c12_transcription_never_becomes_a_fresh_body_read(self):
        self.mutations('b', [(['provenance', k], True) for k in (
            'freshQnetBodyReadThisRecordingStep', 'freshPosixBodyReadThisRecordingStep',
            'freshBashBodyReadThisRecordingStep', 'pdfRehashed')] +
            [(['provenance', 'recordingMode'], 'NEW_INDEPENDENT_SOURCE_VERIFICATION')])

    def test_14_c12_prior_posix_recheck_is_not_new_acquisition(self):
        self.mutations('b', [(['posixEvidenceSnapshots', i, 'priorMarkdownRecheck', 'newRetrievalInThisRecordingStep'], True)
            for i in range(3)] + [(['posixEvidenceSnapshots', 0, 'priorMarkdownRecheck', 'sourceMarkdownRoundRef'], 'NEW-ROUND')])

    def test_15_c12_observations_do_not_bind_new_pdf_bytes(self):
        self.mutations('b', [(['mappingRecords', i, 'sourceObservation', k], v) for i in range(2)
            for k, v in (('bodyReadThisRecordingStep', True), ('pdfByteHashBindingEstablishedThisRecordingStep', True),
                         ('epistemicKind', 'FRESH_SOURCE_OBSERVATION'))] +
            [(['provenance', 'newPdfFilesCaptured'], 2), (['provenance', 'qnetByteEqualityToBaseline'], 'VERIFIED')])

    def test_16_c12_posix_identity_edition_and_sections_stay_local(self):
        self.mutations('b', [(['posixEvidenceSnapshots', 0, k], v) for k, v in (
            ('localReferenceId', 'B19'), ('requestedUrl', 'https://invalid.example/'), ('bytes', 1),
            ('sha256', '0' * 64), ('editionObserved', 'ALL EDITIONS'), ('sectionsRead', ['ALL']),
            ('publisherSignatureVerified', True), ('stablePublisherChecksumVerified', True))])

    def test_17_c12_three_distinct_recommendation_stages_are_preserved(self):
        self.mutations('b', [(['mappingRecords', 0, 'recommendationHistory', 'draft1', 'appliesTo'], 'CURRENT_DRAFT2'),
            (['mappingRecords', 0, 'recommendationHistory', 'draft2BeforeBodyComparison', 'currentRecommendationStatus'], 'APPROVED'),
            (['mappingRecords', 0, 'recommendationHistory', 'draft2AfterBodyComparison', 'currentRecommendedMatchKind'], 'OVERLAPPING_SCOPE'),
            (['mappingRecords', 1, 'recommendationHistory', 'historicalRecommendationsAdoptedAsCurrent'], True)])

    def test_18_c12_locators_periods_hashes_and_raw_spelling_cannot_be_rewritten(self):
        self.mutations('b', [(['mappingRecords', i, k], v) for i in range(2) for k, v in (
            ('effectiveEndInclusive', '2035-12-31'), ('sourceSha256ForHistoryOnly', '0' * 64))] +
            [(['mappingRecords', 1, 'sourceLocator', 'leafRaw'], '5. 셸 스크립트'),
             (['mappingRecords', 0, 'sourceLocator', 'pdfPhysicalPages'], [7])])

    def test_19_c12_wording_equivalence_and_aliases_are_unapproved(self):
        self.mutations('b', [(['editionWordingComparison', 'semanticScopeEquality'], 'VERIFIED'),
            (['editionWordingComparison', 'aliasAdoptionApproved'], True),
            (['editionWordingComparison', 'comparisonSnapshot', 'leafTextEqual'], True)])

    def test_20_c12_six_boundary_facts_and_interpretations_cannot_expand(self):
        self.mutations('b', [(['definitionBoundaryRecords', i, 'editorialAssessment', 'textKo'], 'All binary files and all shell inputs are approved.')
            for i in range(6)] + [(['definitionBoundaryRecords', 5, 'resolution'], 'RESOLVED')])

    def test_21_c12_posix_bash_and_gnu_b10_remain_distinct(self):
        self.mutations('b', [(['posixBashSeparation', k], v) for k, v in (
            ('gnuB10BodyStatus', 'BODY_VERIFIED'), ('gnuB10ManualVersionVerified', True),
            ('implementationConformanceTested', True), ('bashExtensionsEnumeratedOrTested', True),
            ('b18FreshBodyReadThisRecordingStep', True), ('priorMarkdownB18RequestResult', 'HTTP_200_NEW_BODY'),
            ('qnetSpecifiesPosixOrBash', 'POSIX_REQUIRED'))])

    def test_22_c12_actual_state_cannot_gain_mapping_or_expert_authority(self):
        self.mutations('b', [(['mappingRecords', i, 'actualMappingStateSnapshot', k], v) for i in range(2)
            for k, v in (('mappingStage', 'EXPERT_APPROVED'), ('matchKind', 'IDENTICAL_SCOPE'),
                ('canonicalConceptId', 'canonical:C12'), ('officialExamItemId', 'official:12'),
                ('expertReviewer', '이기영'), ('expertDecision', 'APPROVE'))])

    def test_23_c12_named_reviewer_does_not_author_or_approve_ai_judgment(self):
        self.mutations('b', [(['attribution', k], v) for k, v in (
            ('judgmentAuthor', '이기영'), ('isHumanPersonalAttestation', True), ('isCanonicalApproval', True),
            ('expertReviewer', '이기영'), ('expertDecision', 'APPROVE'))])

    def test_24_c12_rights_and_derived_content_remain_unknown_hold(self):
        self.mutations('b', [(['rightsReview', k], v) for k, v in (
            ('permissionEvidence', 'Public POSIX website'), ('allowedReuseActions', ['redistribute']),
            ('rightsStatus', 'APPROVED'), ('publicationDecision', 'PUBLISH'))] +
            [(['rightsReview', 'derivedEditorialContent', 'decision'], 'ALLOW'),
             (['posixEvidenceSnapshots', 1, 'rightsStatus'], 'APPROVED')])

    def test_25_unknown_authority_claims_fail_even_with_false_existing_flags(self):
        for root in ('a', 'b'):
            self.mutations(root, [(['canonicalApproval'], {'approved': True}),
                (['changeBoundary', 'newExpertApproval'], '이기영 approved'),
                (['validation', 'licenseGranted'], True)])

    def test_26_validation_counts_are_historical_not_semantic_approval(self):
        self.mutations('a', [(['validation', 'kind'], 'FULL_SEMANTIC_APPROVAL'), (['validation', 'checksPassed'], 27)])
        self.mutations('b', [(['validationScope'], 'INDEPENDENT_SOURCE_BODY_VERIFIED'),
            (['semanticResolutionCompleted'], True), (['validation', 'checksPassed'], 291)])

    def test_27_boolean_zero_and_schema_types_are_not_interchangeable(self):
        self.mutations('a', [(['changeBoundary', 'canonicalWrites'], False), (['formatRevision'], '1')])
        self.mutations('b', [(['runtimeInput'], 0), (['formatRevision'], 1)])

    def test_28_missing_duplicate_and_malformed_records_fail_closed(self):
        self.mutations('b', [(['mappingRecords'], []), (['mappingRecords'], [self.b['mappingRecords'][0]] * 2),
            (['posixEvidenceSnapshots'], None), (['baseline'], []), (['attribution'], None)])
        self.a = None
        self.assertTrue(self.errors())

    def test_29_runtime_canonical_and_change_counters_stay_zero(self):
        self.mutations('b', [(['runtimeInput'], True), (['authoritativeCanonicalRecord'], True)] +
            [(['changeBoundary', k], 1) for k in ('canonicalWrites', 'officialMappingsCreated',
             'mappingPromotions', 'personalHumanAttestations', 'canonicalApprovals')])

    def test_30_markdown_changes_are_detected_without_changing_json(self):
        self.md[REVISION_MD] = self.md[REVISION_MD].replace('실행 가능 비트를 모든 스크립트의 정의상 필요조건으로 두지 않는다.', '실행 비트는 항상 필수다.')
        self.assertTrue(self.errors())

    def test_31_cross_bindings_reject_changed_revision_even_when_records_are_frozen(self):
        self.r['conceptCandidates'][0]['definitionKo'] = 'Other definition'
        self.assertTrue(self.errors())

    def test_32_history_and_rights_input_collections_cannot_be_erased(self):
        self.r['definitionRevisionRounds'][0]['previousMappingSnapshots'] = []
        self.r['rightsReviewItems'] = []
        self.assertTrue(self.errors())

    def materialize(self, directory):
        source, prior = Path(directory) / 'current', Path(directory) / 'prior'
        c = load_json(CONTRACT)
        values = {C01: self.a, C12: self.b, REVISION: self.r, SUPPLEMENT: self.s}
        for path, sha in c['inputs'].items():
            target = source / path
            target.parent.mkdir(parents=True, exist_ok=True)
            if path in values:
                raw = (json.dumps(values[path], ensure_ascii=False, indent=2) + '\n').encode()
            elif path in self.md:
                raw = self.md[path].encode()
            else:
                raw = (ROOT / path).read_bytes()
            self.assertEqual(git_blob_sha(raw), sha, path)
            target.write_bytes(raw)
        target = prior / c['priorMarkdown']['path']
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(self.prior, encoding='utf-8')
        return source, prior

    def test_33_actual_byte_gate_and_frozen_fixture_roundtrip_pass_read_only(self):
        with tempfile.TemporaryDirectory() as directory:
            source, prior = self.materialize(directory)
            files = list(source.rglob('*.json')) + list(source.rglob('*.md')) + list(prior.rglob('*.md'))
            before = {str(p): p.read_bytes() for p in files}
            self.assertEqual(validate_files(source, prior), [])
            self.assertEqual(before, {str(p): p.read_bytes() for p in files})

    def test_34_actual_markdown_bytes_and_historical_blob_are_required(self):
        with tempfile.TemporaryDirectory() as directory:
            source, prior = self.materialize(directory)
            for base, path in ((source, C01_MD), (source, REVISION_MD), (prior, REVISION_MD)):
                target = base / path
                raw = target.read_bytes()
                target.write_bytes(raw + b'\nEverything independently approved.\n')
                self.assertTrue(any('BLOB_MISMATCH' in e for e in validate_files(source, prior)))
                target.write_bytes(raw)

    def test_35_cli_success_report_separates_history_and_denies_all_approval(self):
        with tempfile.TemporaryDirectory() as directory:
            source, prior = self.materialize(directory)
            report = Path(directory) / 'report.json'
            result = subprocess.run([sys.executable, str(ROOT / 'scripts/qnet_c01_c12_record_validation.py'),
                str(source), str(prior), '--report', str(report)], capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
            data = load_json(report)
            self.assertEqual(data['status'], 'PASS')
            self.assertFalse(data['sourcesReacquired'])
            self.assertFalse(data['wholeRevisionValidated'])
            self.assertFalse(data['historicalCountsAreIndependentTestResults'])
            self.assertEqual(data['publicationDecision'], 'HOLD')
            self.assertEqual([data[k] for k in ('personalHumanApprovals', 'canonicalApprovals',
                'officialMappingsCreated', 'reusePermissionsGranted')], [0, 0, 0, 0])

    def test_36_cli_invalid_missing_and_malformed_inputs_have_nonzero_exit(self):
        script = str(ROOT / 'scripts/qnet_c01_c12_record_validation.py')
        with tempfile.TemporaryDirectory() as directory:
            source, prior = self.materialize(directory)
            path = source / C01
            path.write_text(path.read_text().replace('PARTIAL_CONTEXT_ONLY', 'WHOLE_CONCEPT_APPROVED'), encoding='utf-8')
            self.assertEqual(subprocess.run([sys.executable, script, str(source), str(prior)], capture_output=True).returncode, 1)
            path.write_text('{', encoding='utf-8')
            self.assertEqual(subprocess.run([sys.executable, script, str(source), str(prior)], capture_output=True).returncode, 2)
            path.unlink()
            self.assertEqual(subprocess.run([sys.executable, script, str(source), str(prior)], capture_output=True).returncode, 2)


if __name__ == '__main__':
    unittest.main()
