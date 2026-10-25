"""Execute C04's identity tables against the existing teaching implementations.

Standard library only. Expectations come from the Markdown, not from the code
under test. IDs are explicit data fields, never Python object-identity claims.
Run directly with --receipt PATH for a new, separately scoped execution record.
"""
from dataclasses import dataclass, asdict
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo
import argparse
import hashlib
import importlib.util
import json
import platform
import re
import unittest


ROOT = Path(__file__).resolve().parents[1]
C04 = ROOT / 'content/drafts/info-process-engineer/c04'
MANUSCRIPT = C04 / 'item-identity-case.ko.md'
spec = importlib.util.spec_from_file_location('c04_teaching', C04 / 'structure_examples.py')
teaching = importlib.util.module_from_spec(spec)
spec.loader.exec_module(teaching)


@dataclass(frozen=True)
class Item:
    tag: str
    value: str


def item(text):
    match = re.fullmatch(r'(R\d+):([A-Z])', text.strip())
    if not match:
        raise ValueError(f'Invalid labelled item: {text!r}')
    return Item(*match.groups())


def state(text):
    if not re.fullmatch(r'\[(?:R\d+:[A-Z](?:, R\d+:[A-Z])*)?\]', text):
        raise ValueError(f'Invalid state: {text!r}')
    return [item(x) for x in text[1:-1].split(', ')] if text != '[]' else []


def operation(text):
    if text in ('top', 'pop', 'front', 'dequeue'):
        return text, []
    match = re.fullmatch(r'(push|enqueue) (R\d+:[A-Z])', text)
    if match:
        return match[1], [item(match[2])]
    match = re.fullmatch(r'(get|removeAt)\((-?\d+)\)', text)
    if match:
        return match[1], [int(match[2])]
    match = re.fullmatch(r'insert\((-?\d+), (R\d+:[A-Z])\)', text)
    if match:
        return 'insert', [int(match[1]), item(match[2])]
    raise ValueError(f'Unsupported manuscript operation: {text!r}')


def tables(text):
    rows = {key: [] for key in ('S', 'Q', 'L')}
    for line in text.splitlines():
        if not re.match(r'^\| [SQL]\d+ \|', line):
            continue
        cells = [c.strip() for c in line.strip('|').split('|')]
        if len(cells) != 5:
            raise ValueError('Trace must have five columns')
        label, op, before, outcome, after = cells
        status, returned = outcome.split(' · ')
        if status not in ('OK', 'FULL', 'INDEX_ERROR'):
            raise ValueError('Unknown result code')
        method, args = operation(op)
        rows[label[0]].append(dict(id=label, operation=op, method=method,
                                  arguments=args, before=state(before),
                                  result=(status, None if returned == '반환 항목 없음'
                                          else item(returned)), after=state(after)))
    expected = {key: [f'{key}{n}' for n in range(1, count + 1)]
                for key, count in [('S', 4), ('Q', 5), ('L', 6)]}
    if {key: [row['id'] for row in value] for key, value in rows.items()} != expected:
        raise ValueError('Expected exactly S1–S4, Q1–Q5 and L1–L6 in order')
    return rows


def make_structure(kind, initial, factories=None):
    factories = factories or {'S': teaching.TeachingStack, 'Q': teaching.TeachingQueue,
                              'L': teaching.TeachingList}
    if kind == 'L':
        return factories[kind](initial)
    obj = factories[kind]()
    for value in initial:
        result = getattr(obj, 'push' if kind == 'S' else 'enqueue')(value)
        if result != ('OK', None):
            raise AssertionError('Could not establish the manuscript initial state')
    return obj


def assert_step(obj, row):
    before = obj.snapshot()
    if before != row['before']:
        raise AssertionError(f"{row['id']}: previous state: {before!r} != {row['before']!r}")
    result = getattr(obj, row['method'])(*row['arguments'])
    after = obj.snapshot()
    for field, actual, expected in [('status', result[0], row['result'][0]),
                                     ('returnedItem', result[1], row['result'][1]),
                                     ('nextState', after, row['after'])]:
        if actual != expected:
            raise AssertionError(f"{row['id']}: {field}: {actual!r} != {expected!r}")
    return dict(id=row['id'], operation=row['operation'], previousState=before,
                actualStatus=result[0], actualReturnedItem=result[1], nextState=after,
                expectedPreviousState=row['before'], expectedStatus=row['result'][0],
                expectedReturnedItem=row['result'][1], expectedNextState=row['after'],
                previousStateMatches=True, statusMatches=True,
                returnedItemMatches=True, nextStateMatches=True, passed=True)


