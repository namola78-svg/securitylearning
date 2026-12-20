import copy
import hashlib
import unittest
from manifest_receipts import MANIFEST, RECEIPTS, POLICY, manifest_fingerprint, bound_receipt_example
from contract_reference import PROFILES

def fixture(question=False):
    blobs={}
    def asset(key,kind,data,deps=None):
        raw=data.encode();blobs[(key,"r1")]=raw
        return {"id":key,"kind":kind,"revision":"r1","sha256":hashlib.sha256(raw).hexdigest(),"dependencies":deps or []}
    assets=[asset("asset:body","BODY","독립 합성 본문")]
    if question:
        assets += [asset("asset:question","QUESTION","synthetic prompt",["asset:key","asset:rubric"]),
                   asset("asset:key","ANSWER_KEY","synthetic key"),asset("asset:rubric","RUBRIC","synthetic rubric")]
    return {"schema":MANIFEST,"contentId":"content:synthetic-contract","rowVersion":"9007199254740993",
            "title":"합성 계약 예시","contentKind":"question" if question else "lesson","programmeId":"cred:fixture",
            "programmeVersionId":"standard:fixture-v1","conceptIds":["concept:two","concept:one"],
            "relationContractDigest":"a"*64,"assets":assets},blobs

def receipt_fixture(event="RESPONSE"):
    manifest,blobs=fixture(True)
    revision=manifest_fingerprint(manifest,blobs)["revisionRef"]
    scope={"learnerId":"00000000-0000-4000-8000-000000000001","contentId":manifest["contentId"],"revisionRef":revision,
           "programmeId":manifest["programmeId"],"programmeVersionId":manifest["programmeVersionId"],"conceptId":"concept:one","eventKind":event}
    receipts=[]
    for kind in sorted(PROFILES[event]):
        details={"witnessRef":"synthetic:witness"}
        if kind=="ATTEMPT_RECEIPT":details={"attemptId":"attempt:fixture","completedAt":900}
        if kind=="ASSESSMENT":details={"attemptId":"attempt:fixture","rubricRevisionRef":"rubric:fixture-r1","gradingReceiptRef":"grade:fixture","responseDigest":"b"*64}
        receipts.append({"id":"receipt:"+kind,"kind":kind,"readReceiptId":"read:fixture","scope":copy.deepcopy(scope),
                         "observedAt":950,"validFrom":800,"validUntil":1600,"verdict":"ELIGIBLE","evidenceRef":"evidence:synthetic","details":details})
    return {"schema":RECEIPTS,"policyVersion":POLICY,"provenance":"SYNTHETIC_TEST","readReceiptId":"read:fixture",
            "capturedAt":1000,"validUntil":1500,"scope":copy.deepcopy(scope),"receipts":receipts},scope

def evaluate(bundle,scope,now=1100,age=300):
    return bound_receipt_example(bundle,scope,now,age)

def find(bundle,kind):return next(r for r in bundle["receipts"] if r["kind"]==kind)

