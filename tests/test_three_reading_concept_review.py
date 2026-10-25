"""Source, reference and approval boundary mutations on disposable copies."""
from pathlib import Path
import json,shutil,sys,tempfile,unittest
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'))
import three_reading_concept_review as review

class ThreeReadingConceptTests(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory();self.addCleanup(temp.cleanup);self.root=Path(temp.name)
        shutil.copytree(ROOT,self.root,dirs_exist_ok=True,ignore=shutil.ignore_patterns('__pycache__','.git'))
    def change(self,name,fn):
        p=self.root/review.BASE/name;d=json.loads(p.read_text());fn(d);p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
    def fails(self,code):
        with self.assertRaisesRegex(ValueError,code):review.validate(self.root)
    def test_baseline_is_read_only_without_semantic_approval(self):
        before={p:p.read_bytes() for p in self.root.rglob('*') if p.is_file() and '__pycache__' not in p.parts}
        r=review.validate(self.root);self.assertEqual((r['sourceConcepts'],r['sourceObjectives'],r['reviewCandidates']),(13,1,10))
        self.assertEqual((r['sharedCoreCandidates'],r['distinctionRequired'],r['newSqlCases']),(2,5,0));self.assertEqual(r['semanticApproval'],'HOLD')
        self.assertEqual(before,{p:p.read_bytes() for p in before})
    def test_changed_original_source_is_rejected(self):
        p=self.root/review.PK;d=json.loads(p.read_text());d['concepts'][0]['definitionKo']='changed original';p.write_text(json.dumps(d));self.fails('SOURCE_INPUT_CHANGED')
    def test_changed_extracted_definition_is_rejected(self):
        self.change('concept-review.json',lambda d:d['sourceRecords'][0]['original'].update(definitionKo='changed copy'));self.fails('SOURCE_RECORD_DRIFT')
    def test_dangling_endpoint_is_rejected(self):
        self.change('concept-review.json',lambda d:d['candidates'][0].update(target='editorial:concept:00000000-0000-0000-0000-000000000000'));self.fails('DANGLING_COMPARISON_ENDPOINT')
    def test_count_distinction_cannot_be_shared_core(self):
        self.change('concept-review.json',lambda d:d['candidates'][8].update(candidateKind='SHARED_CORE_CANDIDATE'));self.fails('CURATED_DISTINCTION_ESCALATION')
    def test_historical_course_context_cannot_be_inferred(self):
        self.change('concept-review.json',lambda d:d['sourceRecords'][7].update(programmeId='cred:info_process_industrial_engineer'));self.fails('SOURCE_RECORD_DRIFT')
    def test_fake_semantic_approval_is_rejected(self):
        self.change('concept-review.json',lambda d:d['candidates'][0].update(semanticEquivalenceApproved=True,decision='APPROVED'));self.fails('REVIEW_SCHEMA_INVALID')
    def test_missing_input_pin_is_rejected(self):
        self.change('inputs.json',lambda d:d['files'].pop());self.fails('REVIEW_SCHEMA_INVALID')
    def test_count_reference_cannot_point_to_other_concept(self):
        self.change('concept-review.json',lambda d:d['candidates'][8]['preservedReferenceEvidence'].update(value=d['sourceRecords'][0]['id']));self.fails('PRESERVED_COUNT_REFERENCE_DRIFT')
    def test_reader_change_is_not_silently_accepted(self):
        p=self.root/review.BASE/'handoff.ko.md';p.write_text(p.read_text()+'\n승인됨\n');self.fails('HANDOFF_RENDER_DRIFT')
    def test_missing_reading_anchor_is_rejected(self):
        self.change('concept-review.json',lambda d:d['candidates'][0]['readingEvidence'][0].update(fragment='missing-reading-anchor'))
        data=json.loads((self.root/review.BASE/'concept-review.json').read_text());(self.root/review.BASE/'handoff.ko.md').write_text(review.render(data));self.fails('LOCAL_LINK_FAILURE')
    def test_duplicate_candidate_is_rejected(self):
        self.change('concept-review.json',lambda d:d['candidates'].__setitem__(1,d['candidates'][0]));self.fails('CANDIDATE_COVERAGE')
    def test_original_fixture_identity_cannot_be_escalated(self):
        self.change('concept-review.json',lambda d:d['preservedJoinHolds'].update(originalQueryByteIdentityVerified=True));self.fails('REVIEW_SCHEMA_INVALID')

if __name__=='__main__':unittest.main()
