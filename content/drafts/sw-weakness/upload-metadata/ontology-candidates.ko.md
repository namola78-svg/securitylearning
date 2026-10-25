# TD07 개념·관계 후보

세 개념은 기존 편집 ID·정의를 재사용한다. 새 의미 개념 3건, canonical 또는 sameAs 승인으로 세지 않는다. 원형 NOT_REVIEWED, 새 패키지 연결 PROPOSED.

| 코드 | 개념 | 정의 |
| --- | --- | --- |
| C15 | 입력값 검증 (`editorial:concept:cce87c1e-fe69-58ce-bafc-5030f995eee7`) | 데이터를 사용하기 전에 형식·자료형 및 업무 의미의 조건을 확인하는 통제. |
| S-INPUT-SYNTAX | 입력 구문 검증 (`editorial:concept:23adb81c-ba65-5d0d-9427-984a1b1a0de9`) | 필드·형식·자료형 등 입력의 구문 조건을 확인하는 검증. |
| S-INPUT-BUSINESS | 입력 업무 규칙 검증 (`editorial:concept:a6f0fb5d-98af-530e-a37d-4b3f91d8b393`) | 구문을 통과한 입력이 정해진 업무 의미·범위·상호 조건에 맞는지 확인하는 검증. |

입력 구문(확장자·자료형)과 업무 범위(1~1048576 포함)를 구분한다. 메타데이터의 구문·범위 통과는 실제 파일 형식·안전성·주체 업로드 권한과 동등하지 않다. C15의 기존 CAP scopeNote를 TD07의 파일 검사 실행으로 바꾸지 않는다.

[전체 후보 관계](learning-package.json)는 contains / targetsObjective / usesConcept / usesEvidence / hasExplanation / citesPrimarySource로만 연결한다. 모든 끝점은 이 패키지 안에 존재한다. 공식 매핑 [], canonicalId/canonicalRelationId null, 전문가/권리/공개 HOLD. 구조·합성 PASS는 의미 검토·학습자 성취·수료 판정이 아니다.
