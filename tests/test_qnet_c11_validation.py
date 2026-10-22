"""C11 supplemental references and partial paper reads cannot grant authority."""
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
from qnet_revision_validation import DEFAULT_REVISION
from qnet_c11_validation import DEFAULT_C11, validate_c11


class QnetC11Tests(unittest.TestCase):
    def setUp(self):
        self.original = load_json(DEFAULT_C11)
        self.data = copy.deepcopy(self.original)

    def followup(self):
        return self.data['paperBodyFollowups'][0]

    def deny(self, fragment=None, **paths):
        errors = validate_c11(self.data, **paths)
        self.assertTrue(errors, 'Invalid C11 evidence passed')
        if fragment:
            self.assertTrue(any(fragment in e for e in errors), errors)

    def test_actual_data_passes_without_mutation_and_baseline_counts_stay_separate(self):
        before = tuple(p.read_bytes() for p in (DEFAULT_INPUT, DEFAULT_REVISION, DEFAULT_C11))
        self.assertEqual(validate_c11(self.data), [])
        self.assertEqual(self.data, self.original)
        self.assertEqual(before, tuple(p.read_bytes() for p in (DEFAULT_INPUT, DEFAULT_REVISION, DEFAULT_C11)))
        revised = load_json(DEFAULT_REVISION)
        self.assertEqual((len(revised['conceptCandidates']), len(revised['technicalDefinitionReferences']), len(revised['rightsReviewItems'])), (17, 18, 20))
        self.assertEqual((len(self.data['technicalReferences']), len(self.data['rightsReviews'])), (4, 4))

    def test_current_findings_can_reorder_and_edit_summary_without_changing_scope(self):
        self.followup()['formalFindings'].reverse()
        self.followup()['formalFindings'][0]['summaryKo'] = '정리의 진술에 한정한 편집 설명.'
        self.assertEqual(validate_c11(self.data), [])

    def test_reference_claim_mapping_and_rights_ids_cannot_duplicate_rename_or_disappear(self):
        for field, key in (('technicalReferences', 'referenceId'), ('claimComparisons', 'claimId'),
                           ('mappingComparisons', 'mappingCandidateRef'), ('rightsReviews', 'rightsSubjectRef')):
            for kind in ('duplicate', 'rename', 'missing', 'extra'):
                with self.subTest(field=field, kind=kind):
                    self.data = copy.deepcopy(self.original); rows = self.data[field]
                    if kind == 'duplicate': rows[1][key] = rows[0][key]
                    elif kind == 'rename': rows[0][key] = 'B19'
                    elif kind == 'missing': rows.pop()
                    else: rows.append(copy.deepcopy(rows[0]))
                    self.deny()

    def test_dangling_and_cross_namespace_references_fail(self):
        for target, key, value in (('claim', 'referenceIds', ['B09']), ('claim', 'referenceIds', ['C11-REF99']),
                                   ('conflict', 'counterEvidenceReferenceId', 'B16'),
                                   ('rights', 'rightsSubjectRef', 'C11-REF99')):
            self.data = copy.deepcopy(self.original)
            row = {'claim': self.data['claimComparisons'][0], 'conflict': self.data['sourceConflictReview'],
                   'rights': self.data['rightsReviews'][0]}[target]
            row[key] = value; self.deny()
        self.data = copy.deepcopy(self.original); self.followup()['existingReferenceId'] = 'C11-REF03'; self.deny()

    def test_original_abstract_status_is_history_not_overwritten_by_body_read(self):
        self.data['technicalReferences'][3]['inspectionStatus'] = 'FULL_PAPER_VERIFIED'; self.deny('initialHistory')
        self.data = copy.deepcopy(self.original); self.data['technicalReferences'][3]['fileSha256'] = self.followup()['acquisition']['fileSha256']; self.deny('initialHistory')
        self.data = copy.deepcopy(self.original); self.followup()['priorInspectionStatus'] = 'FULL_PAPER_VERIFIED'; self.deny()

    def test_definition_boundary_relation_and_unadopted_snapshots_are_preserved(self):
        for field, key, value in (('definitionSnapshot', 'definitionKo', '새 정의'),
                                 ('definitionSnapshot', 'canonicalConceptId', 'canonical:C11'),
                                 ('boundarySnapshot', 'adopted', True), ('boundarySnapshot', 'decision', 'APPROVED'),
                                 ('relationSnapshot', 'state', 'EXPERT_APPROVED'),
                                 ('relationSnapshot', 'targetCandidateRef', 'C09-A')):
            self.data = copy.deepcopy(self.original); self.data[field][key] = value; self.deny()

    def test_mapping_locator_period_hash_and_m11_m21_scope_remain_unchanged(self):
        for key, value in (('sourceId', 'qnet-info-process-engineer-2027-2029'),
                           ('effectiveStartInclusive', '2025-01-01'), ('effectiveEndInclusive', '2030-01-01'),
                           ('sourceSha256FromBaseline', '0' * 64), ('candidateRef', 'C10'),
                           ('mappingStage', 'EXPERT_APPROVED'), ('matchKind', 'IDENTICAL_SCOPE'),
                           ('officialExamItemId', 'official:1')):
            self.data = copy.deepcopy(self.original); self.data['mappingComparisons'][0][key] = value; self.deny()
        self.data = copy.deepcopy(self.original); self.data['mappingComparisons'][0]['sourceLocatorFromBaseline']['detailSiblingPosition'] = 1; self.deny()

    def test_product_terminology_and_rejected_conflict_cannot_become_equivalence(self):
        self.data['terminologyComparison']['decision'] = 'IDENTICAL_SCOPE'; self.deny()
        self.data = copy.deepcopy(self.original); self.data['sourceConflictReview']['editorialDecision'] = 'ADOPT_FORMAL_DEFINITION'; self.deny()
        self.data = copy.deepcopy(self.original); self.followup()['conflictHandling']['upstreamCorrectionVerified'] = True; self.deny()
        self.data = copy.deepcopy(self.original); self.followup()['conflictHandling']['decisionPreserved'] = 'APPROVED'; self.deny()

    def test_ai_identity_and_absence_of_personal_attestation_hold_in_both_layers(self):
        for layer in ('initial', 'followup'):
            for key, value in (('judgmentAuthor', '이기영'), ('namedReviewer', '다른 사람'),
                               ('method', 'HUMAN_EXPERT_REVIEW'), ('isHumanPersonalAttestation', True),
                               ('isCanonicalApproval', True)):
                self.data = copy.deepcopy(self.original)
                row = self.data['reviewAssignment'] if layer == 'initial' else self.followup()
                row[key] = value; self.deny()

    def test_all_canonical_counters_adoption_and_git_artifact_flags_stay_closed(self):
        for layer in ('initial', 'followup'):
            template = self.original['changeBoundary'] if layer == 'initial' else self.original['paperBodyFollowups'][0]['changeBoundary']
            for key, value in template.items():
                self.data = copy.deepcopy(self.original)
                row = self.data['changeBoundary'] if layer == 'initial' else self.followup()['changeBoundary']
                row[key] = not value if isinstance(value, bool) else value + 1
                self.deny()
        self.data = copy.deepcopy(self.original); self.data['editorialConclusion']['boundaryAdopted'] = True; self.deny()

    def test_source_rights_all_actions_and_derived_rights_cannot_gain_permissions(self):
        for i in range(4):
            for key in ('store', 'transform', 'display', 'redistribute', 'commercialUse'):
                self.data = copy.deepcopy(self.original); self.data['rightsReviews'][i]['allowedActions'][key] = True; self.deny()
        for field, key, value in (('rightsReviews', 'rightsStatus', 'AUTHORIZED'),
                                 ('rightsReviews', 'rightsReviewer', '이기영'),
                                 ('derivedEditorialContentRights', 'permissionEvidence', 'claimed:permission')):
            self.data = copy.deepcopy(self.original)
            row = self.data[field][0] if field == 'rightsReviews' else self.data[field]
            row[key] = value; self.deny()

    def test_copyright_notice_and_abstract_rights_do_not_authorize_file_use(self):
        for key, value in (('rightsStatus', 'AUTHORIZED'), ('publicationDecision', 'PUBLISH'),
                           ('licenseOrPermissionBasis', 'notice observed'), ('reviewer', '이기영'),
                           ('permissionEvidence', 'abstract-page')):
            self.data = copy.deepcopy(self.original); self.followup()['fileUseScopeReview'][key] = value; self.deny()
        self.data = copy.deepcopy(self.original); self.followup()['fileUseScopeReview']['allowedActions']['store'] = True; self.deny()
        self.data = copy.deepcopy(self.original); self.followup()['copyrightNoticeObservation']['isGrantApplicabilityVerified'] = True; self.deny()
        self.data = copy.deepcopy(self.original); self.data['currentPaperReadingSummary']['copyrightReuseAuthorized'] = True; self.deny()

    def test_author_copy_cannot_become_successful_publisher_or_signed_checksum(self):
        for key, value in (('publisherFetchResult', 'SUCCESS'), ('sourceRole', 'PUBLISHER_AUTHENTICATED_COPY'),
                           ('linkedPdfUrl', 'https://example.org/paper.pdf'), ('fileSha256', '0' * 64),
                           ('fileSizeBytes', 1288348), ('pdfPageCount', 18)):
            self.data = copy.deepcopy(self.original); self.followup()['acquisition'][key] = value; self.deny()
        self.data = copy.deepcopy(self.original); self.followup()['acquisition']['publisherChecksumVerified'] = True; self.deny()

    def test_selected_read_never_implies_all_pages_proofs_algorithms_or_exam_scope(self):
        for key in ('allPaperPagesRead', 'proofsIndependentlyValidated', 'algorithmsExecuted'):
            self.data = copy.deepcopy(self.original); self.followup()['readingScope'][key] = True; self.deny()
        self.data = copy.deepcopy(self.original); self.data['currentPaperReadingSummary']['wholePaperVerified'] = True; self.deny()
        for i in range(3):
            self.data = copy.deepcopy(self.original); self.followup()['formalFindings'][i]['isOfficialExamScopeAssertion'] = True; self.deny()
        self.data = copy.deepcopy(self.original); self.data['officialSourceContext']['freshQnetBodyRead'] = True; self.deny()

    def test_finding_ids_kind_and_inspected_page_binding_fail_when_changed(self):
        for kind in ('duplicate', 'rename', 'missing', 'extra'):
            self.data = copy.deepcopy(self.original); rows = self.followup()['formalFindings']
            if kind == 'duplicate': rows[1]['findingId'] = 'NF01'
            elif kind == 'rename': rows[0]['findingId'] = 'NF99'
            elif kind == 'missing': rows.pop()
            else:
                row = copy.deepcopy(rows[0]); row['findingId'] = 'NF04'; rows.append(row)
            self.deny()
        for key, value in (('kind', 'THEOREM_INDEPENDENTLY_PROVED'), ('printedPage', 268),
                           ('pdfPhysicalPage1Based', 7), ('section', '8')):
            self.data = copy.deepcopy(self.original); self.followup()['formalFindings'][2][key] = value; self.deny()

    def test_page_offset_visual_read_and_theorem_context_cannot_expand(self):
        self.followup()['readingScope']['pinpoints'][0]['printedPage'] = 264; self.deny()
        self.data = copy.deepcopy(self.original); self.followup()['readingScope']['renderedAndVisuallyCheckedPdfPages1Based'].append(7); self.deny()
        self.data = copy.deepcopy(self.original); self.followup()['readingScope']['bodySectionsRead'].append('8. Generalizations'); self.deny()
        self.data = copy.deepcopy(self.original); self.followup()['remainingUnverified'] = []; self.deny()

    def test_required_history_followup_summary_and_validation_claims_cannot_disappear(self):
        for key in ('technicalReferences', 'rightsReviews', 'paperBodyFollowups', 'currentPaperReadingSummary'):
            self.data = copy.deepcopy(self.original); self.data.pop(key); self.deny(':required')
        self.data = copy.deepcopy(self.original); self.followup()['validation']['checksPassed'] = 99; self.deny()
        self.data = copy.deepcopy(self.original); self.data['validation']['checks'][0] = 'claimed:new-check'; self.deny()
        self.data = copy.deepcopy(self.original); self.data['paperBodyFollowups'].append(copy.deepcopy(self.followup())); self.deny()

    def test_actual_baseline_bytes_and_claimed_paths_cannot_be_substituted(self):
        self.data['baseline']['revisedBundleBlobSha'] = '0' * 40; self.deny()
        self.data = copy.deepcopy(self.original); self.data['baseline']['revisedBundlePath'] = '/tmp/other.json'; self.deny()
        self.data = copy.deepcopy(self.original)
        with tempfile.TemporaryDirectory() as d:
            for key, source in (('core_path', DEFAULT_INPUT), ('revision_path', DEFAULT_REVISION)):
                path = Path(d) / 'modified.json'; path.write_bytes(source.read_bytes() + b'\n')
                self.deny('C11_BASELINE_BYTES_CHANGED', **{key: path})

    def test_unknown_fields_numeric_boolean_and_malformed_values_fail_cleanly(self):
        for target in ('root', 'history', 'followup', 'finding', 'fileRights', 'summary'):
            self.data = copy.deepcopy(self.original)
            row = {'root': self.data, 'history': self.data['rightsReviews'][0],
                   'followup': self.followup(), 'finding': self.followup()['formalFindings'][0],
                   'fileRights': self.followup()['fileUseScopeReview'], 'summary': self.data['currentPaperReadingSummary']}[target]
            row['expertApprovalId'] = 'claimed:approval'; self.deny()
        self.data = copy.deepcopy(self.original); self.followup()['formalFindings'][0]['pdfPhysicalPage1Based'] = True; self.deny(':type')
        for value in (None, [], 0, 'text'):
            self.assertTrue(validate_c11(value))
        for value in (None, [], {}, 0):
            self.data = copy.deepcopy(self.original); self.followup()['formalFindings'][0]['findingId'] = value; self.deny()
        self.data = copy.deepcopy(self.original); self.followup()['readingScope']['pinpoints'][0] = []; self.deny()

    def test_cli_valid_invalid_json_and_missing_baseline_exit_codes(self):
        script = str(ROOT / 'scripts/qnet_c11_validation.py')
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / 'supplement.json'
            for data, code in ((self.original, 0), ({**self.original, 'publicationDecision': 'PUBLISH'}, 1)):
                path.write_text(json.dumps(data), encoding='utf-8')
                result = subprocess.run([sys.executable, script, str(path)], cwd=d, capture_output=True, text=True)
                self.assertEqual(result.returncode, code, result.stderr)
            for raw in ('{broken', '{"x":NaN}', '{"x":1,"x":2}'):
                path.write_text(raw, encoding='utf-8'); result = subprocess.run([sys.executable, script, str(path)], capture_output=True, text=True)
                self.assertEqual(result.returncode, 2, result.stderr)
            path.write_text(json.dumps(self.original), encoding='utf-8')
            result = subprocess.run([sys.executable, script, str(path), '--revision', str(path) + '.missing'], capture_output=True, text=True)
            self.assertEqual(result.returncode, 2, result.stderr)
            self.assertNotIn('Traceback', result.stderr)


if __name__ == '__main__':
    unittest.main()