class ManifestTests(unittest.TestCase):
    def test_lesson_and_question(self):
        for question in (False,True):
            m,b=fixture(question);self.assertRegex(manifest_fingerprint(m,b)["revisionRef"],r"^slcr1_[0-9a-f]{64}$")
    def test_order_of_sets_does_not_change_fingerprint(self):
        m,b=fixture(True);expected=manifest_fingerprint(m,b)
        m["conceptIds"].reverse();m["assets"].reverse()
        find_asset=next(a for a in m["assets"] if a["kind"]=="QUESTION");find_asset["dependencies"].reverse()
        self.assertEqual(expected,manifest_fingerprint(m,b))
    def test_each_semantic_field_changes_revision(self):
        m,b=fixture();expected=manifest_fingerprint(m,b)
        for key,value in {"title":"다른 제목","programmeId":"prog:other","programmeVersionId":"standard:other","conceptIds":["concept:other"],"relationContractDigest":"b"*64}.items():
            v=copy.deepcopy(m);v[key]=value
            with self.subTest(key=key):self.assertNotEqual(expected["revisionRef"],manifest_fingerprint(v,b)["revisionRef"])
    def test_same_locator_changed_bytes_detected(self):
        m,b=fixture();b[("asset:body","r1")]=b"changed at same location"
        with self.assertRaisesRegex(ValueError,"ASSET_DIGEST_MISMATCH"):manifest_fingerprint(m,b)
    def test_rehashed_changed_bytes_change_revision(self):
        m,b=fixture();expected=manifest_fingerprint(m,b)
        b[("asset:body","r1")]=b"changed";m["assets"][0]["sha256"]=hashlib.sha256(b"changed").hexdigest()
        self.assertNotEqual(expected["revisionRef"],manifest_fingerprint(m,b)["revisionRef"])
    def test_missing_dependency(self):
        m,b=fixture(True);m["assets"][1]["dependencies"].append("asset:missing")
        with self.assertRaisesRegex(ValueError,"DEPENDENCY_UNAVAILABLE"):manifest_fingerprint(m,b)
    def test_dependency_cycle(self):
        m,b=fixture(True);m["assets"][2]["dependencies"]=["asset:question"]
        with self.assertRaisesRegex(ValueError,"DEPENDENCY_CYCLE"):manifest_fingerprint(m,b)
    def test_question_requires_key_and_rubric(self):
        for removed in ("asset:key","asset:rubric"):
            m,b=fixture(True);m["assets"][1]["dependencies"].remove(removed)
            with self.subTest(removed=removed),self.assertRaisesRegex(ValueError,"GRADING_DEPENDENCIES_REQUIRED"):manifest_fingerprint(m,b)
    def test_orphan_grading_asset(self):
        m,b=fixture(True);extra=copy.deepcopy(m["assets"][2]);extra["id"]="asset:orphan";m["assets"].append(extra);b[("asset:orphan","r1")]=b[("asset:key","r1")]
        with self.assertRaisesRegex(ValueError,"ORPHAN_GRADING_ASSET"):manifest_fingerprint(m,b)
    def test_missing_or_duplicate_body(self):
        for mode in ("missing","duplicate"):
            m,b=fixture();m["assets"][0]["kind"]="EXPLANATION"
            if mode=="duplicate":
                m,b=fixture();extra=copy.deepcopy(m["assets"][0]);extra["id"]="asset:other";m["assets"].append(extra);b[("asset:other","r1")]=b[("asset:body","r1")]
            with self.subTest(mode=mode),self.assertRaisesRegex(ValueError,"BODY_REQUIRED"):manifest_fingerprint(m,b)
    def test_duplicate_concept_or_asset(self):
        m,b=fixture();m["conceptIds"].append(m["conceptIds"][0])
        with self.assertRaisesRegex(ValueError,"DUPLICATE_IDENTIFIER"):manifest_fingerprint(m,b)
        m,b=fixture();m["assets"].append(copy.deepcopy(m["assets"][0]))
        with self.assertRaisesRegex(ValueError,"DUPLICATE_OR_SELF_REFERENCE"):manifest_fingerprint(m,b)
    def test_extra_manifest_field_and_version(self):
        for key,value in (("clientApproved",True),("schema","future")):
            m,b=fixture();m[key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):manifest_fingerprint(m,b)
    def test_missing_blob_or_unlisted_blob(self):
        for mode in ("missing","extra"):
            m,b=fixture()
            if mode=="missing":b.clear()
            else:b[("asset:unlisted","r1")]=b"extra"
            with self.subTest(mode=mode),self.assertRaises(ValueError):manifest_fingerprint(m,b)
    def test_bounds(self):
        m,b=fixture();raw=b"x"*(2*1024*1024+1);b[("asset:body","r1")]=raw;m["assets"][0]["sha256"]=hashlib.sha256(raw).hexdigest()
        with self.assertRaisesRegex(ValueError,"ASSET_BYTE_LIMIT"):manifest_fingerprint(m,b)
        m,b=fixture();m["assets"]*=65
        with self.assertRaisesRegex(ValueError,"ASSET_LIMIT"):manifest_fingerprint(m,b)
    def test_unsupported_kind(self):
        m,b=fixture();m["contentKind"]="practical_exercise"
        with self.assertRaisesRegex(ValueError,"UNSUPPORTED_CONTENT_KIND"):manifest_fingerprint(m,b)
    def test_unicode_is_not_silently_normalized(self):
        m,b=fixture();m["title"]="é";a=manifest_fingerprint(m,b);m["title"]="e\u0301"
        self.assertNotEqual(a["revisionRef"],manifest_fingerprint(m,b)["revisionRef"])
    def test_lone_surrogate_refused(self):
        m,b=fixture();m["title"]="\ud800"
        with self.assertRaisesRegex(ValueError,"TITLE"):manifest_fingerprint(m,b)

