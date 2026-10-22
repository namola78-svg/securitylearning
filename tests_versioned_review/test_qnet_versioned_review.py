"""Synthetic mutation/completeness checks; no real human review is performed."""
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import qnet_versioned_review as v


class VersionedReviewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.saved = v.load_json(ROOT / v.WORKSHEET)

    def setUp(self):
        self.doc = deepcopy(self.saved)

    def row(self, target):
        return next(r for r in self.doc['reviewItems'] if r['subject']['targetId'] == target)

    def reject(self, **kwargs):
        with self.assertRaises((ValueError, TypeError, KeyError)):
            v.validate(self.doc, **kwargs)

    def synthetic_record(self, target='C12'):
        row = self.row(target)
        # Fictional fixture record. It is never written to the real worksheet.
        row['humanReview'] = {
            'reviewerName': '이기영', 'reviewerOrganization': 'SYNTHETIC_TEST_ONLY',
            'reviewerExpertise': 'SYNTHETIC_TEST_ONLY', 'judgmentAuthor': '이기영',
            'method': 'HUMAN_DIRECT', 'reviewedAt': '2026-10-23T01:00:00+09:00',
            'decision': 'NEEDS_MORE_EVIDENCE', 'rationale': 'SYNTHETIC_TEST_ONLY',
            'evidenceReferences': [{'reference': 'SYNTHETIC_TEST_ONLY', 'pinpoint': 'fixture', 'reviewedScope': 'fixture'}],
            'reviewScope': {'included': 'fixture', 'excluded': 'fixture', 'unresolved': 'fixture'},
            'reviewedSubjectBinding': row['subjectBindingSha256'],
            'personalDirectReviewAttestation': True,
        }
        self.doc['completionSnapshot']['completedHumanReviews'] = 1
        return row['humanReview']

    def test_saved_pending_handoff(self):
        result = v.validate(self.doc)
        self.assertEqual(result['completedHumanReviews'], 0)
        self.assertFalse(result['reviewerIdentityVerified'])

    def test_all_82_history_items_preserved_and_linked(self):
        old = v.load_json(ROOT / v.OLD)
        archive = self.doc['historicalArchive']['items']
        self.assertEqual(len(archive), 82)
        index = {r['reviewId'] for r in self.doc['reviewItems']}
        for item in archive:
            section, position = item['jsonPointer'].strip('/').split('/')
            original = old[section][int(position)]
            self.assertEqual(item['recordSha256'], v.digest(original))
            self.assertEqual(original['delegatedAssessment']['judgmentAuthor'], 'Codex AI')
            self.assertTrue(set(item['currentReviewIds']) <= index)

    def test_83_pending_rows_without_inherited_judgment(self):
        self.assertEqual(len(self.doc['reviewItems']), 83)
        for row in self.doc['reviewItems']:
            self.assertEqual(row['humanReview'], v.blank_review())
            self.assertIsNone(row['canonicalApproval'])

    def test_split_two_targets_one_historical_item(self):
        item = next(h for h in self.doc['historicalArchive']['items'] if h['worksheetItemId'] == 'CR-C09')
        self.assertEqual(item['currentReviewIds'], ['V3-CONCEPT-C09-A', 'V3-CONCEPT-C09-B'])
        self.assertNotEqual(self.row('C09-A')['subjectBindingSha256'], self.row('C09-B')['subjectBindingSha256'])
        self.assertEqual(self.row('C09-A')['subject']['sourceEditions'], [])
        self.assertEqual(self.row('M09')['subject']['definitions'][0]['candidateId'], 'C09-B')

    def test_priority_c01_c09_c12_and_mapping_targets(self):
        for target in ('C01', 'C09-A', 'C09-B', 'M09', 'C12', 'M12', 'M22'):
            self.assertEqual(self.row(target)['priority']['level'], 'P0')
            self.assertTrue(self.row(target)['priority']['reasons'])

    def test_c12_draft2_and_distinct_editions_pages(self):
        for target, version, page in [('M12', '2026', 8), ('M22', '2027-2029', 7)]:
            subject = self.row(target)['subject']
            self.assertEqual(subject['definitions'][0]['definitionRevision'], 'draft-2')
            self.assertEqual(subject['sourceEditions'][0]['source']['version'], version)
            self.assertEqual(subject['sourceEditions'][0]['sourceLocator']['pdfPhysicalPages'], [page])

    def test_c12_unresolved_state_is_explicit_and_preserved(self):
        for target in ('M12', 'M22'):
            subject = self.row(target)['subject']
            self.assertEqual(subject['recordedState']['mappingStage'], 'PROPOSED')
            self.assertEqual(subject['recordedState']['matchKind'], 'UNRESOLVED')
            self.assertEqual(subject['recordedRecommendationStatus'], 'UNRESOLVED_FOR_DRAFT_2_AFTER_BODY_COMPARISON')
            self.assertIsNone(subject['recordedState']['expertDecision'])

    def test_historical_overlap_cannot_replace_current_unresolved(self):
        self.row('M12')['subject']['recordedState']['matchKind'] = 'OVERLAPPING_SCOPE'
        self.reject()

    def test_c01_partial_evidence_limit_cannot_be_removed(self):
        state = self.row('C01')['subject']['recordedState']
        self.assertIn('B15', state['definitionEvidenceLimits'])
        del state['definitionEvidenceLimits']
        self.reject()

    def test_history_cannot_be_current(self):
        self.doc['reviewItems'][0] = v.load_json(ROOT / v.OLD)['conceptReviewItems'][0]
        self.reject()

    def test_no_history_item_deletion(self):
        self.doc['historicalArchive']['items'].pop()
        self.reject()

    def test_historical_ai_record_hash_cannot_change(self):
        self.doc['historicalArchive']['items'][0]['recordSha256'] = '0' * 64
        self.reject()

    def test_historical_c09_cannot_be_new_target(self):
        self.row('C09-A')['subject']['definitions'][0]['candidateId'] = 'C09'
        self.reject()

    def test_split_binding_cannot_be_reused(self):
        self.row('C09-B')['subjectBindingSha256'] = self.row('C09-A')['subjectBindingSha256']
        self.reject()

    def test_m09_cannot_redirect_to_c09_a(self):
        self.row('M09')['subject']['definitions'] = self.row('C09-A')['subject']['definitions']
        self.reject()

    def test_c12_draft1_cannot_be_reused(self):
        self.row('C12')['subject']['definitions'][0]['definitionRevision'] = 'draft-1'
        self.reject()

    def test_same_revision_changed_definition_is_rejected(self):
        self.row('C12')['subject']['definitions'][0]['definitionKo'] += ' text file'
        self.reject()

    def test_included_scope_cannot_change(self):
        self.row('C01')['subject']['definitions'][0]['includedScope'].append('all DBMS analysis')
        self.reject()

    def test_source_editions_cannot_be_swapped(self):
        self.row('M12')['subject']['sourceEditions'] = deepcopy(self.row('M22')['subject']['sourceEditions'])
        self.reject()

    def test_source_hash_cannot_change(self):
        self.row('M12')['subject']['sourceEditions'][0]['source']['sha256'] = '0' * 64
        self.reject()

    def test_source_locator_cannot_change(self):
        self.row('M22')['subject']['sourceEditions'][0]['sourceLocator']['pdfPhysicalPages'] = [8]
        self.reject()

    def test_duplicate_or_missing_target_is_rejected(self):
        self.doc['reviewItems'][1] = deepcopy(self.doc['reviewItems'][0])
        self.reject()

    def test_unknown_approval_field_is_rejected(self):
        self.row('C12')['expertDecision'] = 'APPROVED'
        self.reject()

    def test_approval_without_review_is_rejected(self):
        self.row('C12')['canonicalApproval'] = 'APPROVED'
        self.reject()

    def test_self_reported_completion_is_rejected(self):
        self.doc['completionSnapshot']['completedHumanReviews'] = 1
        self.reject()

    def test_authority_and_boolean_zero_cannot_change(self):
        self.doc['authorityBoundary']['canonicalApprovals'] = False
        self.reject()

    def test_rights_unknown_is_not_permission(self):
        self.row('WR01')['rightsStatus'] = 'PERMITTED'
        self.reject()

    def test_content_publication_stays_hold(self):
        self.row('M12')['publicationDecision'] = 'PUBLIC'
        self.reject()

    def test_priority_cannot_be_silently_removed(self):
        self.row('C01')['priority'] = {'level': 'P1', 'reasons': []}
        self.reject()

    def test_default_requires_unwritten_even_complete_synthetic_record(self):
        self.synthetic_record()
        self.reject()

    def test_synthetic_complete_record_is_only_structural_pass(self):
        self.synthetic_record()
        result = v.validate(self.doc, allow_recorded=True)
        self.assertEqual(result['completedHumanReviews'], 1)
        self.assertFalse(result['reviewerIdentityVerified'])
        self.assertFalse(result['wholeMeaningVerified'])
        self.assertEqual(result['authorityBoundary'], v.BOUNDARY)

    def test_ai_authorship_cannot_become_human(self):
        self.synthetic_record()['judgmentAuthor'] = 'Codex AI'
        self.reject(allow_recorded=True)

    def test_delegated_method_cannot_become_human(self):
        self.synthetic_record()['method'] = 'AI_DELEGATED_BY_NAMED_REVIEWER'
        self.reject(allow_recorded=True)

    def test_attestation_required(self):
        self.synthetic_record()['personalDirectReviewAttestation'] = None
        self.reject(allow_recorded=True)

    def test_assigned_name_alone_is_not_review(self):
        self.row('C12')['humanReview']['reviewerName'] = '이기영'
        self.reject(allow_recorded=True)

    def test_other_reviewer_not_silently_accepted(self):
        review = self.synthetic_record()
        review['reviewerName'] = review['judgmentAuthor'] = 'SYNTHETIC_OTHER'
        self.reject(allow_recorded=True)

    def test_actual_timestamp_required(self):
        self.synthetic_record()['reviewedAt'] = None
        self.reject(allow_recorded=True)

    def test_timestamp_offset_required(self):
        self.synthetic_record()['reviewedAt'] = '2026-10-23T01:00:00'
        self.reject(allow_recorded=True)

    def test_future_timestamp_rejected(self):
        self.synthetic_record()['reviewedAt'] = '2099-01-01T00:00:00+09:00'
        self.reject(allow_recorded=True)

    def test_historical_date_cannot_attest_current_version(self):
        self.synthetic_record()['reviewedAt'] = '2026-10-20T01:00:00+09:00'
        self.reject(allow_recorded=True)

    def test_evidence_required(self):
        self.synthetic_record()['evidenceReferences'] = []
        self.reject(allow_recorded=True)

    def test_evidence_pinpoint_required(self):
        self.synthetic_record()['evidenceReferences'][0]['pinpoint'] = ' '
        self.reject(allow_recorded=True)

    def test_scope_required(self):
        self.synthetic_record()['reviewScope']['unresolved'] = None
        self.reject(allow_recorded=True)

    def test_rationale_required(self):
        self.synthetic_record()['rationale'] = ' '
        self.reject(allow_recorded=True)

    def test_record_binding_cannot_use_other_target(self):
        self.synthetic_record()['reviewedSubjectBinding'] = self.row('C09-A')['subjectBindingSha256']
        self.reject(allow_recorded=True)

    def test_record_decision_vocabulary_is_closed(self):
        self.synthetic_record()['decision'] = 'CANONICAL_APPROVED'
        self.reject(allow_recorded=True)

    def test_prior_delegated_object_cannot_replace_human_record(self):
        old = v.load_json(ROOT / v.OLD)
        self.row('C12')['humanReview'] = old['conceptReviewItems'][11]['delegatedAssessment']
        self.reject(allow_recorded=True)

    def test_valid_record_does_not_override_unknown_hold(self):
        self.synthetic_record('WR01')['decision'] = 'UNKNOWN'
        result = v.validate(self.doc, allow_recorded=True)
        self.assertEqual(result['authorityBoundary']['reusePermissionsGranted'], 0)

    def test_rights_permission_decision_not_supported(self):
        self.synthetic_record('WR01')['decision'] = 'PERMISSION_GRANTED'
        self.reject(allow_recorded=True)

    def test_duplicate_json_key_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            p = Path(folder) / 'x.json'
            p.write_text('{"decision":null,"decision":"APPROVED"}')
            with self.assertRaises(ValueError):
                v.load_json(p)

    def test_nonfinite_json_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            p = Path(folder) / 'x.json'
            p.write_text('{"decision":NaN}')
            with self.assertRaises(ValueError):
                v.load_json(p)

    def copy_pins(self, folder):
        root = Path(folder)
        for relative in v.PINS:
            target = root / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / relative, target)
        return root

    def test_revision2_overlay_cannot_be_current(self):
        with tempfile.TemporaryDirectory() as folder:
            root = self.copy_pins(folder)
            history = ROOT / 'ontology/history/pr14' / v.CURRENT
            shutil.copyfile(history, root / v.CURRENT)
            with self.assertRaisesRegex(ValueError, 'PINNED_INPUT_MISMATCH'):
                v.validate(self.doc, root)

    def test_historical_ai_change_rejected_at_source(self):
        with tempfile.TemporaryDirectory() as folder:
            root = self.copy_pins(folder)
            p = root / v.OLD
            data = v.load_json(p)
            data['conceptReviewItems'][0]['delegatedAssessment']['judgmentAuthor'] = '이기영'
            p.write_text(json.dumps(data))
            with self.assertRaisesRegex(ValueError, 'PINNED_INPUT_MISMATCH'):
                v.validate(self.doc, root)

    def test_supporting_evidence_tamper_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            root = self.copy_pins(folder)
            p = root / (v.PREFIX + 'C01_EVIDENCE_20261021.json')
            p.write_bytes(p.read_bytes() + b' ')
            with self.assertRaisesRegex(ValueError, 'PINNED_INPUT_MISMATCH'):
                v.validate(self.doc, root)

    def test_missing_input_fails_closed(self):
        with tempfile.TemporaryDirectory() as folder:
            root = self.copy_pins(folder)
            (root / v.OLD).unlink()
            with self.assertRaises(ValueError):
                v.validate(self.doc, root)

    def test_input_symlink_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            root = self.copy_pins(folder)
            p = root / v.OLD
            p.unlink()
            p.symlink_to(ROOT / v.OLD)
            with self.assertRaisesRegex(ValueError, 'symlink'):
                v.validate(self.doc, root)

    def test_parent_escape_path_rejected(self):
        with self.assertRaises(ValueError):
            v.bounded_file(ROOT, '../escape')

    def test_cli_readonly_success_and_bad_input_failure(self):
        paths = [ROOT / p for p in v.PINS] + [ROOT / v.WORKSHEET]
        before = [p.read_bytes() for p in paths]
        result = subprocess.run([sys.executable, str(ROOT / 'scripts/qnet_versioned_review.py')],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'bad.json'
            self.row('C12')['canonicalApproval'] = True
            path.write_text(json.dumps(self.doc))
            result = subprocess.run([sys.executable, str(ROOT / 'scripts/qnet_versioned_review.py'), '--worksheet', str(path)],
                                    capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
        self.assertEqual(before, [p.read_bytes() for p in paths])


if __name__ == '__main__':
    unittest.main()
