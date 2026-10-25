import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import seven_package_companion_integration as integration


class CompanionIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        paths = [p['path'] for p in integration.read(ROOT, integration.DIRECTORY / 'inputs.json')['files']]
        paths += [str(p.relative_to(ROOT)) for p in (ROOT / integration.DIRECTORY).iterdir() if p.is_file()]
        for path in paths:
            target = self.root / path
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / path, target)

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

    def test_baseline(self):
        r = integration.validate(self.root)
        self.assertEqual(r['preservedSourceFiles'], 1179)
        self.assertEqual(r['counts']['packageObjectivePaths'], 26)
        self.assertEqual(r['counts']['scopedUniqueEditorialIds'], 346)

    def test_read_only_no_teaching_execution(self):
        path = 'content/drafts/sw-weakness/upload-metadata/execution.receipt.json'
        before = (self.root / path).read_bytes()
        with patch('subprocess.run', side_effect=AssertionError('execution forbidden')):
            self.assertEqual(integration.validate(self.root)['newTeachingExecutions'], 0)
        self.assertEqual((self.root / path).read_bytes(), before)

    def test_original_24_path_lost(self):
        self.index(lambda d: d['prior24PackageObjectivePaths'].pop())
        self.rejected()

    def test_td07_path_lost(self):
        self.index(lambda d: d['packageObjectivePaths'].pop())
        self.rejected()

    def test_package_count_confused_with_programme_count(self):
        self.index(lambda d: d['counts'].update(programmesWithPackages=7))
        self.rejected()

    def test_os_supplement_claimed_as_eighth_package(self):
        self.index(lambda d: d['counts'].update(independentPackages=8))
        self.rejected()

    def test_os_invented_sql_prerequisite(self):
        self.index(lambda d: d['osReading'].update(sequenceStatus='OFFICIAL_SQL_PREREQUISITE'))
        self.rejected()

    def test_workbook_duplicates_graph_ids(self):
        self.index(lambda d: d['workbook'].update(newGraphEntityIds=3))
        self.rejected()

    def test_workbook_fake_score_or_completion(self):
        self.index(lambda d: d['workbook'].update(learnerState='COMPLETED', score=100))
        self.rejected()

    def test_workbook_answer_invented_at_source(self):
        self.edit(integration.WORKBOOK, lambda d: d['sections'][0].update(learnerAnswer='completed'))
        with self.assertRaisesRegex(ValueError, 'WORKBOOK_ANSWER_INVENTED'):
            integration.model(self.root)

    def test_context_relation_approval(self):
        self.index(lambda d: d['osContextCandidateRefs'][0].update(canonicalRelationId='canonical:approved'))
        self.rejected()

    def test_objective_target_reminted_as_concept(self):
        self.index(lambda d: d['osContextCandidateRefs'][0].update(target='editorial:concept:invented'))
        self.rejected()

    def test_cross_companion_duplicate_entity(self):
        td = integration.read(self.root, integration.TD)
        self.edit(integration.OS, lambda d: d['entities'][0].update(id=td['entities'][0]['id']))
        with self.assertRaisesRegex(ValueError, 'COMPANION_ID_COLLISION'):
            integration.model(self.root)

    def test_shared_reuse_double_count(self):
        self.index(lambda d: d['counts'].update(scopedUniqueEditorialIds=347))
        self.rejected()

    def test_pins_weakened(self):
        self.edit(integration.DIRECTORY / 'inputs.json', lambda d: d.update(files=[]))
        self.rejected()

    def test_prior_integration_or_receipt_mutated(self):
        p = self.root / 'scripts/six_package_sql_integration.py'
        p.write_text(p.read_text() + '\n# changed\n')
        self.rejected()

    def test_reader_false_claim(self):
        p = self.root / integration.DIRECTORY / 'README.ko.md'
        p.write_text(p.read_text() + '\nRemote PASS\n')
        self.rejected()

    def test_duplicate_json_key(self):
        p = self.root / integration.DIRECTORY / 'index.json'
        p.write_text('{"format":"duplicate",' + p.read_text()[1:])
        self.rejected()


if __name__ == '__main__':
    unittest.main()
