"""Integration-specific collision, scope and navigation regressions."""
import copy
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import seven_package_scheduling_integration as integration


class SchedulingIntegrationTests(unittest.TestCase):
    def mutated(self, path, mutation, message):
        original = integration.read
        data = copy.deepcopy(original(ROOT, path))
        mutation(data)
        with patch.object(integration, 'read', side_effect=lambda root, p: data if str(p) == str(path) else original(root, p)):
            with self.assertRaisesRegex(ValueError, message):
                integration.model(ROOT)

    def test_complete_additive_baseline(self):
        r = integration.validate(ROOT)
        self.assertEqual(r['preservedFiles'], 1230)
        self.assertEqual(r['counts']['scopedUniqueEditorialIds'], 384)

    def test_26_package_paths_and_sql_sequence_unchanged(self):
        old = integration.prior.model(ROOT)
        new = integration.model(ROOT)
        for key in ['packages', 'packageObjectivePaths', 'sqlSequence', 'workbook',
                    'osContextCandidateRefs', 'sqlBoundaryCandidateRefs', 'knownReuse']:
            self.assertEqual(new[key], old[key])
        self.assertEqual(len(new['packageObjectivePaths']), 26)

    def test_os_reading_order_is_not_canonical_prerequisite(self):
        d = integration.model(ROOT)
        self.assertEqual(d['counts']['independentPackages'], 7)
        self.assertEqual(d['counts']['completedProgrammes'], 0)
        self.assertEqual([Path(p).parent.name for p in d['osReadingSequence']['steps']],
                         ['process-basics', 'scheduling-basics'])
        self.assertIsNone(d['osReadingSequence']['canonicalRelationId'])

    def test_cross_branch_id_collision_rejected(self):
        old_id = integration.read(ROOT, integration.prior.OS)['entities'][0]['id']
        def mutate(d):
            replacement = json.loads(json.dumps(d).replace(d['entities'][0]['id'], old_id))
            d.clear()
            d.update(replacement)
        self.mutated(integration.SCHED, mutate, 'COMBINED_ID_COLLISION')

    def test_duplicate_scheduling_definition_rejected(self):
        self.mutated(integration.SCHED, lambda d: d['entities'].__setitem__(1, d['entities'][0]), 'DUPLICATE_ID')

    def test_relation_direction_rejected(self):
        def mutate(d):
            e = next(e for e in d['relations'] if e['predicate'] == 'targetsObjective')
            e['source'], e['target'] = e['target'], e['source']
        self.mutated(integration.SCHED, mutate, 'RELATION_DIRECTION')

    def test_duplicate_internal_edge_rejected(self):
        self.mutated(integration.SCHED, lambda d: d['relations'].__setitem__(1, d['relations'][0]), 'DUPLICATE_SCHEDULING_RELATION')

    def test_fifo_context_is_not_identity(self):
        self.mutated(integration.CONTEXT, lambda d: d['connections'][1].update(predicate='sameAs'), 'CONTEXT_IDENTITY')

    def test_actual_measurement_context_not_merged(self):
        self.mutated(integration.CONTEXT, lambda d: d['connections'][2].update(candidateKind='SHARED_CORE_CANDIDATE'), 'CONTEXT_IDENTITY')

    def test_context_direction_cannot_reverse(self):
        def mutate(d):
            e = d['connections'][0]
            e['source'], e['target'] = e['target'], e['source']
        self.mutated(integration.CONTEXT, mutate, 'CONTEXT_DIRECTION')

    def test_expert_approval_cannot_be_fabricated(self):
        self.mutated(integration.CONTEXT, lambda d: d.update(expertApproval='APPROVED'), 'EXPERT_PROMOTION')

    def test_overlay_schema_rejects_eighth_package_and_publication(self):
        from jsonschema import Draft202012Validator
        schema = integration.read(ROOT, integration.DIRECTORY / 'integration.schema.json')
        baseline = integration.model(ROOT)
        for mutate in [lambda d: d['counts'].update(independentPackages=8),
                       lambda d: d.update(publishable=True),
                       lambda d: d.update(canonicalApproval='APPROVED')]:
            d = copy.deepcopy(baseline)
            mutate(d)
            self.assertTrue(list(Draft202012Validator(schema).iter_errors(d)))


if __name__ == '__main__':
    unittest.main()
