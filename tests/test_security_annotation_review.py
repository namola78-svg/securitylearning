import contextlib
import hashlib
import io
import json
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import security_annotation_review as review
from content_integrity import semantic_hash


class SecurityAnnotationReviewTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        shutil.copytree(review.ROOT / 'content', self.root / 'content')

    def tearDown(self):
        self.temp.cleanup()

    def load(self, relative):
        return json.loads((self.root / relative).read_text(encoding='utf-8'))

    def save(self, relative, value):
        (self.root / relative).write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

    def mutate_ledger(self, change):
        value = self.load(review.LEDGER)
        change(value)
        self.save(review.LEDGER, value)
        self.assertEqual(review.check(self.root)['status'], 'FAIL')

    def test_actual_scope_and_no_new_runtime(self):
        result = review.check(self.root)
        self.assertEqual(result['status'], 'PASS', result)
        self.assertEqual(result['counts']['selectedSourceRecords'], 107)
        self.assertEqual(result['counts']['unchangedUniqueSourceEntities'], 89)
        self.assertEqual(result['humanDecisions'], 0)
        self.assertEqual(result['newRuntimeExecutions'], 0)

    def test_boundary_questions_are_separate(self):
        data = review.build(self.root)
        boundaries = [x for x in data['annotations'] if x['boundaryOnly']]
        self.assertEqual(len(boundaries), 2)
        for row in boundaries:
            value = review.pointer(self.load(review.SOURCE), row['selectedRecordPointer'])
            self.assertNotIn('primaryConceptId', value)
            self.assertEqual(value['objectiveIds'], [])

    def test_historical_execution_labels_remain_review_hold(self):
        notes = review.build(self.root)['sourceExecutionNotes']
        self.assertEqual(len(notes), 2)
        self.assertTrue(all(x['reviewState'] == 'HOLD' and x['currentRuntimeExecution'] is False for x in notes))
        self.assertTrue(all('STRUCTURE_RECEIPT' in x['sourceExecutionStatus'] for x in notes))

    def test_external_source_and_existing_shared_references_are_distinct(self):
        rows = review.build(self.root)['externalReferences']
        self.assertEqual(sum(x['repositoryResolution'] == 'SOURCE_ONLY_NOT_DEFINED_IN_C14_C15' for x in rows), 5)
        self.assertEqual(sum(x['repositoryResolution'] == 'EXISTING_SHARED_CASE_REFERENCE_NOT_NEW_MODULE_ASSET' for x in rows), 3)

    def test_read_only_and_no_network_or_subprocess(self):
        files = lambda: {str(p.relative_to(self.root)): hashlib.sha256(p.read_bytes()).hexdigest()
                         for p in self.root.rglob('*') if p.is_file()}
        before = files()
        with patch.object(socket, 'socket', side_effect=AssertionError('network forbidden')), \
             patch.object(subprocess, 'run', side_effect=AssertionError('runtime forbidden')), \
             patch.object(subprocess, 'Popen', side_effect=AssertionError('runtime forbidden')):
            self.assertEqual(review.check(self.root)['status'], 'PASS')
        self.assertEqual(before, files())

    def test_source_change_even_after_record_rehash_fails(self):
        data = self.load(review.SOURCE)
        data['records'][0]['value']['mappingRationale'] += ' changed'
        data['records'][0]['semanticSha256'] = semantic_hash(data['records'][0]['value'])
        self.save(review.SOURCE, data)
        self.assertEqual(review.check(self.root)['status'], 'FAIL')

    def test_source_status_note_omission_fails(self):
        data = self.load(review.SOURCE)
        row = next(x for x in data['records'] if x['value'].get('referenceEvidence', {}).get('sourceStatusNeedsReview'))
        del row['value']['referenceEvidence']
        self.save(review.SOURCE, data)
        self.assertEqual(review.check(self.root)['status'], 'FAIL')

    def test_human_approval_invention_fails(self):
        self.mutate_ledger(lambda x: x['annotations'][0]['humanReview'].update(decision='APPROVED', reviewer='invented'))

    def test_publication_escalation_fails(self):
        self.mutate_ledger(lambda x: x.update(publishable=True, publicationDecision='PUBLISH'))

    def test_missing_annotation_fails(self):
        self.mutate_ledger(lambda x: x['annotations'].pop())

    def test_duplicate_annotation_fails(self):
        self.mutate_ledger(lambda x: x['annotations'].append(x['annotations'][0]))

    def test_forged_concept_equivalence_fails(self):
        self.mutate_ledger(lambda x: x['annotations'][0]['editorialConcepts'][0].update(code='C15', label='SQL 매개변수화와 동일'))

    def test_external_reference_promotion_fails(self):
        self.mutate_ledger(lambda x: x['externalReferences'][0].update(repositoryResolution='REGISTERED_TARGET'))

    def test_boundary_primary_concept_invention_fails(self):
        self.mutate_ledger(lambda x: next(r for r in x['annotations'] if r['boundaryOnly']).update(boundaryOnly=False))

    def test_markdown_only_change_fails(self):
        path = self.root / review.MARKDOWN
        path.write_text(path.read_text(encoding='utf-8').replace('실행 상태 표기 검토 — 2건 HOLD', '실행 완료'), encoding='utf-8')
        self.assertEqual(review.check(self.root)['status'], 'FAIL')

    def test_registered_question_answer_drift_fails(self):
        rel = 'content/drafts/info-process-engineer/c15/practice.ko.json'
        data = self.load(rel)
        data['questions'][0]['modelAnswer'] = '인가·SQL·출력 인코딩과 동일하다.'
        self.save(rel, data)
        self.assertEqual(review.check(self.root)['status'], 'FAIL')

    def test_registered_rubric_drift_fails(self):
        rel = 'content/drafts/info-process-engineer/c14/practice.ko.json'
        data = self.load(rel)
        data['exercises'][0]['rubric']['criteria'][0]['points'] += 1
        self.save(rel, data)
        self.assertEqual(review.check(self.root)['status'], 'FAIL')

    def test_official_mapping_candidate_change_fails(self):
        rel = 'content/drafts/info-process-engineer/c15/module.json'
        data = self.load(rel)
        data['mappingReferences'][1]['mappingCandidateId'] = 'M22'
        self.save(rel, data)
        self.assertEqual(review.check(self.root)['status'], 'FAIL')

    def test_source_symlink_escape_fails(self):
        path = self.root / review.SOURCE
        outside = self.root / 'outside.json'
        outside.write_bytes(path.read_bytes())
        path.unlink()
        path.symlink_to(outside)
        self.assertEqual(review.check(self.root)['status'], 'FAIL')

    def test_missing_ledger_and_cli_exit_fail_closed(self):
        (self.root / review.LEDGER).unlink()
        with patch.object(sys, 'argv', ['review', '--root', str(self.root), '--check']), contextlib.redirect_stdout(io.StringIO()) as output:
            exit_code = review.main()
        self.assertEqual(exit_code, 1)
        self.assertEqual(json.loads(output.getvalue())['status'], 'FAIL')

    def test_practice_context_and_unique_historical_groups(self):
        evidence = review.build(self.root)['practiceEvidence']
        rows = {x['target']: x for x in evidence['bindings']}
        self.assertEqual(len(rows), 4)
        self.assertIsNone(rows['C14/EX1']['historicalReceipt'])
        self.assertEqual(rows['C14/EX2']['historicalRunGroup'], rows['C15/EX2']['historicalRunGroup'])
        self.assertEqual(evidence['uniqueHistoricalFunctionCalls'], 38)
        self.assertEqual(evidence['currentRuntimeExecutions'], 0)
        self.assertTrue(all(x['currentRuntimeExecution'] == 'NOT_RUN' for x in rows.values()))

    def test_historical_code_hash_drift_fails(self):
        path = self.root / 'content/drafts/info-process-engineer/c15/secure_read_example.py'
        path.write_text(path.read_text(encoding='utf-8') + '\n# changed after recorded execution\n', encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'historical receipt input hash differs'):
            review.build(self.root)

    def test_shared_call_count_double_count_fails(self):
        rel = 'content/drafts/info-process-engineer/c15/execution.receipt.json'
        value = self.load(rel)
        value['functionCallCount'] = 60
        self.save(rel, value)
        with self.assertRaisesRegex(ValueError, 'unique function-call count differs'):
            review.build(self.root)

    def test_record_result_cannot_hide_behind_expected_matched_flag(self):
        rel = 'content/drafts/info-process-engineer/c15/execution.receipt.json'
        value = self.load(rel)
        value['documentFlow']['records'][2]['steps'][0]['result'] = {'ok': True, 'code': 'CONTENT'}
        self.save(rel, value)
        with self.assertRaisesRegex(ValueError, 'flow record does not match declared fixture'):
            review.build(self.root)

    def test_fixture_change_with_receipt_file_hash_refreshed_fails(self):
        fixture_rel = 'content/drafts/info-process-engineer/c15/flow-scenarios.json'
        fixture = self.load(fixture_rel)
        fixture['sourceExpectedRecords'][0]['steps'][0]['contentCalls'] = 0
        self.save(fixture_rel, fixture)
        receipt_rel = 'content/drafts/info-process-engineer/c15/execution.receipt.json'
        receipt = self.load(receipt_rel)
        receipt['inputFilesSha256']['flow-scenarios.json'] = hashlib.sha256((self.root / fixture_rel).read_bytes()).hexdigest()
        self.save(receipt_rel, receipt)
        with self.assertRaisesRegex(ValueError, 'flow record does not match declared fixture'):
            review.build(self.root)

    def test_design_plan_execution_promotion_fails(self):
        rel = 'content/drafts/info-process-engineer/c14/verification.scope.json'
        value = self.load(rel)
        value['originalDesignVerificationPlansExecuted'] = True
        self.save(rel, value)
        with self.assertRaisesRegex(ValueError, 'design plans promoted'):
            review.build(self.root)

    def test_missing_original_harness_cannot_be_claimed_recovered(self):
        rel = 'content/drafts/info-process-engineer/c15/execution.receipt.json'
        value = self.load(rel)
        value['documentFlow']['sourceHarnessRecovered'] = True
        self.save(rel, value)
        with self.assertRaisesRegex(ValueError, 'harness claimed as recovered'):
            review.build(self.root)

    def test_historical_record_cannot_be_promoted_to_current_run(self):
        self.mutate_ledger(lambda x: x['practiceEvidence']['bindings'][1].update(currentRuntimeExecution='PASSED'))

    def test_design_exercise_cannot_borrow_function_execution(self):
        self.mutate_ledger(lambda x: x['practiceEvidence']['bindings'][0].update(historicalRunGroup='documentFlow'))

    def test_swapping_an_exercise_to_other_valid_receipt_fails(self):
        rel = 'content/drafts/info-process-engineer/c14/practice.ko.json'
        value = self.load(rel)
        value['exercises'][0]['currentExecutionRef'] = '../document-read-case/execution.receipt.json'
        self.save(rel, value)
        # Preserve the independent index binding while targeting receipt meaning.
        index_rel = 'content/CANDIDATE_MODULE_INDEX.json'
        index = self.load(index_rel)
        row = next(r for r in index['modules'] if r['candidateId'] == 'C14')
        raw = (self.root / rel).read_bytes()
        row['files']['practice']['blobSha'] = hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()
        self.save(index_rel, index)
        with self.assertRaisesRegex(ValueError, 'exercise receipt reference or historical meaning changed'):
            review.build(self.root)


if __name__ == '__main__':
    unittest.main()
