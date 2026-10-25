import hashlib,importlib.util,json,shutil,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location("probes",ROOT/"scripts/question_variant_probes.py")
mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
class ProbeReview(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.root=Path(self.temp.name)
        shutil.copytree(ROOT/mod.PROBES,self.root/mod.PROBES)
        for pin in mod.load(ROOT/mod.PROBES/"inputs.json")["pins"]:
            dest=self.root/pin["path"];dest.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(ROOT/pin["path"],dest)
        self.path=self.root/mod.PROBES/"probes.json"
    def tearDown(self):self.temp.cleanup()
    def edit(self,fn):
        d=mod.load(self.path);fn(d);self.path.write_text(json.dumps(d,ensure_ascii=False,indent=2)+"\n")
    def kinds(self):return {x["kind"] for x in mod.check(self.root)["issues"]}
    def test_baseline36_stays_unadjudicated_and_readonly(self):
        files=[p for p in self.root.rglob("*") if p.is_file()]
        before={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
        r=mod.check(self.root)
        self.assertTrue(r["status"].startswith("PASS_"));self.assertEqual((r["rows"],r["criteria"],r["cases"]),(12,24,36))
        self.assertIsNone(r["decision"]);self.assertEqual(r["scoresWritten"],0)
        self.assertEqual(before,{str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in files})
    def test_score_insertion_is_not_approval(self):
        self.edit(lambda d:d["rows"][0]["cases"][0].update(score=2,outcome="ACCEPT"))
        self.assertIn("UNVERIFIED_CASE_ADJUDICATION",self.kinds())
    def test_synthetic_response_cannot_be_called_observed(self):
        self.edit(lambda d:d["rows"][0]["cases"][1].update(actualLearnerResponse=True))
        self.assertIn("UNOBSERVED_LEARNER_RESPONSE_CLAIM",self.kinds())
    def test_source_identity_swap_is_rejected(self):
        self.edit(lambda d:d["rows"][0].update(sourceEntityId=d["rows"][1]["sourceEntityId"]))
        self.assertIn("SOURCE_IDENTITY_CHANGED",self.kinds())
    def test_missing_response_case_is_rejected(self):
        self.edit(lambda d:d["rows"][0]["cases"].pop())
        self.assertIn("CASE_COVERAGE_CHANGED",self.kinds())
    def test_missing_review_row_is_rejected(self):
        self.edit(lambda d:d["rows"].pop())
        self.assertIn("REVIEW_COVERAGE_CHANGED",self.kinds())
    def test_or_cannot_silently_become_and(self):
        def f(d):
            next(c for r in d["rows"] for c in r["criteria"] if "또는" in c["sourceText"])["explicitOrMarker"]="REQUIRE_ALL"
        self.edit(f);self.assertIn("UNVERIFIED_CRITERION_INTERPRETATION",self.kinds())
    def test_slash_cannot_silently_be_resolved(self):
        def f(d):
            next(c for r in d["rows"] for c in r["criteria"] if "/" in c["sourceText"])["slashMeaning"]="AND"
        self.edit(f);self.assertIn("UNVERIFIED_CRITERION_INTERPRETATION",self.kinds())
    def test_actual_rubric_drift_is_rejected(self):
        p=self.root/"content/drafts/info-process-engineer/c03/practice.ko.json";d=mod.load(p)
        d["questions"][4]["rubric"]["criteria"][1]["text"]="개발 영향과 시험 실행을 전부 요구"
        p.write_text(json.dumps(d))
        self.assertIn("SOURCE_INPUT_CHANGED",self.kinds());self.assertIn("CRITERION_SOURCE_CHANGED",self.kinds())
    def test_v47_quote_is_not_rewritten(self):
        self.edit(lambda d:d["rows"][0]["cases"][0].update(response="고쳐 쓴 교재 답안"))
        self.assertIn("V47_ANSWER_QUOTE_CHANGED",self.kinds())
if __name__=="__main__":unittest.main()
