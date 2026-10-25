# 세 읽기 자료의 개념 연결 검토

[양쪽 정의·근거·경계 검토표](handoff.ko.md)는 테이블·키, 단일 표 SELECT, 기존 교재 JOIN 읽기를 연결한다. 신규 문제를 늘리는 대신 이미 있는 설명과 활동의 공통점·차이를 읽을 수 있게 했다. 학습자용 연결 안내는 [읽기 순서 V3](../../INFO_PROCESS_INDUSTRIAL_READING_PATH_20261025_V3.md)에 있다.

이 검토의 **13개 개념과 1개 목표는 모두 기존 편집 ID**다. 각 원래 값·정의·원문 경로/JSON Pointer·Git blob SHA·선택값 SHA-256을 보존했다. 비교 후보10건의 ID는 검토 기록용이며 정식 온톨로지 관계 ID가 아니다. 기존 검토29+4건이나 과정 패키지/보충 엔티티·관계 집계에 합치지 않는다.

| 분류 | 건수 | 용도 |
| --- | --- | --- |
| SHARED_CORE_CANDIDATE | 2 | 행·열, 제약의 책임이라는 좁은 공통 기초를 검토 |
| NARROWER_APPLICATION_CANDIDATE | 1 | 일반 식별 규칙과 장비·회차 사례의 적용 비교 |
| DIFFERENT_COURSE_CONTEXT | 1 | SQL 표 입문과 기존 C10 수학적 관계 문맥 구분 |
| DISTINCTION_REQUIRED | 5 | 유일성/정렬, 출력 열/중복 제거, 제약/NULL 식, 단일 표 조건/외부 결합, 집계/처리 행 수 구분 |
| CROSS_CUTTING_EVIDENCE_CANDIDATE | 1 | 관찰 범위를 나누는 목표에 기존 검증 범위 개념을 지원 후보로 연결 |

후보 분류는 편집 제안이다. 프로그램 배정이 있는 원문은 `EDITORIAL_AUDIENCE_ONLY` 상태 그대로 두고, 교재 원형의 과정 배정이 없는 개념에는 새 소속을 추론하지 않았다. R10은 목표→개념이므로 개념 동일성 후보로 세지 않는다.

## 원형을 고치지 않고 남긴 사항

- R09에서 기존 SJQ04가 S-DB-ROWCOUNT를 참조한다는 원형을 별도 포인터로 보존한다. COUNT 집계와 명령의 처리/영향 행 수를 한 용어로 자동 병합하지 않는다. 연결 범위의 적합성은 전문가 검토 HOLD이며 기존 문항·정답·해설·참조를 수정하지 않았다.
- JOIN 읽기와 6문항 사이의 단원 ID 차이6건을 보존한다. 소속을 임의로 고치거나 새 과정 소유로 전환하지 않는다.
- 원본 JOIN fixture/과거 실행 파일의 바이트는 미확보다. 표시 SQL의 SHA는 원문 선언값과0/6일치한다. 이전의 표시 자료 재구성6질의 PASS는 과거 원본 파일의 정확한 재실행이 아니다. 이번 검토의 **새 SQL 사례는0개**다. 보존 회귀에서 기존 예제를 재실행해도 새 사례로 세지 않는다.
- 정보처리산업기사 공식 기준 판·세부 항목은 미확정이다. 정보처리기사의 공식 매핑·배점·선수 관계·난도를 가져오지 않는다.

## 구조 검사의 범위

[concept-review.json](concept-review.json)과 [inputs.json](inputs.json)을 [별도 제안 스키마](review.schema.json)로 검사한다. 기존 hash lock의 Draft202012Validator를 사용하고 외부 schema retrieval을 차단한다. 고정 입력9파일의 두 해시, 원형14값의 전체 일치, 편집 ID의 유일성·참조 대상·종류, 후보10건의 구분 유지, 기존 COUNT 참조 포인터, 원형 HOLD, 검토표 재생성 및 실제 본문 앵커를 대조한다.

검사기가 확인하는 것은 원형·구조·사전에 명시한 구분의 유지다. 이 검사로 개념 의미의 동일성·계층·교육 효과·공식 범위·전문가/권리 승인을 판정하지 않는다. 검토자가 직접 양쪽 정의와 근거를 읽어야 하며 아직 검토자/판정은 null이다.

- [현재 구조 검사](validation.json)
- [새 회귀 기록](../../validation/evidence/three-reading-concepts/new-unit-tests.txt)
- [보존 회귀 기록](../../validation/evidence/three-reading-concepts/preserved-unit-tests.txt)
- [기존 필수 게이트](../../validation/evidence/three-reading-concepts/combined-gates.json)
- [이전 JOIN 재사용 검사](../../validation/evidence/three-reading-concepts/join-reuse.json)
- [검증 요약](../../validation/evidence/three-reading-concepts/validation-summary.json)

재현:
```bash
python scripts/three_reading_concept_review.py
python -m unittest discover -s tests -p 'test_three_reading_concept_review.py' -v
```

PR #122의 고정 HEAD `f597607cddb3abc1a26780e09ae7664efb99e9d6`를 기반으로 새 파일만 추가한다. 원래 본문·문항·배점·검증기·스키마·workflow·이전 기록을 고치지 않는다. 새 프로필은 편집 검토용이며 기존 runtime DTO·정규 온톨로지 schema의 변경이 아니다. 원격 CI는 로컬 검사와 분리해 Draft PR 본문에 해당 head 기준으로 기록한다.

새 비교 설명은 편집 작성물이며 기출·기관 양식이 아니다. 독자 작성과 원문 추적은 권리 승인이 아니다. 관계 PROPOSED·canonicalRelationId=null·semanticEquivalenceApproved=false·검토자/판정=null·공식 매핑/전문가/권리 승인/공개 HOLD·rightsStatus=UNKNOWN·publishable=false·canonical/학습 evidence 쓰기0.
