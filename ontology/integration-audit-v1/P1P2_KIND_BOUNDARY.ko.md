# SecurityLearning P1/P2 kind·출처 경계 검증

PR #152의 415개 재사용 후보 중 P1 38개와 P2 12개를 검토하는 **비권위·읽기 전용** 도구입니다. 기준 입력은 PR #145 HEAD `5818411334ca541498dbd9f950df77df3c65cad7`입니다.

## 범위

- P1 38개: 원본 ContentBlock/block 14, Question/question 11, Flashcard/flashcard 7, LearningObjective/objective 4, PracticalExercise/practice 2를 각각 **종류 별칭 가설**로 분류합니다.
- 실제 `content/**/*.json`의 엔티티 ID·JSON Pointer·`kind`·sourceAssetId/sourceEntityId·locator·페이로드 SHA-256을 `p1p2-dossier.json` 기록과 대조합니다.
- `ontology/editorial-rdf-c02-v1/contract.json`의 Block·Question·Flashcard·Objective·Practice 클래스 명칭을 확인합니다. 온톨로지 클래스 대응은 원본 두 엔티티의 의미 동일성이나 Canonical 승인이 아닙니다.
- P2 12개: 정확히 같은 페이로드, 공유 sourceEntityId, 공유 sourceAssetId 및 locator 등을 조사 단서로 분류합니다. **모든 후보는 HOLD** 상태를 유지합니다.
- 원본이 변조되거나 입력 HEAD·분류 수가 불일치하면 fail-closed 처리합니다. P3 365개, 중첩 JSON/Markdown/DB 및 전체 저장소 권위 ID 고유성은 범위 밖입니다.

## 재현 (Windows PowerShell / Python 3.12)

이 PR의 별도 checkout에서 Python 표준 라이브러리만으로 실행합니다. 이미 존재하는 PR #145 격리 체크아웃과 실제 사용자 생성 dossier 파일을 그대로 읽고, 새 외부 결과 폴더에만 씁니다.

```powershell
$root='D:\SecurityLearning-Auto\runs\extended-ontology-audit-20261029-144246-066\isolated-pr145-lf'
$dossier='D:\SecurityLearning-Auto\runs\p1p2-source-evidence-20261029-160721-069\p1p2-dossier.json'
py -3.12 scripts/audit_p1p2_semantic_boundary.py --root $root --dossier $dossier --check-only
py -3.12 scripts/audit_p1p2_semantic_boundary.py --root $root --dossier $dossier --out 'D:\SecurityLearning-Auto\runs\p1p2-boundary-fresh'
py -3.12 -m unittest discover -s tests -p test_p1p2_semantic_boundary.py -v
```

`--out` 경로는 존재하지 않는 새 폴더여야 합니다. 결과물은 `p1p2-semantic-boundary.json` 및 `p1p2-semantic-boundary.ko.md`.

## 증거 경계

2026-10-29 16:07 KST **이전 도구**의 원본 대조는 `PASS_SCOPED_EVIDENCE_NOT_CANONICAL`이었습니다. 이는 이 PR의 새 Git 관리 코드 실제 Windows 실행이나 CI 통과를 뜻하지 않습니다. 신규 실행은 `NOT_RUN`으로 기록합니다.

전문가 승인은 비공개 개발의 선행조건이 아니지만, 실제로 받지 않은 승인·공식 근거·권리·Canonical Authority·공개 승인을 만들어내지 않습니다. 기존 PR, 학습 원고, source pin, 권리 기록 및 운영 데이터는 변경하지 않습니다.
