# C04 항목 식별·위치 추적 보충 원고 — 로컬 검증 근거

2026-10-25 KST. 부모 #102의 코드·schema·catalog·lock·workflow를 그대로 사용한다. 새 코드/회귀를 추가하지 않고 기존573개를 네 묶음으로 실행한다. 테스트7파일의 현재 자산 수 기대값만 844→845로 갱신했다.

- `gates.json`: 현재 입력의 필수5개 결과. 정식 엔진71문서와 입력 안정성을 포함한다.
- `batch-0.json`–`batch-3.json`: 선택·완료 ID, 성공/실패/skip, 자식 프로세스 종료 코드.
- `batch-0.log`–`batch-3.log`: 프로세스 종료 후 저장한 전체 로그.
- `verification-summary.json`: 네 묶음의 ID 집합·로그·종료 요약 대조.
- `preservation.json`: 기존 원고/필드/권리/테스트 변경 범위·새 원고 링크·수작업 추적 검토.
- `run_definition_regressions.py`, `run_integration_batch.py`: 앞선 검토에서 재사용한 실행/로그 보존 도구.

예제 코드·실제 접수/제품/브라우저·DB·학습자 답안은 실행/관찰하지 않았다. 원고15행은 집필한 기대 추적이며573회귀의 실행 관찰 수에 더하지 않는다. 테스트 통과는 교육 정확성·권리·정식 온톨로지/매핑·공개 승인이 아니다. UNKNOWN/HOLD·publishable=false 유지. 원격 CI 결과는 제출 HEAD의 PR 본문에서 별도 기록한다.
