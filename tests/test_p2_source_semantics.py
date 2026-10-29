"""Synthetic regressions for P2 source text/locator/relation boundary.

All original candidates and canonical/publication decisions remain on HOLD.
"""
from __future__ import annotations
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import audit_p2_source_semantics as audit
from audit_p1p2_semantic_boundary import content_hash


class SourceEvidenceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        self.paths = ['content/drafts/a/source-model.json',
                      'content/drafts/b/source-model.json']
        docs = [{'entities': [], 'relations': []},
                {'entities': [], 'relations': []}]
        cases = []
        for i in range(12):
            uid = f'editorial:concept:synthetic-{i}'
            occ = []
            for k in range(2):
                entity = {
                    'id': uid, 'kind': 'concept',
                    'labelKo': f'Example {i}' if i % 2 == 0 else f'Example {i} from {k}',
                    'locator': {'file': 'original.json', 'jsonPointer': '/topics/0'},
                    'sourceAssetId': None, 'sourceEntityId': None,
                    'sourceAssetLocator': None,
                }
                docs[k]['entities'].append(entity)
                docs[k]['relations'].append({
                    'source': uid, 'predicate': 'usesConcept',
                    'target': f'editorial:concept:target-{k}',
                })
                occ.append({
                    'path': self.paths[k], 'pointer': f'/entities/{i}',
                    'kind': 'concept', 'payloadSha256': content_hash(entity),
                    'locator': entity['locator'], 'sourceAssetId': None,
                    'sourceEntityId': None, 'sourceAssetLocator': None,
                })
            cases.append({
                'candidateId': uid, 'priority': 'P2', 'kinds': ['concept'],
                'occurrenceCount': 2, 'resolution': 'HOLD_NOT_CANONICAL',
                'analysis': {'decision': 'P2_UNRESOLVED_SOURCE_DIFFERENCE_HOLD'},
                'occurrences': occ,
            })
        for k, rel in enumerate(self.paths):
            target = self.root / rel
            target.parent.mkdir(parents=True)
            target.write_text(json.dumps(docs[k]), encoding='utf-8')
            (target.parent / 'original.json').write_text(
                json.dumps({'topics': [{'text': f'Raw evidence {k}'}]}),
                encoding='utf-8',
            )
        self.report = {
            'status': audit.REPORT_STATUS, 'sourceHead': audit.PIN145,
            'candidateCount': 50, 'priorityCounts': {'P1': 38, 'P2': 12},
            'candidates': cases,
        }

    def result(self):
        return audit.analyze(self.root, self.report, set(self.paths))

    def test_twelve_source_bound_cases_and_hold(self):
        report = self.result()
        self.assertEqual(report['p2Candidates'], 12)
        self.assertEqual(report['sourceDocumentsInspected'], 2)
        self.assertEqual(report['locatorFilesRead'], 2)
        self.assertEqual(report['confirmedDefects'], 'NOT_DETERMINED')
        self.assertEqual(report['confirmedSemanticEquivalences'], 0)
        self.assertTrue(all(x['status'] == 'HOLD_NOT_CANONICAL'
                            for x in report['candidates']))

    def test_source_changes_fail_closed(self):
        target = self.root / self.paths[0]
        data = json.loads(target.read_text(encoding='utf-8'))
        data['entities'][0]['labelKo'] = 'Tampered'
        target.write_text(json.dumps(data), encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'SOURCE_PAYLOAD_CHANGED'):
            self.result()

    def test_kind_change_fails_closed(self):
        self.report['candidates'][0]['occurrences'][0]['kind'] = 'question'
        with self.assertRaisesRegex(ValueError, 'SOURCE_ENTITY_CHANGED'):
            self.result()

    def test_relation_context_difference_kept(self):
        report = self.result()
        self.assertIn('PRESERVED_RELATION_CONTEXT_DIFFERENCE',
                      report['candidates'][0]['evidenceAssessment']['indicators'])

    def test_same_label_never_approves_equivalence(self):
        report = self.result()
        self.assertTrue(all(
            not x['evidenceAssessment']['semanticEquivalenceApproved']
            for x in report['candidates']
        ))

    def test_unverified_prior_report_rejected(self):
        self.report['status'] = 'PASS'
        with self.assertRaisesRegex(ValueError, 'PR155_REPORT_STATUS_OR_HEAD_DRIFT'):
            self.result()

    def test_duplicate_id_rejected(self):
        self.report['candidates'][1]['candidateId'] = \
            self.report['candidates'][0]['candidateId']
        with self.assertRaisesRegex(ValueError, 'DUPLICATE_P2_ID'):
            self.result()

    def test_missing_locator_is_not_claimed_verified(self):
        locator = audit.resolve_locator(
            self.root, self.root / self.paths[0],
            {'file': 'missing.json', 'jsonPointer': '/topics/0'}, {})
        self.assertEqual(locator['status'], 'LOCATOR_FILE_NOT_RESOLVED')

    def test_locator_path_traversal_not_followed(self):
        locator = audit.resolve_locator(
            self.root, self.root / self.paths[0],
            {'file': '../../../../secret.json', 'jsonPointer': '/x'}, {})
        self.assertEqual(locator['status'], 'LOCATOR_FILE_NOT_RESOLVED')

    def test_valid_json_pointer_unescaping(self):
        self.assertEqual(audit.follow_pointer(
            {'x/y': [{'~topic': 'ok'}]}, '/x~1y/0/~0topic'), 'ok')

    def test_bad_json_pointer_escape_rejected(self):
        with self.assertRaisesRegex(ValueError, 'BAD_ESCAPE'):
            audit.follow_pointer({'a': 1}, '/a~2')

    def test_bad_json_array_index_rejected(self):
        with self.assertRaisesRegex(ValueError, 'ARRAY_INDEX_INVALID'):
            audit.follow_pointer([1], '/00')


if __name__ == '__main__':
    unittest.main()
