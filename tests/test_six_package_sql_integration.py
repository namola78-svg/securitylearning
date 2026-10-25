"""Integration-only regressions; prior PR tests are counted separately."""
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import six_package_sql_integration as integration


class IntegrationRegression(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        manifest = integration.read(ROOT, integration.DIRECTORY / 'inputs.json')
        paths = [e['path'] for e in manifest['files']]
        paths += [str(p.relative_to(ROOT)) for p in (ROOT / integration.DIRECTORY).iterdir() if p.is_file()]
        for p in paths:
            target = self.root / p
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / p, target)

    def tearDown(self):
        self.tmp.cleanup()

    def edit(self, path, mutation):
        p = self.root / path
        data = json.loads(p.read_text())
        mutation(data)
        p.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n')

    def index(self, mutation):
        self.edit(integration.DIRECTORY / 'index.json', mutation)

    def rejected(self):
        with self.assertRaises(ValueError):
            integration.validate(self.root)

    def test_combined_baseline(self):
        result = integration.validate(self.root)
        self.assertEqual(result['preservedSourceFiles'], 1080)
        self.assertEqual(result['preservedPackageObjectivePaths'], 24)
        self.assertEqual(result['scopedUniqueDefinitionIds'], 284)

    def test_no_teaching_or_shell_execution_and_receipt_preserved(self):
        path = 'content/drafts/sw-weakness/object-authorization/execution.receipt.json'
        before = (self.root / path).read_bytes()
        with patch('subprocess.run', side_effect=AssertionError('execution forbidden')):
            result = integration.validate(self.root)
        self.assertEqual(result['newTeachingExecutions'], 0)
        self.assertEqual((self.root / path).read_bytes(), before)

    def test_original_24_path_disconnected(self):
        self.index(lambda d: d['packageObjectivePaths'][0].update(question=[]))
        self.rejected()

    def test_sql_order_changed(self):
        self.index(lambda d: d['sqlSequence'].reverse())
        self.rejected()

    def test_select_paths_miscounted_as_package_paths(self):
        self.index(lambda d: d['preservedCounts'].update(packageObjectivePaths=28))
        self.rejected()

    def test_join_goals_claim_complete_package_chains(self):
        self.index(lambda d: d['sqlSequence'][2].update(objectiveTreatment='COMPLETE_PACKAGE_PATHS'))
        self.rejected()

    def test_known_reuse_counted_twice(self):
        self.index(lambda d: d['additionalScopes'].update(scopedUniqueDefinitionIds=285))
        self.rejected()

    def test_duplicate_boundary_candidate(self):
        self.index(lambda d: d['boundaryCandidateRefs'].__setitem__(1, d['boundaryCandidateRefs'][0]))
        self.rejected()

    def test_missing_boundary_endpoint(self):
        self.index(lambda d: d['boundaryCandidateRefs'][0].update(target='editorial:missing'))
        self.rejected()

    def test_objective_to_concept_claimed_as_equivalence(self):
        self.index(lambda d: d['boundaryCandidateRefs'][9].update(sourceKind='concept'))
        self.rejected()

    def test_join_inherits_sw_programme_from_reused_id(self):
        self.index(lambda d: d['knownReuse'][0]['occurrences'][1].update(programmeId='prog:sw_weakness_diagnostician'))
        self.rejected()

    def test_canonical_auto_approval(self):
        self.index(lambda d: d['boundaryCandidateRefs'][0].update(canonicalRelationId='canonical:approved', semanticEquivalenceApproved=True))
        self.rejected()

    def test_official_mapping_invented(self):
        self.index(lambda d: d['officialMappings'].append({'approved': True}))
        self.rejected()

    def test_input_manifest_weakened(self):
        self.edit(integration.DIRECTORY / 'inputs.json', lambda d: d.update(files=[]))
        self.rejected()

    def test_existing_validator_changed(self):
        p = self.root / 'scripts/three_reading_concept_review.py'
        p.write_text(p.read_text() + '\n# changed\n')
        with self.assertRaisesRegex(ValueError, 'PRESERVED_INPUT_CHANGED'):
            integration.validate(self.root)

    def test_unexpected_overlap_rejected_by_registry(self):
        table = integration.read(self.root, integration.TABLE)
        self.edit(integration.SELECT, lambda d: d['entities'][0].update(id=table['entities'][0]['id']))
        with self.assertRaisesRegex(ValueError, 'SUPPLEMENT_ID_COLLISION'):
            integration.model(self.root)

    def test_shared_id_requires_same_definition(self):
        def mutation(d):
            next(r for r in d['records'] if r['value']['id'] == integration.REUSED_SCOPE_ID)['value']['definition'] = 'changed definition'
        self.edit(integration.VALUES, mutation)
        with self.assertRaisesRegex(ValueError, 'REUSED_DEFINITION_DRIFT'):
            integration.model(self.root)

    def test_reference_cannot_infer_source_programme(self):
        def mutation(d):
            next(r for r in d['sourceRecords'] if r['sourcePath'] == integration.VALUES)['programmeId'] = integration.PROGRAMME
        self.edit(integration.REVIEW, mutation)
        with self.assertRaisesRegex(ValueError, 'REVIEW_SOURCE_OWNERSHIP_INFERENCE'):
            integration.model(self.root)

    def test_reader_misrepresents_results(self):
        p = self.root / integration.DIRECTORY / 'README.ko.md'
        p.write_text(p.read_text() + '\n원격 CI PASS\n')
        self.rejected()

    def test_missing_sql_reader(self):
        (self.root / 'content/reused/handbook-v47/sql-join/reader.ko.md').unlink()
        with self.assertRaises(FileNotFoundError):
            integration.validate(self.root)

    def test_duplicate_json_key(self):
        p = self.root / integration.DIRECTORY / 'index.json'
        p.write_text('{"format":"duplicate",' + p.read_text()[1:])
        self.rejected()


if __name__ == '__main__':
    unittest.main()
