# 고정 교재47판 JOIN 읽기 재사용 검토

정보처리산업기사의 테이블·키 → SELECT 다음에 읽을 **편집 보충 자료 제안**이다. 기존 [본문·문항·해설](reader.ko.md)을 재사용한다. 신규 집필 문항은 0개다. 기존 5개 과정 패키지와 SELECT 보충 단원의 집계는 바꾸지 않는다.

[읽기 순서 V2](../../../INFO_PROCESS_INDUSTRIAL_READING_PATH_20261025_V2.md) · [고정 원문 선택값](source-values.json) · [원문 HTML 구간](source.fragment.html) · [편집 참조 투영](reference-projection.json)

## 원형과 관계

통합 교재 `SecurityLearning-Integrated-Handbook-24-Lessons-20261024.html`의 Library 파일 `libfile_338e64b2139c8191918a1ccc58525ba9`, 고정 버전47을 사용했다. 최신 Library 버전이라는 주장은 하지 않는다. 전체 원문 SHA-256, 원문 JSON Pointer, 선택값별 SHA-256은 [manifest](manifest.json)와 source-values에 기록했다. 원문 전체는 이 PR에 복제하지 않았다. 선택값 해시는 재추출의 일관성 확인이며 외부 서명이나 권리 승인이 아니다.

기존 읽기 1개, 문항 6개, SQL 사례 6개, 목표 2개, 개념 6개와 내포 과제 1개의 **원래 편집 ID 22개**를 보존했다. 목표·개념 레코드를 포함한 원문 선택값은 9개다. 문항에 이미 선언된 목표·개념·SQL 참조 33개만 `PROPOSED` 투영으로 나타냈다. 새 정규 엔티티·정규 관계·학습자 증거 쓰기는 0이다. 원문의 `NOT_REVIEWED`, `UNKNOWN`, `HOLD`, `canonicalId=null`을 바꾸지 않았다. 내포 과제의 `NOT_OBSERVED`는 완료 기록이 아니다.

읽기의 sourceUnitId는 SQL 테이블·키 단원이고, **문항 6개의 sourceUnitId는 C10 단원**이다. 6건 모두 `HOLD_PRESERVE_ORIGINAL_NO_OWNERSHIP_INFERENCE`로 남겼다. 서로 같다고 고치거나 이 과정 소유 문항으로 옮기지 않았다. 공통 개념 후보와 과정별 학습 맥락은 별개다. 정보처리기사 출제범위를 정보처리산업기사에 적용하지 않았으며 공식 기준 버전과 항목은 미확정, 공식 매핑은 비어 있다.

## 이번 실행의 범위

원문이 지칭한 `sql-join-fixtures.json`과 `sql-join-example-validation.json`의 원본 바이트는 확보하지 못했다. 검색에서 찾지 못한 사실은 원고 부재를 뜻하지 않는다. 원문이 선언한 해시는 보존하되 과거 PASS를 이번 실행의 증거로 쓰지 않는다.

[표시 SQL·결과](display-cases.json)와 [입력표 재구성](reconstructed-inputs.json)은 고정 HTML에서 추출했다. **표시 SQL 6개의 SHA-256은 각각 원문 선언 querySha256과 일치하지 않는다.** 공백·내보내기 등 원인은 확인하지 않았다. 원본 fixture 또는 SQL의 바이트 동일성은 검증하지 않았다.

별도 [재구성 스키마](reconstructed-schema.sql)와 [검증기](verify_reconstructed.py)는 메모리 SQLite에 과정 3행·신청 4행을 넣고 표시 SQL 6개를 실행한다. 각 열 이름·정렬된 반환 행을 HTML 표시 결과와 비교하고, 원본 표 불변·query_only·읽기 전용 authorizer를 검사한다. 이는 **표시 자료 재구성의 현재 검증**이며 원본 fixture의 정확한 재실행, 공식 출제범위, 전문가·권리 승인 또는 학습자 성취 검증이 아니다.

- [현재 재구성 실행 영수증](execution.receipt.json)
- [스키마·원형·관계·링크 검증](validation.json)
- [새 단위 회귀 기록](../../../validation/evidence/join-reuse/new-unit-tests.txt)
- [보존한 회귀 기록](../../../validation/evidence/join-reuse/preserved-unit-tests.txt)
- [기존 필수 게이트](../../../validation/evidence/join-reuse/combined-gates.json)
- [기존 스키마 후속 검사](../../../validation/evidence/join-reuse/schema-followup.json)
- [기존 SELECT 검사](../../../validation/evidence/join-reuse/select-reading.json)

로컬 검사 결과와 GitHub CI 실행 여부는 구분한다. CI 미실행은 PASS로 기록하지 않는다. CI 상태는 Draft PR 본문에서 해당 head 기준으로 확인한다.

전문가 승인 HOLD · 권리 승인 HOLD(`rightsStatus=UNKNOWN`) · 공식 매핑 HOLD · 공개 HOLD(`publishable=false`). 배포·병합·운영 DB 변경은 없다.
