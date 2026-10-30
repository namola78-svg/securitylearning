"""Prepare/check a deterministic, unapproved human review handoff.

This is a read-only derivative of the editorial evidence. It never decides
semantic equivalence or modifies lessons, rights, mappings or review decisions.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

from content_integrity import Checker, ROOT, anchor_section, semantic_hash, strict_json

BASELINE_HEAD = "bee3cc45f494bf6a1060dd52cd865bc2c119f517"
PACKET_PATH = ROOT / "content/validation/review/objective-variants.json"
MARKDOWN_PATH = ROOT / "content/validation/review/OBJECTIVE_VARIANT_REVIEW_20261025.md"
WARNING = "PRESERVED_OBJECTIVE_VARIANT_REVIEW_HOLD"


def serialized_relative(path, root):
    """Stable POSIX paths in a persisted human-review handoff."""
    return path.relative_to(root).as_posix()


def normalized_warning_file(filename):
    """Convert the host separator used in Checker warning paths."""
    return filename.replace("\\", "/")


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build_packet(root=ROOT):
    root = Path(root).resolve()
    checker = Checker(root)
    validation = checker.run()
    if validation["status"] != "PASS":
        raise ValueError("editorial integrity must pass before preparing a review handoff")
    relevant_inputs = {}
    entries = []

    def record(path):
        relevant_inputs[serialized_relative(path, root)] = sha256(path)

    for warning in sorted(validation["warnings"], key=lambda w: (w["file"], w["at"])):
        if warning["code"] != WARNING:
            continue
        practice_relative = normalized_warning_file(warning["file"])
        practice_path = root / practice_relative
        module_path = practice_path.parent / "module.json"
        practice = checker.read(practice_path)
        module = checker.read(module_path)
        local = next(q for q in practice["questions"] if q["id"] == warning["at"])
        ref = local.get("currentSourceReference") or local["sourceReference"]
        snapshot_path, snapshot = checker.local(practice_path.parent, ref["snapshotFile"], practice_path)
        if snapshot_path is None:
            raise ValueError("review snapshot unavailable")
        source = next(e for e in snapshot["entities"] if e["id"] == local["sourceEntityId"])
        if source.get("kind") != "Question" or semantic_hash(source) != ref["entitySha256"]:
            raise ValueError("review question capture mismatch")
        reconcile_path, reconcile = checker.local(practice_path.parent,
            module["integratedSource"]["reconciliationFile"], module_path)
        variant = next(v for v in reconcile["preservedVariants"]
                       if v.get("repositoryId") == local["id"] and v.get("kind") == "question")
        if variant["sourceEntitySha256"] != semantic_hash(source):
            raise ValueError("legacy reconciliation no longer identifies this captured question")
        answer_path, answers = checker.local(practice_path.parent, local["answerRef"], practice_path)
        if answer_path is None:
            raise ValueError("review answer unavailable")
        entities = {e["id"]: e for e in snapshot["entities"]}
        objectives = {o["id"]: o for o in module["learningObjectives"]}
        used_source_ids = set(local["sourceObjectiveIds"]) | {objectives[x]["sourceEntityId"] for x in local["objectiveIds"]}
        objective_rows = []
        for alias, obj in objectives.items():
            if obj["sourceEntityId"] not in used_source_ids:
                continue
            captured = entities[obj["sourceEntityId"]]
            objective_rows.append({"repositoryId": alias, "sourceEntityId": obj["sourceEntityId"],
                                   "repositoryText": obj["text"], "capturedSourceText": captured["text"],
                                   "sourceEntitySha256": semantic_hash(captured)})
        local_text = {k: local[k] for k in ("prompt", "modelAnswer", "rationale")}
        source_text = {k: source[k] for k in ("prompt", "answer", "explanation")}
        field_map = {"prompt": "prompt", "modelAnswer": "answer", "rationale": "explanation"}
        current_ids = [objectives[x]["sourceEntityId"] for x in local["objectiveIds"]]
        candidate = module["conceptBinding"]["candidateId"]
        for path in (practice_path, module_path, snapshot_path, reconcile_path, answer_path):
            record(path)
        legacy_ref = local.get("sourceReference")
        if legacy_ref and "snapshotFile" in legacy_ref:
            prior_path, _ = checker.local(practice_path.parent, legacy_ref["snapshotFile"], practice_path)
            if prior_path:
                record(prior_path)
        entries.append({
            "reviewId": "OV-" + candidate + "-" + local["id"],
            "candidateId": candidate, "moduleId": module["moduleId"], "moduleRevision": module["revision"],
            "questionId": local["id"], "sourceEntityId": local["sourceEntityId"],
            "practiceFile": practice_relative, "moduleFile": serialized_relative(module_path, root),
            "answerRef": local["answerRef"], "answerSection": anchor_section(answers, local["id"].lower()),
            "repositoryQuestion": local_text, "capturedSourceQuestion": source_text,
            "fieldNameCorrespondence": field_map,
            "literalTextDifferenceFields": [k for k, v in field_map.items() if local_text[k] != source_text[v]],
            "repositoryRubric": local["rubric"],
            "repositoryObjectiveIds": local["objectiveIds"], "repositorySourceObjectiveIds": current_ids,
            "capturedObjectiveIds": local["sourceObjectiveIds"],
            "repositoryOnlyObjectiveSourceIds": sorted(set(current_ids) - set(local["sourceObjectiveIds"])),
            "sourceOnlyObjectiveIds": sorted(set(local["sourceObjectiveIds"]) - set(current_ids)),
            "objectives": objective_rows,
            "sourceReference": ref, "legacySourceReference": legacy_ref,
            "sourceEntitySha256": semantic_hash(source),
            "reconciliationFile": serialized_relative(reconcile_path, root),
            "reconciliationEntrySha256": semantic_hash(variant),
            "definitionContext": {k: module["conceptBinding"][k]
                                  for k in ("candidateId", "definitionRevision", "definitionKo", "commit", "path", "jsonPointer")},
            "mappingContext": [{k: m[k] for k in ("mappingCandidateId", "sourceId", "sourceVersion", "mappingStage", "matchKind")}
                               for m in module["mappingReferences"]],
            "reviewQuestions": [
                "현재 문항·정답·루브릭이 저장소에서 연결한 각 목표를 평가하는 근거가 충분한가?",
                "원천과 저장소의 목표·표현 차이를 유지할지 수정할지 판단하려면 어떤 추가 근거가 필요한가?"],
            "humanReview": {"reviewer": None, "decision": None, "rationale": None,
                            "evidenceReference": None, "reviewedAt": None},
            "reviewState": "REVIEW_HOLD", "rightsStatus": "UNKNOWN", "publicationDecision": "HOLD",
            "canonicalApproval": None, "publishable": False,
        })
    if checker.errors:
        raise ValueError("review evidence failed while collecting the handoff")
    return {"format": "securitylearning.editorial-objective-variant-review-handoff", "formatRevision": 1,
            "baselineContentHead": BASELINE_HEAD, "editorialOnly": True,
            "baselineHeadMeaning": "INITIAL_HANDOFF_ANCHOR_NOT_A_CLAIM_ABOUT_CURRENT_GIT_HEAD; freshness is checked by relevant input hashes",
            "generationMethod": "DETERMINISTIC_REPOSITORY_EVIDENCE_COMPARISON_NOT_EXPERT_JUDGMENT",
            "sourceFieldNameNote": "Repository modelAnswer/rationale correspond to captured answer/explanation; literal differences are not semantic findings",
            "reviewEntryCount": len(entries), "entries": entries,
            "relevantInputSha256": dict(sorted(relevant_inputs.items())),
            "expertReview": "HOLD", "rightsStatus": "UNKNOWN", "publicationDecision": "HOLD",
            "canonicalApproval": None, "publishable": False,
            "limits": ["No semantic equivalence, learning efficacy, exam scope, rights or human approval decision",
                       "No fresh Library/official PDF acquisition or example execution",
                       "Input or packet edits require renewed review; this generator never fills human decisions"]}


def safe_cell(text):
    return str(text).replace("|", "\\|").replace("\n", " ")


def render_markdown(packet):
    lines = ["# C02·C03 목표 연결 차이 — 사람 검토 인계", "",
             "최초 인계 기준 HEAD: `" + packet["baselineContentHead"] + "`. 현재 입력은 JSON 대장의 파일 해시로 확인한다. 아래는 저장된 근거의 기계 대조이며 사람 판정이 아니다.", "",
             "**" + str(packet["reviewEntryCount"]) + "건의 REVIEW HOLD를 유지한다. 판정·검토자·근거는 비어 있으며 원고·목표·권리·매핑을 바꾸지 않는다.**", "",
             "원천의 `answer`/`explanation`을 저장소의 `modelAnswer`/`rationale`과 나란히 제시한다. 문자열 차이는 의미 차이의 확정이 아니다.", "",
             "| 검토 ID | 저장소 목표 | 원천 목표의 저장소 별칭 | 문항 |", "| --- | --- | --- | --- |"]
    for row in packet["entries"]:
        aliases = {o["sourceEntityId"]: o["repositoryId"] for o in row["objectives"]}
        lines.append("| " + " | ".join(safe_cell(x) for x in [row["reviewId"], ", ".join(row["repositoryObjectiveIds"]),
            ", ".join(aliases[x] for x in row["capturedObjectiveIds"]), row["repositoryQuestion"]["prompt"]]) + " |")
    for row in packet["entries"]:
        lines += ["", "## " + row["reviewId"], "",
                  "문항: `" + row["practiceFile"] + "` / `" + row["questionId"] + "`. 정답: `" + row["answerRef"] + "`.", "",
                  "| 항목 | 저장소 원고 | 고정 출처 |", "| --- | --- | --- |"]
        for local, source in row["fieldNameCorrespondence"].items():
            lines.append("| " + " | ".join(safe_cell(x) for x in [local + " / " + source,
                row["repositoryQuestion"][local], row["capturedSourceQuestion"][source]]) + " |")
        lines += ["", "| 목표 별칭 | 저장소 목표 | 고정 출처 목표 |", "| --- | --- | --- |"]
        for obj in row["objectives"]:
            lines.append("| " + " | ".join(safe_cell(obj[k]) for k in ("repositoryId", "repositoryText", "capturedSourceText")) + " |")
        lines += ["", "편집 배점: " + str(row["repositoryRubric"]["maxPoints"]) + "점. 현재 루브릭:", ""]
        lines.extend("- " + safe_cell(c["text"]) + " (" + str(c["points"]) + "점)" for c in row["repositoryRubric"]["criteria"])
        ref = row["sourceReference"]
        lines += ["", "원천: `" + ref["snapshotFile"] + "` / `" + ref["jsonPointer"] + "`. 엔티티 SHA-256: `" + row["sourceEntitySha256"] + "`.",
                  "", "정의: `" + row["definitionContext"]["candidateId"] + "` / `" + row["definitionContext"]["definitionRevision"] + "`. 매핑은 PROPOSED/UNRESOLVED.",
                  "", "검토 질문:", ""]
        lines.extend("- " + question for question in row["reviewQuestions"])
        lines += ["", "사람 검토 — 검토자: 미작성 / 판정: 미작성 / 근거: 미작성 / 검토일: 미작성. **HOLD**."]
    lines += ["", "JSON 대장은 [objective-variants.json](objective-variants.json)에 있다. `python3 scripts/editorial_review_handoff.py --check`는 현재 근거·JSON·이 문서의 일치를 검사한다.",
              "", "검토 입력은 별도의 실제 사람 판단·근거가 필요하다. 이 생성 대장에 임의로 승인 값을 넣어도 원고/권리/온톨로지 승인으로 처리하지 않으며 현재 자동 검사는 이를 거부한다.",
              "", "운영 공개·앱/API/DB 연결·학습 evidence 쓰기 없음. UNKNOWN/HOLD·publishable=false 유지.", ""]
    return "\n".join(lines)


def check_packet(root=ROOT, packet_path=PACKET_PATH, markdown_path=MARKDOWN_PATH):
    expected = build_packet(root)
    actual = strict_json(Path(packet_path))
    errors = []
    if actual != expected:
        errors.append("REVIEW_PACKET_CONTENT_OR_INPUT_MISMATCH")
    if Path(markdown_path).read_text(encoding="utf-8") != render_markdown(expected):
        errors.append("REVIEW_MARKDOWN_MISMATCH")
    inputs = dict(expected["relevantInputSha256"])
    for path in (Path(packet_path), Path(markdown_path)):
        resolved = path.resolve()
        key = str(resolved.relative_to(Path(root).resolve())) if resolved.is_relative_to(Path(root).resolve()) else str(resolved)
        inputs[key] = sha256(path)
    return {"status": "FAIL" if errors else "PASS", "reviewEntries": len(expected["entries"]),
            "inputSha256": {str(Path(name)): value for name, value in inputs.items()},
            "errors": errors, "humanDecisionsRecorded": 0, "expertReview": "HOLD",
            "rightsStatus": "UNKNOWN", "publishable": False, "remoteCI": "NOT_ASSESSED"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--packet", type=Path, default=PACKET_PATH)
    parser.add_argument("--markdown", type=Path, default=MARKDOWN_PATH)
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--render-markdown", action="store_true")
    args = parser.parse_args()
    try:
        if args.check:
            result = check_packet(args.root, args.packet, args.markdown)
            print(json.dumps(result, ensure_ascii=False, indent=2))
            return 0 if result["status"] == "PASS" else 1
        packet = build_packet(args.root)
        print(render_markdown(packet) if args.render_markdown else json.dumps(packet, ensure_ascii=False, indent=2))
        return 0
    except (OSError, ValueError, KeyError, IndexError, TypeError) as exc:
        print(json.dumps({"status": "FAIL", "errors": ["REVIEW_HANDOFF_INPUT_INVALID"],
                          "errorType": type(exc).__name__, "publishable": False}, ensure_ascii=False))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
