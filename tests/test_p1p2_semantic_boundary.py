"""Synthetic regression tests for evidence-bound P1/P2 kind review.

They do not establish semantic identity or prove that real 50-case source data
has passed at this new GitHub commit.
"""
import json
import tempfile
from pathlib import Path
import unittest
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import audit_p1p2_semantic_boundary as a


class KindBoundaryFixtures(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.contract = {'classes': {
            'block': 'Block', 'objective': 'Objective',
            'practice': 'Practice', 'question': 'Question',
            'flashcard': 'Flashcard',
        }}
        self.paths = [
            'content/drafts/archive/source-model.json',
            'content/drafts/normalized/authoring-model.json',
        ]
        self.entities = [[], []]
        self.rows = []
        serial = 0
        for pair, number in a.EXPECTED_PAIR_COUNTS.items():
            for _ in range(number):
                uid = 'editorial:synthetic:' + str(serial)
                occurrences = []
                for j, kind in enumerate(pair):
                    entity = {
                        'id': uid, 'kind': kind,
                        'labelKo': 'Synthetic label ' + str(serial),
                        'sourceAssetId': None, 'sourceEntityId': None,
                        'locator': {'file': str(j), 'pointer': str(serial)},
                        'sourceAssetLocator': None,
                    }
                    pointer = f'/entities/{len(self.entities[j])}'
                    self.entities[j].append(entity)
                    occurrences.append({
                        'path': self.paths[j], 'pointer': pointer,
                        'kind': kind, 'payloadSha256': a.content_hash(entity),
                        'sourceAssetId': None, 'sourceEntityId': None,
                        'locator': entity['locator'], 'sourceAssetLocator': None,
                    })
                self.rows.append({
                    'candidateId': uid, 'priority': 'P1',
                    'category': 'KIND_CONFLICT_ACROSS_CONTAINERS',
                    'kindVariants': sorted(pair),
                    'occurrenceCount': 2, 'occurrences': occurrences,
                })
                serial += 1
        for _ in range(12):
            uid = 'editorial:synthetic:p2:' + str(serial)
            occurrences = []
            for j in range(2):
                entity = {
                    'id': uid, 'kind': 'concept',
                    'labelKo': f'Synthetic label {j}/{serial}',
                    'sourceAssetId': None, 'sourceEntityId': None,
                    'locator': {'file': str(j)}, 'sourceAssetLocator': None,
                }
                pointer = f'/entities/{len(self.entities[j])}'
                self.entities[j].append(entity)
                occurrences.append({
                    'path': self.paths[j], 'pointer': pointer,
                    'kind': 'concept',
                    'payloadSha256': a.content_hash(entity),
                    'sourceAssetId': None, 'sourceEntityId': None,
                    'locator': entity['locator'], 'sourceAssetLocator': None,
                })
            self.rows.append({
                'candidateId': uid, 'priority': 'P2',
                'category': 'UNRESOLVED_REUSE_REVIEW_REQUIRED',
                'kindVariants': ['concept'],
                'occurrenceCount': 2, 'occurrences': occurrences,
            })
            serial += 1
        for rel, entities in zip(self.paths, self.entities):
            path = self.root / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(
                json.dumps({'entities': entities}, ensure_ascii=False),
                encoding='utf-8',
            )
        self.tracked = set(self.paths)
        self.dossier = {
            'summary': {
                'status': 'PASS_SCOPED_EVIDENCE_NOT_CANONICAL',
                'sourceHead': a.PIN145,
                'candidateIdsReviewed': 50,
                'countsByPriority': {'P1': 38, 'P2': 12},
                'confirmedDefects': 'NOT_DETERMINED',
            },
            'candidates': self.rows,
        }

    def run_audit(self):
        return a.audit(
            self.root, self.dossier, self.contract, self.tracked)

    def test_all_fifty_remain_held(self):
        result = self.run_audit()
        self.assertEqual(result['candidateCount'], 50)
        self.assertEqual(result['priorityCounts'], {'P1': 38, 'P2': 12})
        self.assertEqual(
            result['decisionCounts'][
                'P1_KIND_ALIAS_HYPOTHESIS_NOT_SEMANTIC_APPROVAL'], 38)
        self.assertEqual(
            result['decisionCounts'][
                'P2_UNRESOLVED_SOURCE_DIFFERENCE_HOLD'], 12)
        self.assertFalse(result['publishable'])

    def test_p1_hypothesis_is_never_identity_proof(self):
        result = self.run_audit()
        for item in result['candidates'][:38]:
            self.assertFalse(item['analysis']['sourceIdentityProven'])
            self.assertEqual(item['resolution'], 'HOLD_NOT_CANONICAL')

    def test_p2_remains_unresolved(self):
        result = self.run_audit()
        self.assertEqual(sum(
            x['priority'] == 'P2' and
            x['analysis']['decision'].endswith('_HOLD')
            for x in result['candidates']), 12)

    def test_entity_byte_meaning_change_rejected(self):
        path = self.root / self.paths[0]
        data = json.loads(path.read_text(encoding='utf-8'))
        data['entities'][0]['labelKo'] = 'Tampered'
        path.write_text(json.dumps(data), encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'SOURCE_PAYLOAD_CHANGED'):
            self.run_audit()

    def test_contract_kind_class_change_rejected(self):
        self.contract['classes']['block'] = 'Different'
        with self.assertRaisesRegex(
                ValueError,
                'ONTOLOGY_CONTRACT_CLASS_CHANGED|ONTOLOGY_SCOPE_NOT_VERIFIED'):
            self.run_audit()

    def test_out_of_range_pointer_rejected(self):
        self.rows[0]['occurrences'][0]['pointer'] = '/entities/999'
        with self.assertRaisesRegex(
                ValueError, 'ENTITY_SOURCE_POINTER_INVALID'):
            self.run_audit()

    def test_kind_variant_metadata_drift_rejected(self):
        self.rows[0]['kindVariants'] = ['ContentBlock', 'question']
        with self.assertRaisesRegex(ValueError, 'KIND_VARIANTS_CHANGED'):
            self.run_audit()

    def test_forged_priority_count_rejected(self):
        self.dossier['summary']['countsByPriority']['P1'] = 37
        with self.assertRaisesRegex(
                ValueError, 'DOSSIER_SCOPE_NOT_VERIFIED'):
            self.run_audit()

    def test_path_escape_rejected(self):
        self.rows[0]['occurrences'][0]['path'] = 'content/../secret.json'
        with self.assertRaisesRegex(ValueError, 'UNSAFE_SOURCE_PATH'):
            self.run_audit()

    def test_unrecognized_pair_rejected(self):
        self.entities[0][0]['kind'] = 'Other'
        path = self.root / self.paths[0]
        path.write_text(json.dumps({'entities': self.entities[0]}))
        self.rows[0]['occurrences'][0]['kind'] = 'Other'
        self.rows[0]['occurrences'][0]['payloadSha256'] = a.content_hash(
            self.entities[0][0])
        self.rows[0]['kindVariants'] = ['Other', 'block']
        with self.assertRaisesRegex(
                ValueError, 'KIND_VARIANTS_CHANGED|UNRECOGNIZED_KIND_PAIR'):
            self.run_audit()

    def test_shared_source_reference_is_only_lead(self):
        left = {
            'sourceEntityId': 'editorial:source:id', 'payloadSha256': 'A',
            'sourceAssetId': None, 'sourceAssetLocator': None,
        }
        right = dict(left, payloadSha256='B')
        self.assertEqual(
            a.classify_p2([left, right]),
            'P2_SHARED_SOURCE_ENTITY_REFERENCE_REVIEW',
        )

    def test_identical_payload_is_not_approval(self):
        item = {
            'sourceEntityId': None, 'payloadSha256': 'X',
            'sourceAssetId': None, 'sourceAssetLocator': None,
        }
        self.assertEqual(
            a.classify_p2([item, item]),
            'P2_EXACT_PAYLOAD_REUSE_CANDIDATE',
        )

    def test_reports_are_write_once(self):
        result = self.run_audit()
        output = self.root / 'separate-output'
        a.output_reports(output, result, 'a' * 64, 'b' * 64)
        self.assertTrue(
            (output / 'p1p2-semantic-boundary.json').is_file())
        with self.assertRaisesRegex(
                ValueError, 'OUTPUT_ALREADY_EXISTS'):
            a.output_reports(output, result, 'a' * 64, 'b' * 64)


if __name__ == '__main__':
    unittest.main()
