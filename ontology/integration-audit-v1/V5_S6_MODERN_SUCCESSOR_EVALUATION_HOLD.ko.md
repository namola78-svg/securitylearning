# V5-S6 — 현재 소스에 대한 Seven/Six 독립 Successor-aware 통합 검증

2026-10-30 · Draft · **현대 소스 검증기 후보 / 실제 Windows·Docker 실행 전**

## 직접 이전 증거를 계승하지 않는다

- S3 PR #182의 **현대 소스**에서 기존 Seven 18개 중 2 ERROR, Six 21개 중 2 ERROR. 원인은 구 역사적 `content_integrity.py` Git Blob 강제.
- S4 PR #185의 PS26은 `1,179+1,080` manifest 항목의 원본/현재 V5·비-V5 소스 계보 분류 PASS. 두 manifest가 중복을 포함하므로 2,259개 고유 파일이라는 표현 금지.
- S5 PS27은 역사적 원본으로 별도 복원한 격리 fixture에서 기존 Seven 18/18, Six 21/21 PASS. **현재 소스에서는 기존 검증기 FAIL/HOLD 유지**.

## 신규 검증 경계

`scripts/verify_v5_s6_successor_integrations.py`는 원래 `validate(root)` 함수의 역사적 pin 검사 단계를 바꾸거나 건너뛰지 않는다. **새 별도 검증 함수**로 다음 순서를 독립 실행한다.

1. 정확한 부모 #185 및 커밋 계보 확인. 부모 기준 변경 파일 정확히 4개 신규 파일 한정, `content/` 원본 및 이전 V5-S3/S4 계약 불변.
2. `sourceHead170`의 9개 V5 포터빌리티 구현/테스트 Git Blob과 현행 후보의 동일성. S4에 기록된 별도 3개 비-V5 분기 변화의 이전 역사적 Blob 및 현재 Git Blob·도입 커밋 확인.
3. Seven 1,179 및 Six 1,080 각 manifest의 현재 파일을 `historical exact` / `V5 successor` / `separate branch lineage`로 분리. 예상 1169/7/3 및 1072/5/3과 다른 임의 경로·바이트·수량은 FAIL.
4. 양쪽 manifest에 포함된 현재 입력 전부의 SHA-256을 검사 전/후 읽어 바이트 무결성 확인.
5. 현재 Six와 Seven의 `model(root)`로 실제 제안 색인을 재계산하고, 기존 저장된 `index.json`과 **정확히 비교**. 스키마 문서를 이용해 JSON Schema 2020-12 검증, 외부 스키마 fetch 거부.
6. 기존 `README.ko.md`와 `render(expected)`를 **문자열 완전 일치**로 비교. 내장 로컬 Markdown 링크 경로를 `Checker.local`로 검증.
7. `rightsStatus=UNKNOWN`, `publicationDecision=HOLD`, `publishable=false`, `canonicalWrites=0`, `learnerEvidenceWrites=0`, `officialMappings=[]`, 사람 검토 없음 등 권한 경계 및 원래 범위 집계 확인.
8. 검사 종료 후 기존 Git tracked worktree clean 유지. 결과는 원본 소스 코드가 아닌 외부 경로에 JSON으로 저장.

## 범위와 구분

- 신규 계약 부정 회귀 **14개** + 현대 Six/Seven 직접 생성물 일치 회귀 **2개**. 이들은 구 `test_seven_package_companion_integration.py` 18개 / `test_six_package_sql_integration.py` 21개 검사를 **대체·삭제하거나 PASS로 승격하지 않는다**.
- 새 검증 게이트가 모두 통과하면 `PASS_SCOPED_V5_S6_MODERN_SUCCESSOR_INTEGRATION_LEGACY_HOLD`로 제한. 과거 fixture PASS는 별개로 기록한다.
- 현재 新 HEAD의 Windows, Docker 실행은 **NOT_RUN**. 미래 결과는 Python 버전, 이미지 ID, HEAD, exit, 저장 위치를 별도로 기록한다.
- 이 범위는 Seven/Six의 제안 편집 그래프·색인·문서·스키마·로컬 링크에 한정한다. 학습자 실제 성취, Canonical Authority, 온톨로지 공식 채택, 권리, 교육 효능, 외부 원천 실측, 운영 제품 통합, DB/배포/공개 승인은 검증하지 않는다.
- GitHub Actions 한도 초과로 재실행 금지. 원본 1179/1080 및 역사적 1179 핀 재고정, 기존 Validator 수정, 메인 병합, 배포 금지.
