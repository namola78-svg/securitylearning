# SJQ04 COUNT 계수 대상과 처리 행 수의 경계 검토

2026-10-26 Asia/Seoul · 독립 편집 검토 후보 · 전문가/공식 매핑/권리 승인/공개 HOLD

## 판단 범위

수치 관찰과 개념 참조 적합성을 별도로 검토한다. 현재 표시 자료 재구성에서 C2·C3의 1·0·0은 일치한다. 이를 질문·답·개념 연결의 정답 승인, 의미 동등성 또는 학습 성취로 승격하지 않는다.

선택한 기존 정의는 NULL 문맥과 근거 범위를 일부 지원한다. 세 정의에는 COUNT(*)와 COUNT(식)의 계수 규칙이 직접 명시되지 않았다. 이 분석은 저장소 전체에 COUNT 개념이 없다는 조사 결과가 아니다.

## 보존한 원문

문항 ID: `editorial:sql-join-question:b4894379-6274-504b-8abb-a75304d1d712`

원형 포인터: `/records/0/value/questions/3` · [기존 source-values](../../reused/handbook-v47/sql-join/source-values.json)

### 질문

J05의 C2·C3에서 join_rows=1인데 active_enrollments=0이다. 각 COUNT가 무엇을 세는지 설명하고, 실제 활성 수강이 1개 있다는 보고를 교정하라.

### 답안

C2와 C3의 값은 각각 COUNT(*)=1, COUNT(e.id)=0, COUNT(e.reviewer)=0이다. COUNT(*)는 NULL 확장 결과 행도 센다. COUNT(e.id)는 NULL을 세지 않으며 이 데이터의 수강 ID는 원본에서 NOT NULL이므로 0은 활성 수강 매칭이 없다는 뜻이다.

### 해설

오른쪽의 존재를 셀 때에는 원본에서 NULL이 허용되지 않는 매칭 식별자를 선택했는지 확인한다. NULL 허용 열을 세어 0이 나왔다고 매칭 자체가 없다고 일반화하면 J05의 C1처럼 다른 의미를 놓칠 수 있다.

### 원래 채점 기준

- C2·C3의 1·0·0을 정확히 적는다.
- 보존 행 수와 실제 오른쪽 매칭 수를 구분한다.
- e.id의 NOT NULL 전제를 명시한다.

원래 conceptIds 순서:

- `editorial:concept:412b473b-05fc-53b9-9fea-1f3b6f0591c6`
- `editorial:concept:64507dd9-4352-51e5-9008-df07265efd0b`
- `editorial:concept:6ce5ba0e-9cbe-513f-a4ae-2ad40e13f4e2`

원래 objectiveIds:

- `editorial:objective:4c10da3a-015e-563d-bb65-41d3b425f547`

원래 sourceUnitId: `editorial:lesson:eaa41636-88b5-519e-aee5-dcd74d6a268f`

## 네 가지 수량

| 수량 | J05 문맥에서의 값과 의미 |
| --- | --- |
| 그룹별 COUNT 값 | C1=2·2·1, C2=1·0·0, C3=1·0·0. COUNT(*)는 그룹의 입력 행, COUNT(식)은 식 값이 비NULL인 발생을 센다. |
| 집계 전 JOIN 결과 | 같은 FROM·ON의 입력은 4행이다. C1 매칭 2행, C2·C3의 NULL 확장 보존 행 각 1행. |
| GROUP BY 후 SELECT 반환 | 과정 그룹을 나타내는 3행이다. COUNT(*) 합계 4와 구별한다. |
| 명령 처리·영향 행 수 | 명령 태그·진단/API의 별도 값이다. DB·명령·API 계약을 먼저 지정해야 한다. J05가 조회한 세 집계값과 자동 동일시하지 않는다. |

SQLite changes()는 직전 INSERT/UPDATE/DELETE의 값을 보고하며 SELECT가 갱신하지 않는다. 이번 준비 데이터에서는 직전 INSERT의 1이 SELECT 뒤에도 1로 남았다. PostgreSQL 18 UPDATE 태그는 값이 달라지지 않은 매칭 행도 포함할 수 있다. PostgreSQL 서버 실행은 NOT_RUN이다.

