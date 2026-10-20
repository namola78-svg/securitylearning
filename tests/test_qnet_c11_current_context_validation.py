"""Newer unrelated revisions cannot silently change C11 bindings or authority."""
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
from qnet_c11_recorded_evidence_validation import DEFAULT_C11
from qnet_recorded_snapshot_validation import DEFAULT_RECOMPARISON
from qnet_worksheet_validation import DEFAULT_WORKSHEET
from qnet_c11_current_context_validation import context_errors, validate_current_context


class C11CurrentContextTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.historical = load_json(DEFAULT_RECOMPARISON)

    def setUp(self):
        self.current = copy.deepcopy(self.historical)

    def deny(self):
        self.assertTrue(context_errors(self.current, self.historical))

    def row(self, key, id_key, identifier):
        return next(row for row in self.current[key] if row[id_key] == identifier)

    def test_actual_checkout_reuses_both_c11_validators_without_mutation(self):
        paths = (DEFAULT_C11, DEFAULT_INPUT, DEFAULT_RECOMPARISON, DEFAULT_WORKSHEET)
        before = [p.read_bytes() for p in paths]
        self.assertEqual(validate_current_context(ROOT), [])
        self.assertEqual([p.read_bytes() for p in paths], before)

    def test_source_paths_reject_core_byte_changes_and_partial_paper_promotion(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for source in (DEFAULT_C11, DEFAULT_INPUT, DEFAULT_RECOMPARISON, DEFAULT_WORKSHEET):
                target = root / source.relative_to(ROOT)
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(source.read_bytes())
            core = root / DEFAULT_INPUT.relative_to(ROOT)
            core.write_bytes(core.read_bytes() + b'\n')
            self.assertIn('C11_CURRENT_CORE_BYTES_CHANGED', validate_current_context(root))
            core.write_bytes(DEFAULT_INPUT.read_bytes())
            evidence = load_json(DEFAULT_C11)
            evidence['currentPaperReadingSummary']['wholePaperVerified'] = True
            (root / DEFAULT_C11.relative_to(ROOT)).write_text(json.dumps(evidence), encoding='utf-8')
            self.assertTrue(validate_current_context(root))
            result = subprocess.run([sys.executable, str(ROOT / 'scripts/qnet_c11_current_context_validation.py'),
                                     str(root)], capture_output=True, text=True)
            self.assertEqual(result.returncode, 1)
            self.assertNotIn('Traceback', result.stderr)

    def test_unrelated_c12_revision_is_allowed_without_claiming_full_validation(self):
        self.current['bundleRevision'] = 'revision-3'
        self.current['definitionRevisionRounds'] = [{'outOfC11Scope': True}]
        self.row('conceptCandidates', 'candidateId', 'C12')['definitionKo'] = 'unrelated draft'
        before = copy.deepcopy(self.current)
        self.assertEqual(context_errors(self.current, self.historical), [])
        self.assertEqual(self.current, before)

    def test_c11_full_definition_and_ai_assessment_cannot_drift(self):
        for key, value in (('definitionKo', 'changed'), ('canonicalConceptId', 'canonical:C11'),
                           ('expertReviewer', '이기영'), ('rightsStatus', 'AUTHORIZED')):
            self.current = copy.deepcopy(self.historical)
            self.row('conceptCandidates', 'candidateId', 'C11')[key] = value
            self.deny()

    def test_m11_m21_full_locator_period_and_state_are_preserved(self):
        for mid in ('M11', 'M21'):
            for key, value in (('sourceLocator', {}), ('effectiveStartInclusive', '2025-01-01'),
                               ('sourceSha256FromBaseline', '0' * 64), ('matchKind', 'IDENTICAL_SCOPE')):
                self.current = copy.deepcopy(self.historical)
                self.row('mappingCandidates', 'mappingCandidateId', mid)[key] = value
                self.deny()

    def test_r04_cannot_be_adopted_in_a_newer_revision(self):
        self.row('conceptRelationCandidates', 'relationCandidateId', 'R04')['state'] = 'EXPERT_APPROVED'
        self.deny()

    def test_missing_duplicate_or_malformed_selected_arrays_fail_closed(self):
        for key in ('conceptCandidates', 'mappingCandidates', 'conceptRelationCandidates'):
            for value in (None, {}, [None], [{'candidateId': []}], []):
                self.current = copy.deepcopy(self.historical)
                self.current[key] = value
                self.deny()
            self.current = copy.deepcopy(self.historical)
            self.current[key].append(copy.deepcopy(self.current[key][0]))
            self.deny()
        self.assertTrue(context_errors([], self.historical))

    def test_reference_and_rights_records_cannot_be_replaced(self):
        for key in ('officialSources', 'technicalDefinitionReferences', 'rightsReviewItems'):
            self.current = copy.deepcopy(self.historical)
            self.current[key][0]['extraApproval'] = True
            self.deny()

    def test_approval_counters_reject_boolean_alias_and_any_promotion(self):
        for key in ('canonicalWrites', 'officialMappingsCreated', 'mappingPromotions',
                    'personalHumanAttestations', 'canonicalApprovals'):
            for value in (False, 1):
                self.current = copy.deepcopy(self.historical)
                self.current[key] = value
                self.deny()

    def test_global_assignment_rights_and_publication_cannot_gain_authority(self):
        for key, value in (('reviewAssignment', {}), ('rightsStatus', 'AUTHORIZED'),
                           ('publicationDecision', 'PUBLISHABLE'), ('publicationBoundary', {})):
            self.current = copy.deepcopy(self.historical)
            self.current[key] = value
            self.deny()

    def test_cli_missing_source_is_input_error_and_baseline_success_is_scoped(self):
        script = str(ROOT / 'scripts/qnet_c11_current_context_validation.py')
        with tempfile.TemporaryDirectory() as directory:
            result = subprocess.run([sys.executable, script, directory], capture_output=True, text=True)
            self.assertEqual(result.returncode, 2)
            self.assertNotIn('Traceback', result.stderr)
        result = subprocess.run([sys.executable, script], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('wholeRevisionValidated=false', result.stdout)
        self.assertIn('pdfRehashed=false', result.stdout)

    def test_current_br02_and_baseline_provenance_cannot_gain_authority(self):
        self.row('boundaryProposalDisposition', 'boundaryProposalRef', 'BR02')['canonicalAdoption'] = True
        self.deny()
        for field in ('baseline', 'createdOn', 'timeZone'):
            with self.subTest(field=field):
                self.current = copy.deepcopy(self.historical)
                self.current[field] = 'changed provenance'
                self.deny()

    def test_complete_collection_ids_cannot_drop_or_invent_non_target_rows(self):
        for field in ('conceptCandidates', 'mappingCandidates', 'conceptRelationCandidates',
                      'boundaryProposalDisposition'):
            with self.subTest(field=field):
                self.current = copy.deepcopy(self.historical)
                self.current[field].pop(0)
                errors = context_errors(self.current, self.historical)
                self.assertIn(field + ':C11_CURRENT_ID_SET_CHANGED', errors)

    def test_false_whole_paper_or_permission_summary_cannot_hide_behind_false_booleans(self):
        for text in ('Whole paper and proofs independently verified.', 'Copyright reuse permission granted.'):
            with self.subTest(claim=text), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                for source in (DEFAULT_C11, DEFAULT_INPUT, DEFAULT_RECOMPARISON, DEFAULT_WORKSHEET):
                    target = root / source.relative_to(ROOT)
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_bytes(source.read_bytes())
                data = load_json(DEFAULT_C11)
                data['paperBodyFollowups'][0]['formalFindings'][2]['summaryKo'] = text
                (root / DEFAULT_C11.relative_to(ROOT)).write_text(json.dumps(data), encoding='utf-8')
                self.assertIn('C11_CURRENT_EVIDENCE_BYTES_CHANGED', validate_current_context(root))

    def test_current_worksheet_is_actually_read_and_cannot_claim_human_approval(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for source in (DEFAULT_C11, DEFAULT_INPUT, DEFAULT_RECOMPARISON, DEFAULT_WORKSHEET):
                target = root / source.relative_to(ROOT)
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(source.read_bytes())
            worksheet_path = root / DEFAULT_WORKSHEET.relative_to(ROOT)
            data = load_json(worksheet_path)
            data['delegatedAssessmentSummary']['completedPersonalHumanAttestations'] = 1
            worksheet_path.write_text(json.dumps(data), encoding='utf-8')
            self.assertIn('C11_CURRENT_WORKSHEET_BYTES_CHANGED', validate_current_context(root))
            worksheet_path.unlink()
            result = subprocess.run([sys.executable, str(ROOT / 'scripts/qnet_c11_current_context_validation.py'),
                                     str(root)], capture_output=True, text=True)
            self.assertEqual(result.returncode, 2)
            self.assertNotIn('Traceback', result.stderr)


if __name__ == '__main__':
    unittest.main()
