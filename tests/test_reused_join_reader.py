"""Independent semantic probes and fidelity/approval boundary regressions."""
from pathlib import Path
import importlib.util,json,shutil,sys,tempfile,unittest
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'))
import reused_join_reader as review

class ReusedJoinTests(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory();self.addCleanup(temp.cleanup);self.root=Path(temp.name)
        shutil.copytree(ROOT,self.root,dirs_exist_ok=True,ignore=shutil.ignore_patterns('__pycache__','.git'))
        self.base=self.root/review.DIRECTORY
    def change(self,name,fn):
        p=self.base/name;d=json.loads(p.read_text());fn(d);p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
    def execute(self):
        spec=importlib.util.spec_from_file_location('test_reconstructed_join',self.base/'verify_reconstructed.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m.run(self.base)
    def test_baseline_preserves_source_and_separates_counts(self):
        before={p:p.read_bytes() for p in self.root.rglob('*') if p.is_file() and '__pycache__' not in p.parts}
        result=review.run(self.root)
        self.assertEqual((result['sourceRecords'],result['preservedIds'],result['projectedReferences'],result['sourceUnitDifferencesOnHold']),(9,22,33,6))
        self.assertEqual((result['displayQueriesExecuted'],result['newAuthoredQuestions'],result['canonicalWrites']),(6,0,0))
        self.assertEqual(before,{p:p.read_bytes() for p in before})
    def test_silent_unit_ownership_fix_is_rejected(self):
        self.change('reference-projection.json',lambda d:d.update(sourceUnitDifferences=[]))
        with self.assertRaisesRegex(ValueError,'REFERENCE_PROJECTION_DRIFT'):review.run(self.root)
    def test_unrecorded_source_edit_is_rejected(self):
        self.change('source-values.json',lambda d:d['records'][0]['value']['questions'][0].update(answer='changed'))
        with self.assertRaisesRegex(ValueError,'REUSE_INPUT_CHANGED'):review.run(self.root)
    def test_reader_answer_drift_is_rejected(self):
        p=self.base/'reader.ko.md';p.write_text(p.read_text()+'\n새 승인 답안\n')
        with self.assertRaisesRegex(ValueError,'RENDERED_READER_DRIFT'):review.run(self.root)
    def test_invented_id_is_rejected(self):
        self.change('reference-projection.json',lambda d:d['preservedEditorialIds'].__setitem__(0,'canon:invented'))
        with self.assertRaisesRegex(ValueError,'REFERENCE_PROJECTION_DRIFT'):review.run(self.root)
    def test_rights_approval_escalation_is_rejected(self):
        self.change('manifest.json',lambda d:d.update(rightsStatus='CLEARED'))
        with self.assertRaisesRegex(ValueError,'REUSE_APPROVAL_ESCALATION'):review.run(self.root)
    def test_historical_receipt_cannot_be_current(self):
        self.change('manifest.json',lambda d:d.update(historicalExecutionReusedAsCurrent=True))
        with self.assertRaisesRegex(ValueError,'PROJECTION_SCHEMA_INVALID'):review.run(self.root)
    def test_removed_pin_is_rejected(self):
        self.change('manifest.json',lambda d:d.update(files=[]))
        with self.assertRaisesRegex(ValueError,'PIN_COVERAGE'):review.run(self.root)
    def test_original_fixture_cannot_be_claimed_available(self):
        self.change('manifest.json',lambda d:d.update(originalFixtureBytesAvailable=True))
        with self.assertRaisesRegex(ValueError,'PROJECTION_SCHEMA_INVALID'):review.run(self.root)
    def test_on_to_where_semantic_change_is_detected(self):
        def mutate(d):d['queries'][1]['displaySql']=d['queries'][2]['displaySql']
        self.change('display-cases.json',mutate)
        with self.assertRaisesRegex(AssertionError,'J02:ROW_MISMATCH'):self.execute()
    def test_count_star_is_not_count_nullable(self):
        self.change('display-cases.json',lambda d:d['queries'][4]['expectedRows'][1].__setitem__(3,1))
        with self.assertRaisesRegex(AssertionError,'J05:ROW_MISMATCH'):self.execute()
    def test_missing_reference_target_is_rejected(self):
        snapshot=json.loads((self.base/'source-values.json').read_text())
        snapshot['records'][0]['value']['questions'][0]['conceptIds'].append('editorial:concept:missing')
        with self.assertRaisesRegex(ValueError,'DANGLING_REUSED_REFERENCE'):review.projection(snapshot)
    def test_write_statement_is_rejected(self):
        self.change('display-cases.json',lambda d:d['queries'][0].update(displaySql='DELETE FROM courses;'))
        with self.assertRaisesRegex(AssertionError,'SELECT_ONLY'):self.execute()
    def test_reordered_oracle_is_rejected(self):
        self.change('display-cases.json',lambda d:d['queries'][0]['expectedRows'].reverse())
        with self.assertRaisesRegex(AssertionError,'J01:ROW_MISMATCH'):self.execute()

if __name__=='__main__':unittest.main()
