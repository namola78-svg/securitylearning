import copy
import hashlib
import importlib.util
import json
import tempfile
import unittest
import shutil
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
REVIEW=ROOT/"content/reviews/question-variants-20261025"
spec=importlib.util.spec_from_file_location("check_regression",ROOT/"scripts/question_variant_review.py")
mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
C02="content/drafts/info-process-engineer/c02/practice.ko.json"
C03="content/drafts/info-process-engineer/c03/practice.ko.json"

class EditorialRegression(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.pkg=Path(self.temp.name)/"review"
        self.pkg.mkdir()
        for name in ["provenance.json","baseline.json","analysis.json","evidence.json","review-sheet.json"]:
            shutil.copyfile(REVIEW/name,self.pkg/name)
        shutil.copytree(REVIEW/"sources",self.pkg/"sources")
        self.repo=self.pkg/"sources/repository"
        for pin in mod.load(REVIEW/"provenance.json")["repositoryPins"]:
            dest=self.repo/pin["path"];dest.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(ROOT/pin["path"],dest)
    def tearDown(self):self.temp.cleanup()
    def edit(self,path,fn):
        dest=self.repo/path;value=json.loads(dest.read_text());fn(value)
        dest.write_text(json.dumps(value,ensure_ascii=False,indent=2)+"\n")
    def check(self):return mod.compare(self.repo,self.pkg)
    def kinds(self,result):return {x["kind"] for x in result["issues"]}
    def test_unchanged_166_reproduces_counts_without_approval(self):
        r=self.check()
        self.assertTrue(r["status"].startswith("PASS_"))
        self.assertEqual(r["counts"],dict(questions=166,allFieldsMatch=154,variants=12,
                                        promptMatches=157,answerMatches=155,explanationMatches=154))
        self.assertFalse(r["semanticEquivalenceApproved"])
        self.assertIsNone(r["reviewer"]);self.assertIsNone(r["decision"])
    def test_answer_change_requires_review_and_returns_before_after(self):
        self.edit(C03,lambda d:d["questions"][4].update(modelAnswer="모델만 고친다."))
        r=self.check()
        self.assertEqual(r["status"],"REVIEW_REQUIRED")
        c=next(c for c in r["textChanges"] if c["field"]=="answer")
        self.assertIn("승인 API",c["before"]);self.assertEqual(c["after"],"모델만 고친다.")
    def test_prompt_change_not_hidden_by_same_answer(self):
        self.edit(C03,lambda d:d["questions"][5].update(prompt="검증이 끝났는가?"))
        self.assertIn("QUESTION_TEXT_CHANGED",self.kinds(self.check()))
    def test_explanation_change_detected(self):
        self.edit(C02,lambda d:d["questions"][0].update(rationale="제품을 반드시 구매한다."))
        self.assertIn("QUESTION_TEXT_CHANGED",self.kinds(self.check()))
    def test_rubric_only_drift_detected_even_when_counts_match(self):
        self.edit(C03,lambda d:d["questions"][4]["rubric"]["criteria"][1].update(text="API와 시험 사례를 모두 필수로 한다."))
        r=self.check()
        self.assertEqual(r["counts"]["variants"],12)
        self.assertEqual(r["textChanges"],[])
        self.assertIn("QUESTION_RECORD_CHANGED",self.kinds(r))
        self.assertEqual(r["assessmentChanges"][0]["field"],"rubric")
        self.assertIn("또는",r["assessmentChanges"][0]["before"]["criteria"][1]["text"])
        self.assertIn("모두",r["assessmentChanges"][0]["after"]["criteria"][1]["text"])
    def test_objective_link_only_change_detected(self):
        self.edit(C02,lambda d:d["questions"][0].update(objectiveIds=["LO1"]))
        self.assertIn("QUESTION_RECORD_CHANGED",self.kinds(self.check()))
    def test_changed_previously_matching_question_detected(self):
        path="content/drafts/info-process-engineer/c01/practice.ko.json"
        self.edit(path,lambda d:d["questions"][0].update(modelAnswer="바뀐 답안"))
        r=self.check()
        self.assertEqual(r["counts"]["variants"],13)
        self.assertIn("VARIANT_ID_SET_CHANGED",self.kinds(r))
    def test_missing_question_detected(self):
        self.edit(C02,lambda d:d["questions"].pop(0))
        self.assertIn("QUESTION_MISSING",self.kinds(self.check()))
    def test_added_question_detected(self):
        def add(d):
            q=copy.deepcopy(d["questions"][0]);q.update(id="Q_NEW",sourceEntityId="editorial:question:NEW")
            d["questions"].append(q)
        self.edit(C02,add)
        self.assertIn("QUESTION_ADDED",self.kinds(self.check()))
    def test_duplicate_source_identity_rejected(self):
        self.edit(C02,lambda d:d["questions"].append(copy.deepcopy(d["questions"][0])))
        with self.assertRaisesRegex(ValueError,"duplicate question"):self.check()
    def test_new_practice_file_is_not_ignored(self):
        new=self.repo/"content/drafts/info-process-engineer/c17/practice.ko.json"
        new.parent.mkdir()
        q=mod.load(self.repo/C02)["questions"][0]
        q.update(id="Q1",sourceEntityId="editorial:question:ADDED-MODULE")
        new.write_text(json.dumps({"questions":[q]}))
        self.assertIn("QUESTION_ADDED",self.kinds(self.check()))
    def test_whitespace_change_keeps_normalized_counts_but_invalidates_input(self):
        self.edit(C02,lambda d:d["questions"][0].update(prompt=d["questions"][0]["prompt"]+"  \n"))
        r=self.check()
        self.assertEqual(r["counts"]["variants"],12)
        self.assertEqual(r["status"],"REVIEW_REQUIRED")
        self.assertTrue(r["textChanges"][0]["whitespaceOnly"])
    def test_handbook_selected_value_change_and_bad_digest_detected(self):
        path="content/bridges/handbook-v47/source-values.json"
        id=mod.load(self.repo/C02)["questions"][0]["sourceEntityId"]
        def edit(d):
            next(x for x in d["records"] if x["value"].get("id")==id)["value"]["answer"]="다른 답"
        self.edit(path,edit)
        r=self.check()
        self.assertIn("SELECTED_VALUE_DIGEST_INVALID",self.kinds(r))
        self.assertTrue(any(c["side"]=="handbook" for c in r["textChanges"]))
    def test_module_objective_text_drift_detected(self):
        path="content/drafts/info-process-engineer/c02/module.json"
        self.edit(path,lambda d:d["learningObjectives"][0].update(text="다른 목표"))
        self.assertIn("INPUT_CHANGED",self.kinds(self.check()))
    def test_lesson_only_drift_detected(self):
        path=self.repo/"content/drafts/info-process-engineer/c03/lesson.ko.md"
        path.write_text(path.read_text()+"\n요구를 임의 승인한다.\n")
        self.assertIn("INPUT_CHANGED",self.kinds(self.check()))
    def test_answer_document_only_drift_detected(self):
        path=self.repo/"content/drafts/info-process-engineer/c03/answers.ko.md"
        path.write_text(path.read_text().replace("검토자","작성자",1))
        self.assertIn("INPUT_CHANGED",self.kinds(self.check()))
    def test_deleted_pinned_file_detected(self):
        (self.repo/"content/drafts/info-process-engineer/c03/answers.ko.md").unlink()
        self.assertIn("INPUT_MISSING",self.kinds(self.check()))
    def test_fabricated_approval_rejected(self):
        path=self.pkg/"analysis.json";d=mod.load(path);d["boundary"]["decision"]="APPROVED"
        d["boundary"]["semanticEquivalenceApproved"]=True;path.write_text(json.dumps(d))
        self.assertIn("UNAUTHORIZED_APPROVAL_STATE",self.kinds(self.check()))
    def test_raw_html_change_with_matching_text_is_still_review_required(self):
        extract=mod.load(self.pkg/"sources/handbook-v47-extract.json")
        entities=[r["value"] for r in extract["records"]]
        p=self.pkg/"candidate.html"
        p.write_text('<script type="application/json" id="editorial-learning-bundle">'+json.dumps({"entities":entities})+'</script>')
        r=mod.compare(self.repo,self.pkg,p)
        self.assertIn("HANDBOOK_BYTES_CHANGED",self.kinds(r))
        self.assertEqual(r["counts"]["variants"],12)
    def test_duplicate_raw_handbook_id_rejected(self):
        q=mod.load(self.pkg/"evidence.json")[0]["handbookQuestion"]
        p=self.pkg/"candidate.html"
        p.write_text('<script id="editorial-learning-bundle">'+json.dumps({"entities":[q,q]})+'</script>')
        with self.assertRaisesRegex(ValueError,"duplicate handbook"):mod.compare(self.repo,self.pkg,p)
    def test_raw_html_invalid_json_rejected(self):
        p=self.pkg/"candidate.html";p.write_text('<script id="editorial-learning-bundle">{bad}</script>')
        with self.assertRaises(ValueError):mod.compare(self.repo,self.pkg,p)
    def test_checker_never_writes_inputs_or_decisions(self):
        paths=[p for p in self.pkg.rglob("*") if p.is_file()]
        before={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
        result=self.check()
        after={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
        self.assertEqual(before,after)
        self.assertEqual(result["inputWrites"],0)
    def test_moved_question_is_tracked_by_source_id(self):
        self.edit(C02,lambda d:d["questions"].reverse())
        r=self.check()
        self.assertEqual(r["counts"]["variants"],12)
        self.assertEqual(r["textChanges"],[])
        self.assertEqual(r["status"],"REVIEW_REQUIRED")
    def test_unverified_reviewer_and_decision_cannot_become_approval(self):
        p=self.pkg/"review-sheet.json";d=mod.load(p)
        d["rows"][0].update(reviewer="SYNTHETIC-NOT-A-PERSON",decision="APPROVED",
                            semanticEquivalenceApproved=True)
        p.write_text(json.dumps(d))
        r=self.check()
        self.assertIn("UNVERIFIED_REVIEW_SHEET_CHANGE",self.kinds(r))
        self.assertFalse(r["semanticEquivalenceApproved"])
        self.assertIsNone(r["reviewer"]);self.assertIsNone(r["decision"])
    def test_review_sheet_coverage_must_remain_twelve(self):
        p=self.pkg/"review-sheet.json";d=mod.load(p);d["rows"].pop()
        p.write_text(json.dumps(d))
        r=self.check()
        self.assertIn("REVIEW_SHEET_ID_SET_CHANGED",self.kinds(r))
        self.assertIn("REVIEW_SHEET_COUNT_CHANGED",self.kinds(r))

if __name__=="__main__":unittest.main()
