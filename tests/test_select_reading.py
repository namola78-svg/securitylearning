"""SELECT companion graph and result-boundary mutations on disposable copies."""
from pathlib import Path
import importlib.util,json,shutil,sys,tempfile,unittest
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'))
import select_reading_review as review


class SelectReadingTests(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory();self.addCleanup(temp.cleanup);self.root=Path(temp.name)
        shutil.copytree(ROOT,self.root,dirs_exist_ok=True,ignore=shutil.ignore_patterns('__pycache__','.git'))
        self.base=self.root/review.BASE

    def change(self,path,fn):
        p=self.root/path;d=json.loads(p.read_text());fn(d);p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')

    def lab(self):
        spec=importlib.util.spec_from_file_location('test_select_lab',self.base/'verify_queries.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m.run(self.base)

    def test_baseline_is_read_only_and_counts_are_separate(self):
        before={str(p):p.read_bytes() for p in self.root.rglob('*') if p.is_file() and '__pycache__' not in p.parts}
        result=review.run(self.root);self.assertEqual((result['entities'],result['relations'],result['combinedUniqueEditorialIds']),(37,111,233));self.assertEqual(result['memorySelectQueries'],6);self.assertEqual(result['preservedProgrammePackages'],5)
        self.assertEqual(before,{name:Path(name).read_bytes() for name in before})

    def test_wrong_parent_fixture_is_rejected(self):
        p=self.base.parent/'lab.sql';p.write_text(p.read_text()+'-- changed\n')
        with self.assertRaisesRegex(ValueError,'PARENT_FIXTURE_CHANGED'):review.run(self.root)

    def test_official_mapping_cannot_be_copied(self):
        self.change(review.BASE/'learning-supplement.json',lambda d:d.update(officialMappings=[{'copiedFrom':'M11'}]))
        with self.assertRaisesRegex(ValueError,'SCHEMA_INVALID'):review.run(self.root)

    def test_canonical_id_invention_is_rejected(self):
        self.change(review.BASE/'learning-supplement.json',lambda d:d['entities'][0].update(canonicalId='canon:invented'))
        with self.assertRaisesRegex(ValueError,'SCHEMA_INVALID'):review.run(self.root)

    def test_missing_explanation_edge_is_rejected(self):
        self.change(review.BASE/'learning-supplement.json',lambda d:d['relations'].remove(next(e for e in d['relations'] if e['predicate']=='hasExplanation')))
        with self.assertRaisesRegex(ValueError,'SUPPLEMENT_RELATION_COUNT'):review.run(self.root)

    def test_reversed_objective_edge_is_rejected(self):
        def reverse(d):
            e=next(e for e in d['relations'] if e['predicate']=='targetsObjective');e['source'],e['target']=e['target'],e['source']
        self.change(review.BASE/'learning-supplement.json',reverse)
        with self.assertRaisesRegex(ValueError,'RELATION_RANGE'):review.run(self.root)

    def test_wrong_grouping_has_different_rows(self):
        self.change(review.BASE/'queries.json',lambda d:d['queries'][2].update(sql=d['queries'][3]['sql']))
        with self.assertRaisesRegex(AssertionError,'ROW_OR_ORDER_MISMATCH'):self.lab()

    def test_wrong_sort_oracle_is_rejected(self):
        self.change(review.BASE/'queries.json',lambda d:d['queries'][4]['expectedRows'].reverse())
        with self.assertRaisesRegex(AssertionError,'ROW_OR_ORDER_MISMATCH'):self.lab()

    def test_write_statement_is_not_a_select_case(self):
        self.change(review.BASE/'queries.json',lambda d:d['queries'][0].update(sql='DELETE FROM inspection;'))
        with self.assertRaisesRegex(AssertionError,'SELECT_REQUIRED'):self.lab()


if __name__=='__main__':unittest.main()
