#!/usr/bin/env python3
"""Validate unadjudicated editorial probes; never grade responses."""
import hashlib
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
REVIEW="content/reviews/question-variants-20261025"
PROBES=REVIEW+"/probes-20261026"
def load(path):return json.loads(Path(path).read_text(encoding="utf-8"))
def digest(value):return hashlib.sha256(json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode()).hexdigest()
def check(root=ROOT):
    root=Path(root);p=load(root/PROBES/"probes.json");pins=load(root/PROBES/"inputs.json")
    evidence=load(root/REVIEW/"evidence.json");expected={e["reviewId"]:e for e in evidence}
    issues=[]
    def fail(kind,**details):issues.append({"kind":kind,**details})
    for pin in pins["pins"]:
        path=root/pin["path"]
        if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest()!=pin["sha256"]:
            fail("SOURCE_INPUT_CHANGED",path=pin["path"])
    if hashlib.sha256((root/PROBES/"probes.json").read_bytes()).hexdigest()!=pins["probeSha256"]:
        fail("PROBE_INPUT_CHANGED")
    limits={"actualLearnerResponses":0,"gradesWritten":0,"semanticEquivalenceApproved":False,
            "rightsStatus":"UNKNOWN","publicationDecision":"HOLD","publishable":False,
            "reviewer":None,"decision":None}
    if any(p.get(k)!=v for k,v in limits.items()) or pins.get("gradeInterpretationApproved") is not False:
        fail("UNVERIFIED_APPROVAL_OR_LEARNER_CLAIM")
    if len(p["rows"])!=12 or len({r["reviewId"] for r in p["rows"]})!=12 or {r["reviewId"] for r in p["rows"]}!=set(expected):
        fail("REVIEW_COVERAGE_CHANGED")
    case_ids=set();criteria_count=0;case_count=0
    for row in p["rows"]:
        rid=row["reviewId"];e=expected.get(rid)
        if e is None:continue
        if (row.get("sourceEntityId")!=e["sourceEntityId"]
                or row.get("sourcePath")!=e["practicePath"]
                or row.get("sourcePointer")!=e["practicePointer"]
                or row.get("handbookPointer")!=e["handbookPointer"]):
            fail("SOURCE_IDENTITY_CHANGED",reviewId=rid)
        if any(row.get(k) is not None for k in ["reviewer","decision"]) or row.get("minimumEvidenceApproved") is not False:
            fail("UNVERIFIED_MINIMUM_EVIDENCE_APPROVAL",reviewId=rid)
        # Use the pinned evidence's path, not a proposed path from a probe.
        questions=load(root/e["practicePath"])["questions"]
        matches=[q for q in questions if q["sourceEntityId"]==e["sourceEntityId"]]
        if len(matches)!=1:
            fail("SOURCE_QUESTION_IDENTITY_INVALID",reviewId=rid);continue
        q=matches[0]
        if digest(q)!=row["sourceQuestionSha256"]:fail("SOURCE_QUESTION_CHANGED",reviewId=rid)
        source=q["rubric"]["criteria"]
        if len(row["criteria"])!=len(source):fail("CRITERION_COVERAGE_CHANGED",reviewId=rid)
        for index,(c,s) in enumerate(zip(row["criteria"],source)):
            criteria_count+=1
            if (c.get("criterionId")!=s["id"] or c.get("sourceText")!=s["text"]
                    or c.get("sourcePoints")!=s["points"]
                    or c.get("sourcePointer")!=e["practicePointer"]+"/rubric/criteria/"+str(index)):
                fail("CRITERION_SOURCE_CHANGED",reviewId=rid)
            expected_or="PRESERVE_SOURCE_OR" if "또는" in s["text"] else "NOT_EXPLICIT"
            expected_slash="UNRESOLVED" if "/" in s["text"] else "NOT_PRESENT"
            if c.get("explicitOrMarker")!=expected_or or c.get("slashMeaning")!=expected_slash or c.get("interpretationDecision") is not None:
                fail("UNVERIFIED_CRITERION_INTERPRETATION",reviewId=rid,criterionId=s["id"])
            if not isinstance(c.get("minimumEvidenceCandidate"),str) or not c["minimumEvidenceCandidate"].strip():
                fail("MINIMUM_EVIDENCE_CANDIDATE_MISSING",reviewId=rid)
        kinds={"CAPTURED_V47_MODEL_ANSWER_NOT_LEARNER","SYNTHETIC_EXPLICIT_RESPONSE","SYNTHETIC_BOUNDARY_RESPONSE"}
        if len(row["cases"])!=3 or {c["kind"] for c in row["cases"]}!=kinds:
            fail("CASE_COVERAGE_CHANGED",reviewId=rid)
        for case in row["cases"]:
            case_count+=1;cid=case["caseId"]
            if cid in case_ids:fail("DUPLICATE_CASE_ID",caseId=cid)
            case_ids.add(cid)
            if any(case.get(k) is not None for k in ["score","outcome","reviewer","decision"]):
                fail("UNVERIFIED_CASE_ADJUDICATION",caseId=cid)
            if case.get("actualLearnerResponse") is not False:
                fail("UNOBSERVED_LEARNER_RESPONSE_CLAIM",caseId=cid)
            if not isinstance(case.get("response"),str) or not case["response"].strip() or not case.get("expertQuestions"):
                fail("CASE_EVIDENCE_MISSING",caseId=cid)
            if case["kind"]=="CAPTURED_V47_MODEL_ANSWER_NOT_LEARNER" and case["response"]!=e["handbookText"]["answer"]:
                fail("V47_ANSWER_QUOTE_CHANGED",caseId=cid)
    return {"status":"PASS_UNADJUDICATED_PROBES_NOT_GRADING_APPROVAL" if not issues else "REVIEW_REQUIRED",
            "rows":len(p["rows"]),"criteria":criteria_count,"cases":case_count,"issues":issues,
            "actualLearnerResponses":0,"scoresWritten":0,"reviewer":None,"decision":None,
            "semanticEquivalenceApproved":False,"minimumEvidenceApproved":False,
            "publicationDecision":"HOLD","publishable":False,"inputWrites":0}
def main():
    try:result=check()
    except (OSError,ValueError,KeyError,TypeError) as exc:
        result={"status":"INVALID_INPUT","error":str(exc),"semanticEquivalenceApproved":False,"inputWrites":0}
    print(json.dumps(result,ensure_ascii=False,indent=2))
    return 0 if result["status"].startswith("PASS_") else (3 if result["status"]=="INVALID_INPUT" else 2)
if __name__=="__main__":sys.exit(main())
