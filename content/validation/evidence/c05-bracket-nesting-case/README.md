# C05 괄호 중첩 보충 원고 — 로컬 검증 근거

2026-10-25 KST. #103의 검증기·schema/catalog/lock·workflow와 기존573회귀를 재사용한다. 테스트7파일은 현재 자산 수845→846 기대값만 갱신했다. 새 원고15행은 기호13행·끝 검사2행의 수작업 기대 추적이며 실행 관찰 수에 더하지 않는다.

- `gates.json`, `full-schema.json`, `integrity.json`: 현재 입력의 필수5개·정식71문서·원시 편집 검사 결과.
- `batch-0.json`–`batch-3.json`: 선택/완료 ID·fail/error/skip·종료 코드.
- `batch-0.log`–`batch-3.log`: 프로세스 종료 뒤 저장한 전체 로그.
- `verification-summary.json`: 네 묶음의 ID 집합·개별 PASS·종료 요약 대조.
- `preservation.json`: 기존 필드/파일/테스트 보존·로컬 링크·종이 추적의 수작업 검토.
- `run_definition_regressions.py`, `run_integration_batch.py`: 앞선 검토에서 재사용한 실행·로그 보존 도구.

예제/제품/브라우저·실제 파서·DB·학습자 답안은 실행/관찰하지 않았다. 검사 통과는 교육 정확성·권리·정식 온톨로지/공식 매핑·공개 승인이 아니다. UNKNOWN/HOLD·publishable=false를 유지한다. 원격 결과는 제출 HEAD의 PR 본문에서 별도 기록한다.
