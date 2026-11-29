# C16 집필·검토 인계

2026-10-24 / Asia/Seoul · Codex AI

기존 모듈 `editorial:20261024:scalar-db-function:1`와 편집 ID `editorial:lesson:951b19e1-aa15-51c3-8252-d6e05591d5be`를 보존했다. 기존 6문항·4카드·SQL 실습 1개를 재사용했으며 새 단원으로 중복 집계하지 않는다.

## 재사용과 고정

기존 DB 루틴 원고와 현재 통합 교재를 읽었다. 현재 통합 교재는 같은 Library ID에서 갱신됐으므로 선택한 원래 엔티티를 source.snapshot.json에 그대로 고정했다. 각 원본 엔티티의 의미 해시와 snapshot 포인터를 메타데이터에 기록해 숫자 위치나 변경 가능한 Library 링크만으로 신원을 판단하지 않도록 했다.

snapshot은 선택 엔티티의 추출 JSON이다. 원본 HTML·ZIP 바이트 복사본이나 원본 파일 해시 검증이 아니다. 원고·통합 교재 자체는 수정하지 않는다.

## SQL 상태

example.sql은 기존 원고 SQL의 마지막 개행만 추가한 파일이다. 공식 문서와 해당 구문·속성을 대조했으나 PostgreSQL parser·서버를 실행하지 않았다. PATH에서 psql·initdb·postgres·docker를 찾지 못했다. 실제 DB 접속·스키마 생성·CALL/SELECT·ROLLBACK은 모두 NOT_RUN이다.

공식 PostgreSQL 18 문서에서 정의·CALL·SQL 본문·출력 매개변수·함수 속성·트랜잭션 제약의 관련 절을 확인했다. 작은 예상값 계산은 DB 엔진의 실행 결과가 아니다. 성능·권한·동시성·멱등성 등 예제에 없는 보장은 만들지 않는다.

## 정의와 매핑

| 후보 | 판·모드 | PDF 물리 위치 | 유지 상태 |
| --- | --- | --- | --- |
| M16 | 2026 필기 | 4쪽 | PROPOSED / UNRESOLVED |
| M26 | 2027-2029 필기 | 4쪽 | PROPOSED / UNRESOLVED |
| M32 | 2026 실기 | 20쪽 | PROPOSED / UNRESOLVED |
| M38 | 2027-2029 실기 | 19쪽 | PROPOSED / UNRESOLVED |

고정 PR31 revision-3 bundle의 정의·포함/제외·locator와 버전 인식 검토 binding을 사용한다. 공식 PDF는 재취득·재해시·본문 대조하지 않았다. 전문가·canonical 승인도 미기록 상태다.

## 남은 확인

| 검토 | 대상 | 현재 |
| --- | --- | --- |
| 교육 | 버전·범위·예제·문항·부분 평가의 정확성 | 전문가 미지정 / HOLD |
| 실제 SQL | PostgreSQL 18의 독립 실습 환경에서 원문·출력·오류·세션·트랜잭션 결과 결속 | NOT_RUN / HOLD |
| 권리 | 자산별 주체·허가·허용 행위·지역·기간·검토자·증거 | UNKNOWN / HOLD |
| 정식 온톨로지 | 개념·관계·공식 매핑의 권한 있는 승인 | PROPOSED / UNRESOLVED / HOLD |
| 운영 공개 | 교육·권리·대상 이용자·서버 gate | publishable=false / HOLD |

SQL을 앱 migration이나 자동 실행에 연결하지 않았다. 실제 사람의 승인·권리 허가·학습자 성취를 만들어 기록하지 않는다. 배치 검증과 부모 관계는 [DB 루틴 배치 인계](../../../DB_ROUTINES_AUTHORING_REVIEW.md)를 따른다.


## draft-3 DB 루틴 보완 — 2026-10-25

기존 6문항·4카드·1실습·3목표와 루브릭을 보존하고 4문항·2카드·1실습·1목표를 추가했다. 현재 10문항·6카드·2실습·4목표다. 이전 본문·답안·검토 기록은 전체 원문을 보존했다.

기존 example.sql과 source.snapshot.json은 바이트 그대로 유지한다. 현재 선택 원고는 source.snapshot.v10.json에 별도 저장해 초기 출처 해시·포인터의 의미를 바꾸지 않았다. source.reconciliation.json은 보존·추가와 이전 파일 해시를 기록한다.

C08의 공유 SQL·관찰 계획·검증 범위를 C16이 참조한다. SQL·파서·DB·권한·오류·롤백·성능 실행은 NOT_RUN이며 결과 증거는 없다. 원고의 상속 실행 표기는 SQL 실행 근거로 채택하지 않았다. 전문가·권리·정식 온톨로지/매핑·공개 HOLD.
