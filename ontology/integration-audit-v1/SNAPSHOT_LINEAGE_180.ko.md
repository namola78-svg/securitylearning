# 정보처리기사 스냅샷 버전 계보·신규 엔티티 180건 감사

- 입력: SecurityLearning PR #145 고정 HEAD `5818411334ca541498dbd9f950df77df3c65cad7`.
- 범위: `content/drafts/info-process-engineer`의 C02, C03, C08, C09-A, C09-B, C10, C11, C12, C13, C14, C15, C16 스냅샷 `source.snapshot.json` ↔ `source.snapshot.vN.json`, 총 12쌍 24개 파일.
- 검사기: `scripts/audit_info_process_snapshot_lineage.py`, 합성 부정 회귀: `tests/test_info_process_snapshot_lineage.py`.

## 기존 GitHub 원본 대조 결과와 신규 코드의 실행 결과를 구분

2026-10-29 고정 GitHub HEAD의 24개 JSON을 대조한 결과 기존 382개의 엔티티 ID가 제거되지 않고, 버전 스냅샷의 562개 엔티티에 180개가 추가됐으며 공유 엔티티의 변경은 각 쌍의 첫 lesson 1개에 한정됐다. lesson ID 및 원본 provenance는 유지됐으나 하위 ID 목록·`scopeLimit` 등이 바뀌어 **파일 전체 바이트 동일성·의미 동일성의 증거가 아니다**.

신규 180개 출처 표현 분류:
- **179개**: `ORIGINAL_EDITORIAL_EXPANSION`, `parentLibraryFileId`, 선언된 `parentBundleSha256` 및 `expansionKey`를 포함하는 확장.
- **1개**: C03 `editorial:objective:6085299c-5ff2-5dd2-9673-54732001031c`는 확장 누락이 아니라 **별도 Library HTML 출처** `SecurityLearning-Remaining-Concept-Lessons-and-Index-20261024.html`의 `/lessons/1/objectives/2`를 가리키는 직접 provenance.
- 180개 모두 `reviewState=NOT_REVIEWED`, `rightsStatus=UNKNOWN`, `publicationDecision=HOLD`, `canonicalId=null`.

| 단원 | 버전 | 기존 | 이후 | 추가 |
|---|---:|---:|---:|---:|
| C14 | v13 | 38 | 43 | 5 |
| C13 | v13 | 23 | 41 | 18 |
| C09-A | v11 | 23 | 38 | 15 |
| C09-B | v11 | 25 | 42 | 17 |
| C12 | v13 | 26 | 42 | 16 |
| C03 | v15 | 41 | 56 | 15 |
| C15 | v13 | 43 | 48 | 5 |
| C16 | v10 | 27 | 48 | 21 |
| C11 | v12 | 44 | 49 | 5 |
| C08 | v10 | 26 | 48 | 22 |
| C02 | v15 | 38 | 42 | 4 |
| C10 | v12 | 28 | 65 | 37 |
| **합계** | | **382** | **562** | **180** |

## 초기 스냅샷 revision 필드 호환성 (2026-10-29)

PR #145 고정 원본 24개를 실제 대조한 결과, C08(v1), C09-A(v2), C09-B(v2), C16(v1)의 **기존** `source` 메타데이터에는 `contentRevision`이 없고, 나머지 8개 단원의 기존 스냅샷과 모든 후속 버전에는 존재한다. 이 네 가지 정확한 초기 입력만 누락을 허용하며 결과에서는 `contentRevisions[0]=null`과 `originalContentRevisionPresent=false`로 기록한다. 후속 스냅샷의 revision 누락, 다른 이전 스냅샷의 누락, 네 초기 입력에 대한 임의 필드 삽입은 fail-closed 차단한다. 필드가 없음을 계보 자체의 실패나 허위 값을 삽입할 근거로 취급하지 않는다.

신규 Git 관리 회귀 테스트는 15개에서 **19개**로 확장됐다. GitHub에 등록된 코드는 실제 Windows 원본 데이터 검증 전까지 `NOT_RUN`이며, 이전 15/15 성공 이력만으로 19/19 PASS를 주장하지 않는다.

## 재현 절차 — Windows PowerShell / Python 3.12

PR #145 정확한 HEAD의 별도 LF checkout에서 실행하고, 새 검사기는 이 감사 PR의 checkout에서 실행한다.

```powershell
$source = 'D:\SecurityLearning-Auto\runs\extended-ontology-audit-20261029-144246-066\isolated-pr145-lf'
$python = 'C:\Users\user\AppData\Local\Programs\Python\Python312\python.exe'
# 실행 위치는 이 감사 PR의 checkout
& $python -m unittest discover -s tests -p test_info_process_snapshot_lineage.py -v
& $python scripts/audit_info_process_snapshot_lineage.py --root $source --check-only
& $python scripts/audit_info_process_snapshot_lineage.py --root $source --out 'D:\SecurityLearning-Auto\runs\snapshot-lineage-audit-new'
```

`--out`은 존재하지 않는 새 외부 폴더다. 결과 `snapshot-lineage-evidence.json`과 `summary.json`을 저장한다. Git 추적된 24개 파일의 Git blob 대조, 스냅샷 전체 `entitiesSha256` 재계산, 버전 순서, 기존 엔티티 보존, 변경 가능한 lesson 필드, 신규 엔티티 provenance 및 권리 HOLD를 fail-closed 검사한다. 중복되는 추가 ID는 목록으로 보고하지만 자동 동일성 승인하지 않는다.

## 경계

스냅샷은 원래 HTML 파일 바이트의 복사가 아니라 Library 전체 텍스트 읽기에서 추출한 의미적 JSON이다. 이 검증으로 Git 저장 스냅샷 JSON의 무결성은 확인할 수 있지만, 외부 Library 원본이나 부모 bundle의 실제 바이트가 **별도로 제공·조회된 것은 아니다**. `readTextSha256`·`parentBundleSha256`은 선언된 출처 근거이며 외부 원본과 직접 대조된 SHA라고 주장하지 않는다. 권리·라이선스, 공식 기준, Canonical Authority, 학습자 Evidence, 운영 공개는 HOLD. 외부 전문가 승인은 비공개 개발의 필수 선행조건이 아니다. PR 병합, 원본 삭제, 자동 최신 버전 선택, DB 쓰기·배포는 수행하지 않는다.

신규 Git 관리 검사기의 **실제 PR HEAD에서 원본 24개를 실행한 결과는 실행 전까지 NOT_RUN**으로 구분한다. 합성 회귀 통과와 원격 GitHub Actions 성공을 혼동하지 않는다.
