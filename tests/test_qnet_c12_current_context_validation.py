"""Recorded C12 completion cannot become semantic, expert or reuse approval."""
import copy
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from qnet_review_validation import load_json, _digest
from qnet_supplement_validation import DEFAULT_SUPPLEMENT
from qnet_recorded_snapshot_validation import DEFAULT_RECOMPARISON
from qnet_c12_current_context_validation import recorded_fixture, c12_context_errors, CONTRACT_PATH, FIXTURE_PATH


class C12CurrentContextTests(unittest.TestCase):
    def setUp(self):
        self.current, self.supplement = recorded_fixture()

    def concept(self):
        return next(r for r in self.current['conceptCandidates'] if r['candidateId'] == 'C12')

    def mapping(self, mid='M12'):
        return next(r for r in self.current['mappingCandidates'] if r['mappingCandidateId'] == mid)

    def round(self):
        return self.current['sourceBodyRecomparisonRounds'][-1]

    def deny(self):
        self.assertTrue(c12_context_errors(self.current, self.supplement))

    def reset(self):
        self.current, self.supplement = recorded_fixture()

    def test_recorded_fixture_passes_without_mutating_inputs_or_history(self):
        before = _digest(self.current), _digest(self.supplement)
        files = (DEFAULT_SUPPLEMENT, DEFAULT_RECOMPARISON, CONTRACT_PATH, FIXTURE_PATH)
        raw = [p.read_bytes() for p in files]
        self.assertEqual(c12_context_errors(self.current, self.supplement), [])
        self.assertEqual(before, (_digest(self.current), _digest(self.supplement)))
        self.assertEqual(raw, [p.read_bytes() for p in files])

    def test_old_draft_and_unfilled_comparison_cannot_pass_current_gate(self):
        self.assertTrue(c12_context_errors(load_json(DEFAULT_RECOMPARISON), load_json(DEFAULT_SUPPLEMENT)))
        for value in (None, [], 'text', 0):
            self.assertTrue(c12_context_errors(value, self.supplement))
            self.assertTrue(c12_context_errors(self.current, value))

    def test_definition_text_revision_basis_and_supplement_refs_are_sealed(self):
        for key, value in (('definitionRevision', 'draft-1'), ('definitionKo', 'whole POSIX standard approved'),
            ('definitionBasisIds', ['B10']), ('canonicalConceptId', 'canonical:C12')):
            self.reset(); self.concept()[key] = value; self.deny()
        for key, value in (('blobSha', '0' * 40), ('followupId', 'other'), ('localReferenceIds', ['B19'])):
            self.reset(); self.concept()['supplementalDefinitionEvidence'][key] = value; self.deny()

    def test_old_definition_and_prior_judgments_remain_history(self):
        self.current['definitionRevisionRounds'][0]['previousConceptSnapshot']['definitionRevision'] = 'draft-2'
        self.deny()
        self.reset()
        self.current['definitionRevisionRounds'][0]['previousMappingSnapshots'][0]['revisionAssessment']['baselineRecommendedMatchKind'] = 'IDENTICAL_SCOPE'
        self.deny()
        self.reset()
        self.round()['records'][0]['priorRevisionAssessmentFromBaseline']['sourceBodyRecomparisonCompleted'] = True
        self.deny()

    def test_all_changed_annotations_and_rounds_reject_personal_and_canonical_approval(self):
        for target in ('definition', 'body', 'concept', 'M12', 'M22', 'record0', 'record1'):
            for key in ('isHumanPersonalAttestation', 'isCanonicalApproval'):
                self.reset()
                if target == 'definition': row = self.current['definitionRevisionRounds'][0]
                elif target == 'body': row = self.round()
                elif target == 'concept': row = self.concept()['revisionAssessment']
                elif target.startswith('record'): row = self.round()['records'][int(target[-1])]
                else: row = self.mapping(target)['revisionAssessment']
                row[key] = True
                self.deny()

    def test_actual_mapping_state_ids_and_named_reviewer_cannot_gain_authority(self):
        for mid in ('M12', 'M22'):
            for key, value in (('mappingStage', 'EXPERT_APPROVED'), ('matchKind', 'OVERLAPPING_SCOPE'),
                ('canonicalConceptId', 'canonical:C12'), ('officialExamItemId', 'official:1'), ('expertReviewer', '이기영')):
                self.reset(); self.mapping(mid)[key] = value; self.deny()
            self.reset(); self.mapping(mid)['revisionAssessment']['judgmentAuthor'] = '이기영'; self.deny()

    def test_current_pointers_and_records_must_resolve_to_the_same_mapping(self):
        for mid, other in (('M12', 'M22'), ('M22', 'M12')):
            self.reset(); self.mapping(mid)['revisionAssessment']['latestSourceBodyComparisonRef']['mappingCandidateRef'] = other; self.deny()
        self.reset(); self.round()['records'][1]['mappingCandidateRef'] = 'M12'; self.deny()
        self.reset(); self.round()['records'][0]['candidateDefinitionText'] = 'other definition'; self.deny()

    def test_history_overlap_is_not_inherited_as_draft2_semantic_resolution(self):
        for field in ('currentRecommendedMatchKind', 'currentRecommendationStatus', 'revisedScopeComparisonMeaning'):
            self.reset(); self.mapping()['revisionAssessment'][field] = 'APPROVED_IDENTICAL_SCOPE'; self.deny()
        self.reset(); self.round()['records'][0]['recommendedMatchKind'] = 'OVERLAPPING_SCOPE'; self.deny()
        self.reset(); self.round()['records'][0]['historicalDraft1RecommendedMatchKind'] = 'UNRESOLVED'; self.deny()

    def test_body_completed_does_not_mean_expert_or_automatic_mapping_creation(self):
        for key, value in (('sourceBodyRecomparisonCompleted', False), ('revisedScopeComparisonCompleted', False),
                           ('canonicalMappingCreated', True)):
            self.reset(); self.mapping()['revisionAssessment'][key] = value; self.deny()
        self.reset(); self.round()['summary']['canonicalApprovals'] = 2; self.deny()

    def test_raw_leaf_page_period_hash_and_viewer_identity_remain_bound(self):
        for key, value in (('observedLeafRaw', '5. 셸 스크립트'), ('sourceId', 'other'),
            ('sourceSha256FromBaseline', '0' * 64), ('effectiveEndInclusive', '2030-12-31')):
            self.reset(); self.round()['records'][0][key] = value; self.deny()
        self.reset(); self.round()['records'][0]['sourceEvidenceOrigin']['viewerPage1Based'] = 1; self.deny()
        self.reset(); self.round()['viewerSourceRechecks'][0]['reportId'] = 1453; self.deny()

    def test_identity_pages_cannot_inflate_target_or_cumulative_counts(self):
        for key, value in (('officialViewerBodyReadMappings', 13), ('officialViewerPagesInspected', 13),
            ('pendingSemanticResolutionsInInspectedMappings', 0), ('partialScopeEditorialRecommendationsInInspectedMappings', 6),
            ('latestRoundMappingCount', True), ('latestRoundTargetPageCount', 4)):
            self.reset(); self.current['currentInspectionSummary'][key] = value; self.deny()
        self.reset(); self.round()['summary']['inspectedViewerTargetPageCount'] = 4; self.deny()

    def test_qnet_recheck_is_not_pdf_capture_hash_binding_or_cross_edition_equality(self):
        for key, value in (('newOfficialSourceFileCaptured', True), ('newSourceFileSha256', '0' * 64)):
            self.reset(); self.round()[key] = value; self.deny()
        self.reset(); self.round()['records'][0]['sourceEvidenceOrigin']['pdfByteHashBinding'] = 'VERIFIED'; self.deny()
        self.reset(); self.round()['wordingComparisons'][0]['semanticScopeEquality'] = 'IDENTICAL_SCOPE'; self.deny()

    def test_posix_selected_sections_do_not_verify_gnu_or_whole_standard(self):
        for key, value in (('entireDocumentRead', True), ('publisherSignatureVerified', True),
            ('stablePublisherChecksumVerified', True), ('sha256', '0' * 64), ('sectionsRead', ['entire POSIX'])):
            self.reset(); self.supplement['bodyFollowups'][0]['references'][0][key] = value; self.deny()
        self.reset(); self.supplement['bodyFollowups'][0]['gnuB10Followup']['bodyRead'] = True; self.deny()
        self.reset(); self.supplement['retrievalHistory']['earlierB10Status'] = 'BODY_VERIFIED'; self.deny()

    def test_three_local_rights_do_not_become_global_sources_or_permissions(self):
        for i in range(3):
            for key, value in (('rightsStatus', 'AUTHORIZED'), ('permissionEvidence', 'claimed'),
                ('allowedReuseActions', ['commercialUse']), ('rightsReviewer', '이기영')):
                self.reset(); self.supplement['bodyFollowups'][0]['rightsReviews'][i][key] = value; self.deny()
        self.reset(); self.concept()['supplementalDefinitionEvidence']['referenceIdentitySnapshots'][0]['localReferenceId'] = 'B19'; self.deny()

    def test_missing_extra_or_malformed_collections_never_hide_records(self):
        for key, id_key in (('conceptCandidates', 'candidateId'), ('mappingCandidates', 'mappingCandidateId')):
            for change in ('missing', 'duplicate', 'malformed'):
                self.reset(); rows = self.current[key]
                if change == 'missing': rows.pop()
                elif change == 'duplicate': rows[1][id_key] = rows[0][id_key]
                else: rows[0][id_key] = []
                self.deny()
        self.reset(); self.current['sourceBodyRecomparisonRounds'].append(copy.deepcopy(self.round())); self.deny()

    def test_unknown_fields_and_unfilled_approval_claims_fail(self):
        for target in ('root', 'definition', 'annotation', 'record', 'supplement'):
            self.reset()
            obj = {'root': self.current, 'definition': self.concept(), 'annotation': self.mapping()['revisionAssessment'],
                   'record': self.round()['records'][0], 'supplement': self.supplement}[target]
            obj['humanApprovalId'] = 'claimed'
            self.deny()
        self.reset(); self.current['canonicalApprovals'] = 1; self.deny()

    def test_c11_and_global_rights_still_use_existing_context_guards(self):
        self.current['rightsReviewItems'][0]['allowedActions']['commercialUse'] = True
        self.deny()
        self.reset()
        next(r for r in self.current['conceptCandidates'] if r['candidateId'] == 'C11')['expertDecision'] = 'APPROVED'
        self.deny()

    def test_fixture_is_the_pinned_snapshot_and_cli_errors_are_distinct(self):
        contract = load_json(CONTRACT_PATH)
        self.assertEqual(load_json(FIXTURE_PATH)['sourceCommit'], contract['sourceCommit'])
        script = str(ROOT / 'scripts/qnet_c12_current_context_validation.py')
        result = subprocess.run([sys.executable, script, str(ROOT)], capture_output=True, text=True)
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn('C12_CURRENT_SUPPLEMENT_BYTES_CHANGED', result.stderr)
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'ontology').mkdir()
            result = subprocess.run([sys.executable, script, str(root)], capture_output=True, text=True)
            self.assertEqual(result.returncode, 2)
            for name in ('QNET_INFO_PROCESS_ENGINEER_C11_EVIDENCE_20261020.json',
                'QNET_INFO_PROCESS_ENGINEER_CONCEPT_DRAFTS_20261020.json', 'QNET_INFO_PROCESS_ENGINEER_REVIEW_WORKSHEET_20261020.json'):
                shutil.copyfile(ROOT / 'ontology' / name, root / 'ontology' / name)
            (root / DEFAULT_RECOMPARISON.relative_to(ROOT)).write_text(json.dumps(self.current), encoding='utf-8')
            (root / DEFAULT_SUPPLEMENT.relative_to(ROOT)).write_text('{"x":0,"x":1}', encoding='utf-8')
            result = subprocess.run([sys.executable, script, str(root)], capture_output=True, text=True)
            self.assertEqual(result.returncode, 2)
            self.assertNotIn('Traceback', result.stderr)


if __name__ == '__main__':
    unittest.main()