class ReceiptTests(unittest.TestCase):
    def test_supported_profiles_never_allow_operations(self):
        for event in ("ATTEMPT","RESPONSE"):
            b,s=receipt_fixture(event);r=evaluate(b,s)
            self.assertEqual(r["modelDecision"],"ELIGIBLE");self.assertEqual(r["decision"],"HOLD")
            for k in ("profileApproved","operationalAllowed","writeAllowed","projectionAllowed"):self.assertIs(r[k],False)
    def test_unsupported_typed_profiles_hold(self):
        for event in ("CONFIDENCE_SELF_REPORT","REVIEW","INVALIDATION","CORRECTION"):
            b,s=receipt_fixture();s["eventKind"]=event;b["scope"]=copy.deepcopy(s)
            self.assertEqual(evaluate(b,s)["modelDecision"],"HOLD")
    def test_every_scope_dimension_is_bound(self):
        for key,value in {"learnerId":"00000000-0000-4000-8000-000000000002","contentId":"content:other","revisionRef":"slcr1_"+"c"*64,"programmeId":"prog:other","programmeVersionId":"standard:other","conceptId":"concept:other","eventKind":"ATTEMPT"}.items():
            b,s=receipt_fixture();find(b,"SOURCE")["scope"][key]=value
            with self.subTest(key=key):self.assertEqual(evaluate(b,s)["modelDecision"],"HOLD")
    def test_wrong_read_receipt_id(self):
        b,s=receipt_fixture();find(b,"RIGHTS")["readReceiptId"]="read:other"
        self.assertEqual(evaluate(b,s)["modelDecision"],"HOLD")
    def test_invalid_root_suppresses_untrusted_reject(self):
        b,s=receipt_fixture();b["schema"]="future";find(b,"RIGHTS")["verdict"]="REJECT"
        self.assertEqual(evaluate(b,s)["modelDecision"],"HOLD")
    def test_root_expiry_and_age_boundary(self):
        for now,age,expected in ((1000,300,"ELIGIBLE"),(1300,300,"ELIGIBLE"),(1301,300,"HOLD"),(1500,1000,"HOLD"),(999,300,"HOLD")):
            b,s=receipt_fixture()
            with self.subTest(now=now):self.assertEqual(evaluate(b,s,now,age)["modelDecision"],expected)
    def test_receipt_time_boundaries(self):
        for key,value in (("validUntil",1100),("observedAt",1001),("validFrom",951),("validUntil",False)):
            b,s=receipt_fixture();find(b,"SOURCE")[key]=value
            with self.subTest(key=key,value=value):self.assertEqual(evaluate(b,s)["modelDecision"],"HOLD")
    def test_every_required_receipt_missing_holds(self):
        for kind in PROFILES["RESPONSE"]:
            b,s=receipt_fixture();b["receipts"]=[r for r in b["receipts"] if r["kind"]!=kind]
            with self.subTest(kind=kind):self.assertEqual(evaluate(b,s)["modelDecision"],"HOLD")
    def test_duplicate_kind_or_id_holds(self):
        b,s=receipt_fixture();b["receipts"].append(copy.deepcopy(b["receipts"][0]))
        self.assertEqual(evaluate(b,s)["modelDecision"],"HOLD")
        b,s=receipt_fixture();find(b,"SOURCE")["id"]=find(b,"RIGHTS")["id"]
        self.assertEqual(evaluate(b,s)["modelDecision"],"HOLD")
    def test_attempt_and_assessment_must_match(self):
        b,s=receipt_fixture();find(b,"ASSESSMENT")["details"]["attemptId"]="attempt:other"
        self.assertEqual(evaluate(b,s)["modelDecision"],"HOLD")
    def test_future_completion_holds(self):
        b,s=receipt_fixture();find(b,"ATTEMPT_RECEIPT")["details"]["completedAt"]=951
        self.assertEqual(evaluate(b,s)["modelDecision"],"HOLD")
    def test_each_assessment_field_required(self):
        for key in ("attemptId","rubricRevisionRef","gradingReceiptRef","responseDigest"):
            b,s=receipt_fixture();del find(b,"ASSESSMENT")["details"][key]
            with self.subTest(key=key):self.assertEqual(evaluate(b,s)["modelDecision"],"HOLD")
    def test_client_usable_or_score_field_refused(self):
        for key,value in (("usable",True),("clientScore",100),("answerKey","secret")):
            b,s=receipt_fixture();find(b,"ASSESSMENT")[key]=value
            with self.subTest(key=key):self.assertEqual(evaluate(b,s)["modelDecision"],"HOLD")
    def test_verified_model_reject_beats_missing(self):
        b,s=receipt_fixture();find(b,"RIGHTS")["verdict"]="REJECT";b["receipts"].remove(find(b,"SOURCE"))
        self.assertEqual(evaluate(b,s)["modelDecision"],"REJECT")
        b["receipts"].reverse();self.assertEqual(evaluate(b,s)["modelDecision"],"REJECT")
    def test_stale_model_reject_does_not_outrank_hold(self):
        b,s=receipt_fixture();r=find(b,"RIGHTS");r["verdict"]="REJECT";r["validUntil"]=1100
        self.assertEqual(evaluate(b,s)["modelDecision"],"HOLD")
    def test_invalid_inputs_fail_closed(self):
        for mutation in ({"receipts":[None]},{"receipts":[]},{"capturedAt":True},{"policyVersion":"unknown"},{"provenance":"SERVER"}):
            b,s=receipt_fixture();b.update(mutation)
            with self.subTest(mutation=mutation):self.assertEqual(evaluate(b,s)["modelDecision"],"HOLD")
        b,s=receipt_fixture();self.assertEqual(evaluate(b,s,age=True)["modelDecision"],"HOLD")
    def test_reason_codes_do_not_echo_sensitive_values(self):
        b,s=receipt_fixture();find(b,"ASSESSMENT")["answerKey"]="synthetic-secret"
        output=str(evaluate(b,s))
        for value in (s["learnerId"],s["revisionRef"],"synthetic-secret"):self.assertNotIn(value,output)

if __name__=="__main__":unittest.main(verbosity=2)