계수 규칙은 [SQLite COUNT](https://www.sqlite.org/lang_aggfunc.html#count), NULL 확장과 그룹 결과는 [SQLite SELECT](https://www.sqlite.org/lang_select.html), 명령 카운터는 [SQLite changes](https://www.sqlite.org/c3ref/changes.html), UPDATE 태그는 [PostgreSQL 18](https://www.postgresql.org/docs/18/sql-update.html#SQL-UPDATE-OUTPUTS)을 확인했다. 기술 의미 확인은 재사용 권리·공식 출제범위 승인이 아니다.

## 개념 원형과 지원 범위

### S-DB-ROWCOUNT

`editorial:concept:412b473b-05fc-53b9-9fea-1f3b6f0591c6`

원래 정의: SQL 명령이 처리한 행의 수를 값이 달라진 개수·업무 성공·인가 완료와 구분해 읽는 개념.

편집 분석: 처리 행 수를 값의 실제 변경·업무 성공·인가와 구분하는 대비 문맥은 지원한다. COUNT 계수·NULL 확장을 직접 정의하지 않는다.

### S-NULL-COMPARISON

`editorial:concept:64507dd9-4352-51e5-9008-df07265efd0b`

원래 정의: 일반 비교의 미확정 결과와 NULL 검사·중복 제거의 문맥을 구분하는 학습 개념.

편집 분석: NULL 문맥을 나누는 부분 지원은 가능하다. 일반 비교·NULL 검사·DISTINCT의 정의를 집계 NULL 제외 전체로 자동 확대하지 않는다.

### S-EVIDENCE-SCOPE

`editorial:concept:6ce5ba0e-9cbe-513f-a4ae-2ad40e13f4e2`

원래 정의: 실행·관찰·계획의 상태와 적용 환경을 구분해 확인한 주장과 미검증 주장을 나누는 개념.

편집 분석: 실행·관찰·미검증 주장의 경계를 지원한다. COUNT의 산술 규칙이나 실제 오른쪽 매칭 수를 직접 정의하지 않는다.

### 연결 목표

`editorial:objective:4c10da3a-015e-563d-bb65-41d3b425f547`

일반 비교·IS NULL·WHERE·DISTINCT의 NULL 처리 문맥을 구분하고 표본 유일성을 키 제약으로 단정하지 않는다.

현재 목표는 일반 비교·IS NULL·WHERE·DISTINCT 문맥을 말하며 COUNT·GROUP BY를 명시하지 않는다. 단원 문맥 지원과 집계 능력의 독립 평가를 나누어 검토한다. 기존 목표를 교체하지 않는다.

## 질문·답·기준의 대응

- 질문은 각 COUNT의 계수 대상을 요구한다. 세 규칙 모두를 명시적으로 채점할지는 전문가가 판단한다.
- 답안은 1·0·0, NULL 확장, e.id NOT NULL을 설명한다. COUNT(e.reviewer)의 규칙을 더 명시할 필요가 있는지는 미판정이다.
- 해설은 nullable 열의 0을 매칭 부재로 일반화하지 않도록 C1을 반례로 든다.
- 기존 기준은 수치·보존/매칭·NOT NULL에 집중한다. reviewer 집계·최종 반환 행 수를 보충 채점할지는 미판정이며 소급 적용하지 않는다.

## 미적용 후보 A/B

| 안 | 충분할 수 있는 조건 | 남는 검토 |
| --- | --- |
| A: 기존 개념+주석 | 본문을 함께 읽는 입문 활동이며 참조를 문맥 안내로 사용하는 경우 | 직접 COUNT 숙달 태그로 쓰려면 정의의 직접 지원 부족과 관계 역할을 검토 |
| B: 전용 편집 개념 | 개념별 검색·진단·목표 추적에 직접 COUNT 규칙이 필요한 경우 | 새 정의·목표의 필요성·경계·중복을 전문가가 판단 |

더 좁은 편집 개념은 문항의 수업 초점이 좁다는 뜻이다. 측정 대상이 다른 S-DB-ROWCOUNT의 승인 하위 개념이라는 뜻이 아니다. sameAs/exactMatch/broader/narrower 관계를 만들지 않는다. COUNT 규칙과 JOIN NULL 확장을 하나의 응용 개념으로 다룰지 분리할지도 미판정이다.

### B의 정의 후보

`proposal:sjq04:count-aggregate` · 임시 검토 키, 정규 개념 ID 아님

지정된 집계 그룹에서 COUNT(*)가 입력 행의 수를, COUNT(식)이 그 식의 값이 NULL이 아닌 행의 수를 반환함을 구분하는 편집 학습 개념.

- LEFT JOIN이 만든 NULL 확장 행도 COUNT(*)의 그룹 입력 행이다.
- COUNT(e.id)를 매칭 수로 읽으려면 원본 ID의 NOT NULL, ON 조건, 추가 결합에 의한 중복 여부를 확인한다.
- COUNT(e.reviewer)는 NULL이 아닌 값의 발생 횟수이며 서로 다른 사람 수나 검토 완료 수를 보장하지 않는다.
- GROUP BY 후 반환 행 수와 그룹 안에서 COUNT가 반환한 수를 나눈다.

### 별도 주석·질문/해설·목표 후보

이 문항의 COUNT 값은 그룹의 입력 행 또는 NULL이 아닌 식 값의 발생 횟수다. SQL 명령의 처리/영향 행 수 메타데이터와 구별한다. 원본 S-DB-ROWCOUNT 참조는 경계를 비교하는 문맥으로 보존하며 의미 동등성을 승인하지 않는다.

질문 보충: COUNT(*)·COUNT(e.id)·COUNT(e.reviewer)가 세는 대상과 GROUP BY 후 반환 행 수를 구별해 설명한다.

해설 보충: C1의 reviewer 집계 1은 비NULL 발생 1회이며, 서로 다른 검토자 수나 업무 완료 수가 아니다. 추가 JOIN의 증식이 있으면 NOT NULL 식별자 집계도 중복될 수 있다.

목표 후보: LEFT JOIN의 그룹별 결과에서 COUNT(*)·COUNT(식)의 계수 대상을 구별하고 NOT NULL·매칭 조건·중복 전제로 해석 범위를 설명한다.

모두 사이드카 검토 후보다. 원문·점수·채점에 적용하지 않는다.

## 전문가 판단 항목

### E1

S-DB-ROWCOUNT를 문맥 대비용 참조로 유지할 수 있는가, 직접 학습목표 지원 관계로는 부적합한가?

근거 포인터: `/records/8/value/definition`, `/records/0/value/questions/3/conceptIds/0`

검토자 null · 판정 null.

### E2

기존 NULL 개념과 본문으로 충분한가, COUNT 전용 개념과 별도 목표가 필요한가?

근거 포인터: `/records/5/value/definition`, `/records/0/value/questions/3/objectiveIds`

검토자 null · 판정 null.

### E3

COUNT 집계 규칙과 LEFT JOIN NULL 확장을 하나의 응용 개념으로 다룰지 분리할지?

근거 포인터: `/records/0/value/sections/1`, `/records/0/value/sections/2`

검토자 null · 판정 null.

### E4

세 COUNT 설명을 모두 요구하는 질문과 현행 채점 기준의 범위가 충분히 일치하는가?

근거 포인터: `/records/0/value/questions/3/prompt`, `/records/0/value/questions/3/answerCriteria`

검토자 null · 판정 null.

### E5

보충 문구·배점·과정 귀속·공식 매핑·권리 판단은 각각 별도 검토로 남길 것인가?

근거 포인터: `/records/0/value/questions/3/sourceUnitId`

검토자 null · 판정 null.

## 검사 범위와 기존 HOLD

현재 검사는 22개 ID와 질문→개념/목표/조회 33개 선언 참조를 대조한다. SJQ04는 개념 3개·목표 1개·조회 1개다. sourceUnitId/reviewContentBlockIds/definitionEvidenceIds 전체의 저장소 참조 폐쇄는 승인하지 않는다.

기존 표시 SELECT 6개 재구성 외에 빈 입력·nullable 매칭·reviewer 중복·추가 결합 증식·직전 DML 카운터 5개 합성 진단 시나리오를 구분한다. 신규 학습 문항이나 학습자 관찰로 합산하지 않는다.

원고와 문항의 sourceUnitId 차이 6건, 원본 fixture 바이트 미확보, 표시 SQL의 원래 SHA 일치 0/6을 유지한다. 현재 재구성을 원본 fixture의 바이트 동일 재실행으로 바꾸지 않는다.

R09는 DISTINCTION_REQUIRED·PROPOSED와 원래 참조를 보존한다. 전문가/의미/공식 매핑/권리 승인/공개 HOLD, rightsStatus=UNKNOWN, publishable=false, canonicalRelationId=null, semanticEquivalenceApproved=false, 검토자/판정=null, officialMappings=[]다. canonical/학습 evidence 쓰기0.

[검토 범위·재현](README.ko.md) · [미적용 후보](review-candidates.json) · [원형 스냅샷](selected-originals.json) · [고정 입력](inputs.json)
