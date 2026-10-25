# C07 연속 삭제·위치 보충 원고 — 로컬 검증 근거

2026-10-25 KST. #106의 검증기·schema/catalog/lock·workflow와 기존573회귀를 재사용한다. 테스트7파일은 현재 자산 수847→848 기대값만 갱신했다. 세 표10단계는2+2+6행의 집필한 기대 추적이며 실행 관찰 수에 더하지 않는다. 마지막 W6은 종료 검사이지 get 호출이 아니다.

- `gates.json`, `full-schema.json`, `integrity.json`: 현재 입력의 필수5개·정식71문서·원시 편집 검사 결과.
- `batch-0.json`–`batch-3.json`: 선택/완료 ID·fail/error/skip·종료 코드.
- `batch-0.log`–`batch-3.log`: 프로세스 종료 후 저장한 전체 로그.
- `verification-summary.json`: 네 묶음의 ID 집합·개별 PASS·종료 요약 대조.
- `preservation.json`: 기존 필드/파일/테스트 보존·로컬 링크·수작업 추적 대조.
- `run_definition_regressions.py`, `run_integration_batch.py`: 앞선 검토에서 재사용한 실행·로그 보존 도구.

예제/실제 반복자·제품/브라우저·DB·학습자 답안은 실행/관찰하지 않았다. 검사 통과는 교육 정확성·권리·정식 온톨로지/공식 매핑·공개 승인이 아니다. UNKNOWN/HOLD·publishable=false를 유지한다. 원격 결과는 제출 HEAD의 PR 본문에서 별도 기록한다.
