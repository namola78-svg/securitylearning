"""C11 partial technical evidence cannot promote scope, authority or reuse rights."""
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
from qnet_recorded_snapshot_validation import DEFAULT_RECOMPARISON
from qnet_c11_recorded_evidence_validation import DEFAULT_C11, validate_c11


class C11RecordedEvidenceTests(unittest.TestCase):
    def setUp(self):
        self.original = load_json(DEFAULT_C11)
        self.data = copy.deepcopy(self.original)

    def body(self):
        return self.data['paperBodyFollowups'][0]

    def deny(self, fragment=None, **paths):
        errors = validate_c11(self.data, **paths)
        self.assertTrue(errors, 'Invalid C11 evidence passed')
        if fragment:
            self.assertTrue(any(fragment in e for e in errors), errors)

    def test_actual_record_and_baseline_files_pass_without_mutation(self):
        paths = (DEFAULT_C11, DEFAULT_INPUT, DEFAULT_RECOMPARISON)
        before = [p.read_bytes() for p in paths]
        self.assertEqual(validate_c11(self.data), [])
        self.assertEqual(self.data, self.original)
        self.assertEqual([p.read_bytes() for p in paths], before)

    def test_missing_new_roots_cannot_fall_back_to_initial_supplement(self):
        for key in ('paperBodyFollowups', 'currentPaperReadingSummary'):
            self.data = copy.deepcopy(self.original)
            del self.data[key]
            self.deny(':required')

    def test_initial_four_reference_and_rights_ids_stay_in_their_own_namespace(self):
        for field, key in (('technicalReferences', 'referenceId'), ('rightsReviews', 'rightsSubjectRef')):
            for change in ('duplicate', 'missing', 'new_namespace'):
                self.data = copy.deepcopy(self.original)
                rows = self.data[field]
                if change == 'duplicate': rows[1][key] = rows[0][key]
                elif change == 'missing': rows.pop()
                else: rows[0][key] = 'B19'
                self.deny('INITIAL_SUPPLEMENT_HISTORY_CHANGED')

    def test_claim_references_roles_and_conflict_findings_cannot_be_rewritten(self):
        for change in ('claim', 'formal_adoption', 'product_role', 'abstract_body', 'copyright'):
            self.data = copy.deepcopy(self.original)
            if change == 'claim': self.data['claimComparisons'][0]['referenceIds'] = ['C11-REF99']
            elif change == 'formal_adoption': self.data['sourceConflictReview']['editorialDecision'] = 'APPROVED_FORMAL_DEFINITION'
            elif change == 'product_role': self.data['technicalReferences'][0]['sourceRole'] = 'OFFICIAL_EXAM_CRITERIA'
            elif change == 'abstract_body': self.data['technicalReferences'][3]['inspectionStatus'] = 'WHOLE_PAPER_VERIFIED'
            else: self.data['technicalReferences'][3]['copyrightNoticeObserved']['isVerifiedRightsGrant'] = True
            self.deny('INITIAL_SUPPLEMENT_HISTORY_CHANGED')

    def test_definition_boundary_and_relation_snapshots_remain_unadopted(self):
        for change in ('definition', 'canonical_id', 'boundary', 'relation', 'terminology'):
            self.data = copy.deepcopy(self.original)
            if change == 'definition': self.data['definitionSnapshot']['definitionKo'] = 'new definition'
            elif change == 'canonical_id': self.data['definitionSnapshot']['canonicalConceptId'] = 'canonical:C11'
            elif change == 'boundary': self.data['boundarySnapshot']['adopted'] = True
            elif change == 'relation': self.data['relationSnapshot']['state'] = 'EXPERT_APPROVED'
            else: self.data['terminologyComparison']['adopted'] = True
            self.deny('INITIAL_SUPPLEMENT_HISTORY_CHANGED')

    def test_m11_m21_locator_period_hash_and_actual_mapping_state_are_preserved(self):
        for key, value in (('mappingCandidateRef', 'M12'), ('matchKind', 'IDENTICAL_SCOPE'),
            ('effectiveStartInclusive', '2025-01-01'), ('sourceSha256FromBaseline', '0' * 64),
            ('officialExamItemId', 'official:approved'), ('expertReviewer', '이기영')):
            self.data = copy.deepcopy(self.original)
            self.data['mappingComparisons'][0][key] = value
            self.deny('INITIAL_SUPPLEMENT_HISTORY_CHANGED')
        self.data = copy.deepcopy(self.original)
        self.data['mappingComparisons'][0]['sourceLocatorFromBaseline']['detailRaw'] = 'different item'
        self.deny('INITIAL_SUPPLEMENT_HISTORY_CHANGED')

    def test_initial_rights_unknown_cannot_gain_any_reuse_permission(self):
        for index in range(4):
            for action in ('store', 'transform', 'display', 'redistribute', 'commercialUse'):
                self.data = copy.deepcopy(self.original)
                self.data['rightsReviews'][index]['allowedActions'][action] = True
                self.deny('INITIAL_SUPPLEMENT_HISTORY_CHANGED')
        self.data = copy.deepcopy(self.original)
        self.data['derivedEditorialContentRights']['permissionEvidence'] = 'claimed:grant'
        self.deny('INITIAL_SUPPLEMENT_HISTORY_CHANGED')

    def test_initial_named_assignment_and_no_new_qnet_body_claim_stay_historical(self):
        self.data['reviewAssignment']['judgmentAuthor'] = '이기영'
        self.deny('INITIAL_SUPPLEMENT_HISTORY_CHANGED')
        self.data = copy.deepcopy(self.original)
        self.data['officialSourceContext']['freshQnetBodyRead'] = True
        self.deny('INITIAL_SUPPLEMENT_HISTORY_CHANGED')

    def test_unknown_fields_in_historical_objects_are_also_rejected(self):
        for key in ('reviewAssignment', 'baseline', 'editorialConclusion', 'changeBoundary', 'validation'):
            self.data = copy.deepcopy(self.original)
            self.data[key]['humanApprovalId'] = 'claim'
            self.deny('INITIAL_SUPPLEMENT_HISTORY_CHANGED')

    def test_followup_is_bound_to_existing_paper_reference_and_prior_inspection(self):
        for key, value in (('inspectionId', 'other'), ('existingReferenceId', 'C11-REF03'),
            ('priorInspectionStatus', 'WHOLE_PAPER_VERIFIED'), ('baselineSupplementBlobSha', '0' * 40),
            ('baselineCommit', '0' * 40)):
            self.data = copy.deepcopy(self.original)
            self.body()[key] = value
            self.deny(':const')
        self.data = copy.deepcopy(self.original)
        self.data['currentPaperReadingSummary']['latestInspectionId'] = 'other'
        self.deny(':const')

    def test_followup_does_not_impersonate_named_reviewer_or_canonical_approval(self):
        for key, value in (('judgmentAuthor', '이기영'), ('namedReviewer', 'unknown'),
            ('method', 'HUMAN_EXPERT_REVIEW'), ('isHumanPersonalAttestation', True), ('isCanonicalApproval', True)):
            self.data = copy.deepcopy(self.original)
            self.body()[key] = value
            self.deny(':const')

    def test_author_linked_copy_is_not_publisher_capture_or_signed_identity(self):
        for key, value in (('sourceRole', 'PUBLISHER_AUTHENTICATED_COPY'), ('publisherFetchResult', 'PDF_CAPTURED'),
            ('linkedPdfUrl', 'https://example.com/paper.pdf'), ('authorPapersPage', 'https://example.com/'),
            ('fileSha256', '0' * 64), ('fileSizeBytes', 1), ('pdfPageCount', 18)):
            self.data = copy.deepcopy(self.original)
            self.body()['acquisition'][key] = value
            self.deny(':const')
        self.data = copy.deepcopy(self.original)
        self.body()['acquisition']['publisherSignatureVerified'] = True
        self.deny(':additionalProperties')

    def test_publication_metadata_and_preservation_names_are_recorded_identity(self):
        for key, value in (('author', 'other'), ('volume', 3), ('printedPages', '1–17')):
            self.data = copy.deepcopy(self.original)
            self.body()['acquisition']['publication'][key] = value
            self.deny(':const')
        self.data = copy.deepcopy(self.original)
        self.body()['acquisition']['preservation']['fileName'] = 'other.pdf'
        self.deny(':const')

    def test_selected_reading_cannot_claim_whole_paper_proofs_or_algorithm_execution(self):
        for key in ('allPaperPagesRead', 'proofsIndependentlyValidated', 'algorithmsExecuted'):
            self.data = copy.deepcopy(self.original)
            self.body()['readingScope'][key] = True
            self.deny(':const')
        self.data = copy.deepcopy(self.original)
        self.body()['readingScope']['bodySectionsRead'][1] = '8. Entire paper verified'
        self.deny(':const')
        self.data = copy.deepcopy(self.original)
        self.data['currentPaperReadingSummary']['wholePaperVerified'] = True
        self.deny(':const')

    def test_printed_and_physical_page_offsets_are_not_interchangeable(self):
        for key, value in (('printedPage', 264), ('pdfPhysicalPage1Based', 5), ('section', '8')):
            self.data = copy.deepcopy(self.original)
            self.body()['readingScope']['pinpoints'][0][key] = value
            self.deny()
        self.data = copy.deepcopy(self.original)
        self.body()['readingScope']['pinpoints'][1]['pdfPhysicalPage1Based'] = 4
        self.deny('PINPOINT_SET_CHANGED')

    def test_visual_page_scope_cannot_add_unread_pages_or_boolean_integer_alias(self):
        for pages in ([1, 4, 6, 7], [1, 4, 7], [True, 4, 6]):
            self.data = copy.deepcopy(self.original)
            self.body()['readingScope']['renderedAndVisuallyCheckedPdfPages1Based'] = pages
            self.deny()

    def test_formal_finding_ids_and_definition_theorem_roles_are_bound(self):
        for change in ('missing', 'duplicate', 'unknown', 'theorem_as_definition'):
            self.data = copy.deepcopy(self.original)
            rows = self.body()['formalFindings']
            if change == 'missing': rows.pop()
            elif change == 'duplicate': rows[1]['findingId'] = 'NF01'
            elif change == 'unknown': rows[0]['findingId'] = 'NF04'
            else: rows[2]['kind'] = 'PRIMARY_BODY_DEFINITION_OBSERVED'
            self.deny()

    def test_findings_never_become_exam_scope_assertions_or_independent_proofs(self):
        for index in range(3):
            self.data = copy.deepcopy(self.original)
            self.body()['formalFindings'][index]['isOfficialExamScopeAssertion'] = True
            self.deny(':const')
        self.data = copy.deepcopy(self.original)
        self.body()['formalFindings'][2]['kind'] = 'THEOREM_PROVED'
        self.deny(':enum')
        self.data = copy.deepcopy(self.original)
        self.body()['formalFindings'][0]['pdfPhysicalPage1Based'] = 7
        self.deny(':const')

    def test_conflict_rejection_and_unverified_upstream_correction_are_preserved(self):
        for key, value in (('existingConflictRef', 'other'), ('decisionPreserved', 'NORMAL_FORMS_EQUIVALENT'),
                           ('upstreamCorrectionVerified', True)):
            self.data = copy.deepcopy(self.original)
            self.body()['conflictHandling'][key] = value
            self.deny(':const')

    def test_copyright_notice_does_not_establish_grant_applicability(self):
        self.body()['copyrightNoticeObservation']['isGrantApplicabilityVerified'] = True
        self.deny(':const')
        self.data = copy.deepcopy(self.original)
        self.data['currentPaperReadingSummary']['copyrightReuseAuthorized'] = True
        self.deny(':const')

    def test_paper_file_use_rights_are_separate_from_the_existing_abstract_rights(self):
        for key, value in (('sameWorkRightsSubjectRef', 'C11-REF01'), ('resourceUrl', 'https://example.com'),
            ('rightsStatus', 'AUTHORIZED'), ('publicationDecision', 'PUBLISHABLE'),
            ('verifiedRightsHolder', 'ACM'), ('permissionEvidence', 'claimed'), ('reviewer', '이기영')):
            self.data = copy.deepcopy(self.original)
            self.body()['fileUseScopeReview'][key] = value
            self.deny()
        for key in ('store', 'transform', 'display', 'redistribute', 'commercialUse'):
            self.data = copy.deepcopy(self.original)
            self.body()['fileUseScopeReview']['allowedActions'][key] = True
            self.deny(':type')

    def test_no_new_concepts_adoptions_mapping_writes_or_source_assets_in_git(self):
        for key, value in self.original['paperBodyFollowups'][0]['changeBoundary'].items():
            self.data = copy.deepcopy(self.original)
            self.body()['changeBoundary'][key] = True if type(value) is bool else 1
            self.deny(':const')

    def test_extra_rounds_findings_and_unknown_fields_cannot_be_ignored(self):
        self.body()['formalFindings'].append({**self.body()['formalFindings'][0], 'findingId': 'NF04'})
        self.deny(':maxItems')
        self.data = copy.deepcopy(self.original)
        extra = copy.deepcopy(self.body())
        extra['notationLimit'] = 'extra recorded text'
        self.data['paperBodyFollowups'].append(extra)
        self.deny(':maxItems')
        for path in ((), ('currentPaperReadingSummary',), ('paperBodyFollowups', 0),
                     ('paperBodyFollowups', 0, 'acquisition'), ('paperBodyFollowups', 0, 'readingScope')):
            self.data = copy.deepcopy(self.original)
            target = self.data
            for k in path: target = target[k]
            target['expertApprovalId'] = 'claimed'
            self.deny(':additionalProperties')

    def test_empty_findings_limits_and_remaining_evidence_fail(self):
        for path, value in ((('remainingUnverified',), []), (('notationLimit',), ''),
            (('formalFindings', 0, 'summaryKo'), ''), (('fileUseScopeReview', 'note'), '')):
            self.data = copy.deepcopy(self.original)
            target = self.body()
            for k in path[:-1]: target = target[k]
            target[path[-1]] = value
            self.deny()

    def test_baseline_paths_are_explicit_and_bytes_are_verified(self):
        for name, source in (('core_path', DEFAULT_INPUT), ('revision_path', DEFAULT_RECOMPARISON)):
            with tempfile.TemporaryDirectory() as directory:
                p = Path(directory) / 'baseline.json'
                p.write_bytes(source.read_bytes() + b'\n')
                self.deny('BASELINE_BYTES_CHANGED', **{name: p})

    def test_cli_valid_rejected_and_malformed_inputs_have_distinct_exit_codes(self):
        script = str(ROOT / 'scripts/qnet_c11_recorded_evidence_validation.py')
        with tempfile.TemporaryDirectory() as directory:
            p = Path(directory) / 'evidence.json'
            for value, code in ((self.original, 0), ({**self.original, 'publicationDecision': 'PUBLISHABLE'}, 1)):
                p.write_text(json.dumps(value), encoding='utf-8')
                result = subprocess.run([sys.executable, script, str(p)], cwd=directory, capture_output=True, text=True)
                self.assertEqual(result.returncode, code, result.stderr)
                self.assertNotIn('Traceback', result.stderr)
            for raw in ('{broken', '{"x":0,"x":1}', '{"x":NaN}'):
                p.write_text(raw, encoding='utf-8')
                result = subprocess.run([sys.executable, script, str(p)], capture_output=True, text=True)
                self.assertEqual(result.returncode, 2)
            p.write_text(json.dumps(self.original), encoding='utf-8')
            result = subprocess.run([sys.executable, script, str(p), '--revision', str(p) + '.missing'], capture_output=True, text=True)
            self.assertEqual(result.returncode, 2)


if __name__ == '__main__':
    unittest.main()