def execute_tables(rows, factories=None):
    records = {}
    for kind, group in rows.items():
        obj = make_structure(kind, group[0]['before'], factories)
        for row in group:
            records[row['id']] = assert_step(obj, row)
    return records


def receipt_json(value):
    if isinstance(value, Item):
        return asdict(value)
    raise TypeError(f'Unsupported receipt value: {type(value).__name__}')


class C04ItemIdentityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text = MANUSCRIPT.read_text(encoding='utf-8')
        cls.rows = tables(cls.text)
        cls.records = execute_tables(cls.rows)
        cls.branch_records = []
        cls.boundary_records = []

    def test_manuscript_has_fifteen_executed_rows(self):
        self.assertEqual(len(self.records), 15)
        self.assertTrue(all(r['passed'] for r in self.records.values()))

    def test_separate_branch_starts_immediately_after_L2(self):
        # Read the separate branch's operation/result from the actual prose.
        section = self.text.split('### 다른 선택을 했을 때의 분기\n', 1)[1].split('\n## ', 1)[0]
        match = re.search(r'현재 위치를 수작업으로 찾으면 (\d+)다\. 여기서 '
                          r'(removeAt\(\d+\))를 적용한 다음 상태는 (\[[^\]\n]*\])이다\.', section)
        self.assertIsNotNone(match, 'The branch contract needs explicit review after prose changes')
        index, op, expected = match.groups()
        obj = make_structure('L', self.rows['L'][0]['before'])
        for row in self.rows['L'][:2]:
            assert_step(obj, row)
        self.assertEqual(obj.snapshot(), self.records['L2']['nextState'])
        self.assertEqual(obj.snapshot().index(item('R18:K')), int(index))
        method, args = operation(op)
        row = dict(id='B1', operation=op, method=method, arguments=args,
                   before=self.records['L2']['nextState'], result=('OK', item('R18:K')),
                   after=state(expected))
        self.branch_records.append(assert_step(obj, row))
        self.assertEqual(obj.snapshot(), state('[R20:M, R17:K, R19:L]'))
        self.assertEqual(self.records['L6']['nextState'], state('[R20:M, R18:K, R19:L]'))

    def test_answer_1_same_value_different_item_and_survivor(self):
        s, q = self.records['S2'], self.records['Q3']
        self.assertEqual(s['actualReturnedItem'].value, q['actualReturnedItem'].value)
        self.assertNotEqual(s['actualReturnedItem'].tag, q['actualReturnedItem'].tag)
        self.assertEqual((s['actualReturnedItem'], s['nextState']),
                         (item('R18:K'), state('[R17:K]')))
        self.assertEqual((q['actualReturnedItem'], q['nextState']),
                         (item('R17:K'), state('[R18:K]')))

    def test_answer_2_full_rejects_then_explicit_removal_allows_insert(self):
        q2, q3, q4 = (self.records[k] for k in ('Q2', 'Q3', 'Q4'))
        self.assertEqual(q2['operation'], q4['operation'])
        self.assertEqual(q2['actualStatus'], 'FULL')
        self.assertEqual(q2['previousState'], q2['nextState'])
        self.assertNotIn(item('R19:L'), q2['nextState'])
        self.assertEqual(q3['actualReturnedItem'], item('R17:K'))
        self.assertEqual(q4['previousState'], q3['nextState'])
        self.assertEqual((q4['actualStatus'], q4['nextState']),
                         ('OK', state('[R18:K, R19:L]')))

    def test_answer_3_success_does_not_prove_selected_item_was_removed(self):
        selected = self.records['L1']['actualReturnedItem']
        removed = self.records['L4']['actualReturnedItem']
        self.assertEqual(self.records['L4']['actualStatus'], 'OK')
        self.assertEqual(selected.value, removed.value)
        self.assertEqual((selected.tag, removed.tag), ('R18', 'R17'))
        self.assertIn(selected, self.records['L4']['nextState'])

    def test_answer_4_position_changes_while_explicit_tag_is_preserved(self):
        selected = item('R18:K')
        self.assertEqual(self.records['L2']['nextState'].index(selected), 2)
        self.assertEqual(self.records['L5']['previousState'].index(selected), 1)

    def test_answer_5_length_is_insert_boundary_but_not_removal_index(self):
        before = self.records['L6']['previousState']
        self.assertEqual(len(before), 3)
        self.assertEqual(self.records['L6']['actualStatus'], 'INDEX_ERROR')
        obj = teaching.TeachingList(before)
        row = dict(id='A5-insert', operation='insert(3, R17:K)', method='insert',
                   arguments=[3, item('R17:K')], before=before, result=('OK', None),
                   after=before + [item('R17:K')])
        self.boundary_records.append(assert_step(obj, row))

    def test_answer_6_value_only_log_is_ambiguous_labelled_log_distinguishes(self):
        def value_log(record):
            return (record['actualStatus'], record['actualReturnedItem'].value,
                    [x.value for x in record['nextState']])
        self.assertEqual(value_log(self.records['S2']), value_log(self.records['Q3']))
        self.assertNotEqual(self.records['S2']['actualReturnedItem'],
                            self.records['Q3']['actualReturnedItem'])
        self.assertNotEqual(self.records['S2']['nextState'], self.records['Q3']['nextState'])
        # This proves distinguishability in this synthetic sequential trace only.

    def test_list_rejects_negative_boolean_noninteger_and_out_of_range_indices(self):
        initial = state('[R20:M, R18:K, R19:L]')
        invalid = [-1, True, False, 1.0, '1', None, 4]
        for method in ('get', 'removeAt', 'insert'):
            indices = invalid + ([3] if method != 'insert' else [])
            for index in indices:
                with self.subTest(method=method, index=repr(index)):
                    args = [index] + ([item('R17:K')] if method == 'insert' else [])
                    row = dict(id=f'boundary-{method}-{type(index).__name__}-{index!r}',
                               operation=f'{method}({index!r})', method=method, arguments=args,
                               before=initial, result=('INDEX_ERROR', None), after=initial)
                    self.boundary_records.append(assert_step(teaching.TeachingList(initial), row))

    def test_list_accepts_zero_last_and_end_insert_boundaries(self):
        initial = state('[R20:M, R18:K, R19:L]')
        for method in ('get', 'removeAt'):
            for index in (0, 2):
                after = initial if method == 'get' else initial[:index] + initial[index + 1:]
                row = dict(id=f'valid-{method}-{index}', operation=f'{method}({index})',
                           method=method, arguments=[index], before=initial,
                           result=('OK', initial[index]), after=after)
                self.boundary_records.append(assert_step(teaching.TeachingList(initial), row))
        for index in (0, 3):
            row = dict(id=f'valid-insert-{index}', operation=f'insert({index}, R17:K)',
                       method='insert', arguments=[index, item('R17:K')], before=initial,
                       result=('OK', None), after=initial[:index] + [item('R17:K')] + initial[index:])
            self.boundary_records.append(assert_step(teaching.TeachingList(initial), row))
        empty = teaching.TeachingList([])
        self.assertEqual(empty.get(0), ('INDEX_ERROR', None))
        self.assertEqual(empty.removeAt(0), ('INDEX_ERROR', None))
        self.assertEqual(empty.snapshot(), [])
        self.assertEqual(empty.insert(0, item('R17:K')), ('OK', None))
        self.assertEqual(empty.snapshot(), [item('R17:K')])

    def test_tables_detect_value_only_return_mutant(self):
        class WrongStack(teaching.TeachingStack):
            def top(self):
                status, returned = super().top()
                return status, Item('R17', returned.value)
        factories = dict(S=WrongStack, Q=teaching.TeachingQueue, L=teaching.TeachingList)
        with self.assertRaisesRegex(AssertionError, 'S1: returnedItem'):
            execute_tables(self.rows, factories)

    def test_tables_detect_queue_eviction_mutant(self):
        class WrongQueue(teaching.TeachingQueue):
            def enqueue(self, value):
                if len(self._items) == 2:
                    self._items.popleft()
                self._items.append(value)
                return 'OK', None
        factories = dict(S=teaching.TeachingStack, Q=WrongQueue, L=teaching.TeachingList)
        with self.assertRaisesRegex(AssertionError, 'Q2: status'):
            execute_tables(self.rows, factories)

    def test_tables_detect_wrong_survivor_with_same_values_mutant(self):
        class WrongStack(teaching.TeachingStack):
            def pop(self):
                result = super().pop()
                if self._items == [item('R17:K')]:
                    self._items[:] = [item('R18:K')]
                return result
        factories = dict(S=WrongStack, Q=teaching.TeachingQueue, L=teaching.TeachingList)
        with self.assertRaisesRegex(AssertionError, 'S2: nextState'):
            execute_tables(self.rows, factories)

    def test_previous_state_drift_is_detected(self):
        obj = teaching.TeachingList(state('[R18:K, R17:K, R19:L]'))
        with self.assertRaisesRegex(AssertionError, 'L1: previous state'):
            assert_step(obj, self.rows['L'][0])

    def test_manuscript_covers_six_answers_and_retains_approval_limits(self):
        section = self.text.split('## 답안 예시와 대표 오답\n', 1)[1].split('\n## ', 1)[0]
        self.assertEqual(re.findall(r'^\| (\d+) \|', section, re.M), list('123456'))
        for text in ('전문가·권리·공개 HOLD', 'rights UNKNOWN', 'publishable=false',
                     '내구성·동시 처리·진본성까지 증명하지는 않는다'):
            self.assertIn(text, self.text)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--receipt', type=Path)
    args = parser.parse_args()
    started = datetime.now(ZoneInfo('Asia/Seoul')).isoformat()
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(C04ItemIdentityTests)
    class RecordingResult(unittest.TextTestResult):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            self.passed_ids = []
        def addSuccess(self, test):
            super().addSuccess(test)
            self.passed_ids.append(test.id())
    result = unittest.TextTestRunner(verbosity=2, resultclass=RecordingResult).run(suite)
    if args.receipt:
        cls = C04ItemIdentityTests
        records = list(getattr(cls, 'records', {}).values())
        branch = getattr(cls, 'branch_records', [])
        boundaries = getattr(cls, 'boundary_records', [])
        files = [MANUSCRIPT, C04 / 'structure_examples.py', Path(__file__).resolve()]
        receipt = dict(format='securitylearning.c04-item-identity-regression', formatRevision=1,
                       baseCommit='64f909f440fe2659f18ad149f9bd56e058c648e5',
                       startedAt=started, completedAt=datetime.now(ZoneInfo('Asia/Seoul')).isoformat(),
                       pythonVersion=platform.python_version(), status='PASS' if result.wasSuccessful() else 'FAIL',
                       actualExecution=True, unittestCount=result.testsRun, skipped=len(result.skipped),
                       passedTestIds=result.passed_ids,
                       failures=[(t.id(), message) for t, message in result.failures + result.errors],
                       newManuscriptRowCount=len(records), separateBranchCount=len(branch),
                       additionalBoundaryRecordCount=len(boundaries), answerClaimTests=6,
                       records=records, branchRecords=branch, additionalBoundaryRecords=boundaries,
                       legacy37StepsIncluded=False, legacyFourNativeContrastsIncluded=False,
                       filesSha256={str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in files},
                       expertReview='HOLD', rightsStatus='UNKNOWN', publicationDecision='HOLD', publishable=False,
                       limits=['Synthetic single-threaded teaching implementations only',
                               'Answer factual claims checked; pedagogy and unrestricted prose equivalence not certified',
                               'No product/browser/API/production DB execution, learner evidence or canonical writes',
                               'No performance, concurrency, durability, authenticity, rights or official mapping approval'])
        args.receipt.parent.mkdir(parents=True, exist_ok=True)
        args.receipt.write_text(json.dumps(receipt, ensure_ascii=False, indent=2,
                                         default=receipt_json) + '\n', encoding='utf-8')
    raise SystemExit(0 if result.wasSuccessful() else 1)
