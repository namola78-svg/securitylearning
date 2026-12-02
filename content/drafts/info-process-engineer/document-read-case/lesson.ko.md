# 통합 교육 사례 — 수강생의 자료 열람

2026-10-25 / 독자 가상 교육 자료 / 전문가·권리·정식 온톨로지·공개 HOLD

요구를 나누어 쓰고, 수강·배정 모델을 만든 뒤 SQL 결합·입력 검사·인가·검증 근거를 연결하는 연습이다. 한 자격 트랙의 여섯 개념 후보를 잇는 편집 제안이며 공식 선수 학습 관계·동일성 판정·운영 정책이 아니다.

### 이 사례의 학습목표

1. 활성 수강과 자료별 배정 조건을 구분한다.
2. 키·참조·값 제약이 입력·인증·업무 인가와 같은 검사가 아님을 설명한다.
3. 요청·거절·의존성 호출 수를 근거로 추적하고 미검증 범위를 적는다.

이 세 문장은 공유 사례를 읽기 위한 편집 안내다. 원고의 여섯 목표 ID와 정식 온톨로지 학습목표 승인은 별개이며 각 목표 출처는 metadata.json에 보존했다.

### 단계별 읽기

| 원고 단계 | 개념 후보 | 이번 반영 상태 |
| --- | --- | --- |
| CAP-C02 | C02 | C02/C03 추가 반영 |
| CAP-C11 | C11 | C10/C11 추가 반영 |
| CAP-C10 | C10 | C10/C11 추가 반영 |
| CAP-C15 | C15 | C14/C15 추가 반영 |
| CAP-C14 | C14 | C14/C15 추가 반영 |
| CAP-C03 | C03 | C02/C03 추가 반영 |

원고의 코드·표 정의를 보존하고 공개된 표·기대 결과에서 실행 입력과 검증 프로그램을 재구성했다. 원래 보지 못한 사례 파일/검증기와 같은 바이트·해시라고 주장하지 않는다. 출처의 이전 실행 기록과 이번 receipt도 구분한다.

<a id="CAP-C02-teaching"></a>

## 통합 사례 1: “수강생은 자료를 볼 수 있다”를 검토 가능한 규칙으로

“수강생”이 어떤 개설반과 어떤 상태를 뜻하는지, 자료별 추가 허용이 필요한지 정하지 않으면 구현이 서로 달라질 수 있다. 이 사례는 가상의 교육 자료 열람이며 아래 CR1~CR6을 자체 실습 계약으로 정했다. 기존 제품 정책이나 이전 취소 모델의 요구를 바꾸는 결정은 아니다.

수강 중이라는 조건과 자료별 허용 배정을 분리했다. s2는 O1 수강이 ACTIVE여도 DOC-0001의 allowed가 0이라 거절한다. s1은 DOC-0002의 배정이 1이어도 O2 수강이 CANCELLED라 거절한다. “수강 또는 허용”이라는 OR로 바꾸면 다른 규칙이다.

미존재·미허용 응답을 같게 정해도 응답 시간·로그·다른 조회 경로가 같다고 시험한 것은 아니다. 요구의 판정 기준과 이번에 실제로 대조한 범위를 나누어 적는다.

원고 블록: `editorial:block:3b2575ff-09d0-5224-92e9-fc96a118384b`.

<a id="CAP-requirements"></a>

## 자체 교육 계약 CR1~CR6

| 규칙 | 내용 |
| --- | --- |
| CR1 | 파싱된 입력은 document_id 하나만 포함한 dict, 값은 ASCII DOC-숫자4자리의 길이 8 문자열이어야 한다. |
| CR2 | 학습자 식별자는 입력 필드가 아니라 별도의 신뢰된 경계에서 전달받는다. 이 예제는 로그인 구현을 제공하지 않는다. |
| CR3 | 문서가 속한 개설반의 ACTIVE 수강과 그 학습자·문서의 allowed=1 배정이 함께 있어야 읽는다. |
| CR4 | 정상 입력에서 미존재·미허용 문서는 동일한 NOT_AVAILABLE이며 본문을 조회하지 않는다. |
| CR5 | 입력·주체·권한 조회 실패 뒤 본문을 조회하지 않는다. 내부 실패 응답은 ok와 code만 가진다. |
| CR6 | 각 요청에서 현재 배정을 조회한다. 두 요청 사이 철회 뒤의 다음 요청은 거절한다. |

통합 교육 사례의 자체 규칙·입력·관찰값이다. 운영 정책·정식 온톨로지 승인이 아니다.

원고 블록: `editorial:block:3b8c3594-37e3-5c39-bc59-9bccfbdbe244`.

<a id="CAP-C11-teaching"></a>

## 통합 사례 2: 수강 관계와 자료별 배정을 별도 표로

offering은 개설반, enrollment는 학습자·개설반의 수강 상태, document는 자료·개설반 연결, document_grant는 학습자·자료의 허용 값을 담는다. “배정 있음”과 “수강 중”을 한 열이나 한 관계로 합치지 않는다. 자료 본문은 이 DB에 넣지 않고 별도의 교육용 콜백에서만 반환한다.

수강 키는 (learner_id,offering_id), 배정 키는 (learner_id,document_id)로 정했다. 관련 ID는 NOT NULL이며 개설반·자료에 외래 키를 둔다. 상태는 ACTIVE/CANCELLED, 허용 값은 0/1로 제한했다. 이 계약에서 대기 상태 WAITING은 정의하지 않았다.

각 메모리 연결에서 PRAGMA foreign_keys를 켜고 1인지 확인한 뒤 검사했다. 중복 수강·중복 배정·없는 참조·정의 밖 상태·허용 값의 여섯 입력이 거절됐다. 학습자 신원 원장과 실제 계정 연결은 구현하지 않았으며 DB 구조가 사용자의 인증을 증명하지 않는다.

원고 블록: `editorial:block:71d6347e-d7b8-5c27-b339-8ff7667152b2`.

<a id="CAP-schema"></a>

## 실행한 교육용 표 정의와 초기 자료

```sql
-- 자체 작성 교육 자료. SQLite 메모리 DB에서만 검증한다.
PRAGMA foreign_keys = ON;
CREATE TABLE offering(offering_id TEXT PRIMARY KEY NOT NULL);
CREATE TABLE enrollment(
 learner_id TEXT NOT NULL,
 offering_id TEXT NOT NULL REFERENCES offering(offering_id),
 status TEXT NOT NULL CHECK(status IN ('ACTIVE','CANCELLED')),
 PRIMARY KEY(learner_id,offering_id)
);
CREATE TABLE document(
 document_id TEXT PRIMARY KEY NOT NULL,
 offering_id TEXT NOT NULL REFERENCES offering(offering_id)
);
CREATE TABLE document_grant(
 learner_id TEXT NOT NULL,
 document_id TEXT NOT NULL REFERENCES document(document_id),
 allowed INTEGER NOT NULL CHECK(allowed IN (0,1)),
 PRIMARY KEY(learner_id,document_id)
);
INSERT INTO offering VALUES ('O1'),('O2');
INSERT INTO enrollment VALUES ('s1','O1','ACTIVE'),('s1','O2','CANCELLED'),('s2','O1','ACTIVE');
INSERT INTO document VALUES ('DOC-0001','O1'),('DOC-0002','O2');
INSERT INTO document_grant VALUES ('s1','DOC-0001',1),('s1','DOC-0002',1),('s2','DOC-0001',0);

```

원고 블록: `editorial:block:5606a38b-2270-5559-b765-1b9767c4800e`.

<a id="CAP-C10-teaching"></a>

## 통합 사례 3: 결합의 매칭 결과로 허용 후보를 읽기

권한 SQL은 document의 개설반에 enrollment를 연결하고, 같은 학습자와 같은 자료의 document_grant를 연결한다. 요청 문서 ID·신뢰된 학습자 ID·ACTIVE·allowed=1을 모두 제한한다. ID 두 값은 SQL 문자열에 이어 붙이지 않고 ? 매개변수로 전달한다.

이 표의 키 제약 아래에서는 한 학습자·자료 요청에 여러 허용 행이 생기지 않도록 구성했다. 읽기 함수도 결과가 정확히 한 행일 때만 본문을 조회한다. DISTINCT로 여러 행을 감춰 허용 판단을 맞추는 구성은 쓰지 않는다. SELECT에서 본문이나 타인의 학습 자료를 가져오지 않는다.

s1·DOC-0001은 한 매칭 행, s1·DOC-0002와 s2·DOC-0001은 0행이다. 거절 원인이 수강 취소인지 배정 값인지 설명하는 것은 교육 표의 내부 분석이며 외부 실패 응답에는 이 상세 이유를 추가하지 않았다.

원고 블록: `editorial:block:a204e8cc-c823-5114-a61b-7a3acf5ad7a3`.

<a id="CAP-decision"></a>

## 조건을 AND로 읽는 세 요청

| 학습자·자료 | 해당 개설반 수강 | 자료 허용 값 | 매칭 행 / 응답 |
| --- | --- | --- | --- |
| s1 / DOC-0001 | O1 ACTIVE | 1 | 1행 / OK |
| s1 / DOC-0002 | O2 CANCELLED | 1 | 0행 / NOT_AVAILABLE |
| s2 / DOC-0001 | O1 ACTIVE | 0 | 0행 / NOT_AVAILABLE |

통합 교육 사례의 자체 규칙·입력·관찰값이다. 운영 정책·정식 온톨로지 승인이 아니다.

원고 블록: `editorial:block:8d7dceab-d723-5cc2-b5ab-624306c293aa`.

<a id="CAP-C15-teaching"></a>

## 통합 사례 4: 본문 입력에서 학습자 ID를 받지 않는다

이번 입력은 이미 파싱된 Python dict이며 document_id 필드 하나만 허용한다. 숫자로 변환하거나 공백을 잘라 문법을 맞춰 주지 않는다. 학습자 ID를 추가한 dict는 BAD_INPUT으로 끝나고 권한 SQL·본문 조회가 모두 0회다. 실제 HTTP JSON 파서·본문 크기 제한을 시험한 것은 아니다.

문서 ID는 길이 8인 str이고 전체가 DOC-[0-9]{4}와 일치해야 한다. 소문자 접두사·정수·뒤 개행·전각 숫자의 경계 입력을 각각 거절했다. 문법을 통과한 DOC-9999도 실제로 존재하거나 허용됐다는 뜻은 아니다.

신뢰된 주체는 함수의 별도 인자로 전달된다. 테스트에서 s1을 인자로 넣은 것은 로그인이나 세션 검증의 실행 근거가 아니다. 제품에서는 그 인자가 어떤 경계에서 나온 것인지 별도로 구현·검증해야 한다.

원고 블록: `editorial:block:85157d4e-403a-5276-9ed2-942631992e4e`.

<a id="CAP-input"></a>

## 실제 입력 경계 사례

| 사례 | 입력 요약 | 응답 / 권한·본문 호출 |
| --- | --- | --- |
| T06 | 클라이언트 학습자 필드 끼워 넣기 | BAD_INPUT / 0·0 |
| T07 | 객체 대신 배열 | BAD_INPUT / 0·0 |
| T08 | 문서 ID 정수 | BAD_INPUT / 0·0 |
| T09 | ID 대소문자 경계 | BAD_INPUT / 0·0 |
| T10 | ID 뒤 개행 | BAD_INPUT / 0·0 |
| T11 | 신뢰된 주체 없음 | NO_SUBJECT / 0·0 |
| T16 | ASCII 밖 숫자 | BAD_INPUT / 0·0 |

통합 교육 사례의 자체 규칙·입력·관찰값이다. 운영 정책·정식 온톨로지 승인이 아니다.

원고 블록: `editorial:block:696c4ad7-ba2e-5301-a2e8-c9ee31b9a409`.

<a id="CAP-C14-teaching"></a>

## 통합 사례 5: 정상 입력 다음에도 자료별 인가가 필요하다

유효한 문서 ID만으로 본문을 읽지 않는다. 신뢰된 주체가 있는지 확인한 다음 수강·문서별 배정을 DB에서 조회한다. 정상 입력의 미허용·미존재 사례는 NOT_AVAILABLE, 권한 조회 또는 본문 의존성의 내부 오류는 SERVICE_ERROR라는 자체 코드로 반환한다.

거절 경로에서는 본문 콜백이 호출되지 않는지, 실패 응답이 ok·code만 가지는지, 가상 본문과 내부 예외 표시 문자열이 포함되지 않는지 대조했다. 인가 SQL은 SQLite에서 실행했고 본문 의존성은 가상 콜백이다. SQL 오류·본문 오류는 고의로 주입한 실패다.

배정 철회 T17은 첫 요청 OK 뒤 allowed를 0으로 바꾸고 두 번째 요청을 새로 실행해 NOT_AVAILABLE을 확인했다. 인가와 본문 읽기 사이의 동시 철회를 시험하거나 원자적으로 막는 구현은 아니다. 직접 저장소 URL·캐시·로그인·브라우저 경로도 다루지 않는다.

원고 블록: `editorial:block:647b311c-5f6f-5175-9ae1-81f5551279aa`.

<a id="CAP-executions"></a>

## 열람 요청 18회의 관찰 요약

| 사례 | 상황 | 응답 | 권한·본문 호출 |
| --- | --- | --- | --- |
| T01 | 정상 열람 | OK | 1·1 |
| T02 | 수강 중이나 명시적 허용 없음 | NOT_AVAILABLE | 1·0 |
| T03 | 허용 배정이 있어도 수강 취소 | NOT_AVAILABLE | 1·0 |
| T04 | 타 개설반·배정 없음 | NOT_AVAILABLE | 1·0 |
| T05 | 존재하지 않는 자료 | NOT_AVAILABLE | 1·0 |
| T06 | 클라이언트 학습자 필드 끼워 넣기 | BAD_INPUT | 0·0 |
| T07 | 객체 대신 배열 | BAD_INPUT | 0·0 |
| T08 | 문서 ID 정수 | BAD_INPUT | 0·0 |
| T09 | ID 대소문자 경계 | BAD_INPUT | 0·0 |
| T10 | ID 뒤 개행 | BAD_INPUT | 0·0 |
| T11 | 신뢰된 주체 없음 | NO_SUBJECT | 0·0 |
| T12 | 권한 SQL 예외 | SERVICE_ERROR | 1·0 |
| T13 | 본문 의존성 예외 | SERVICE_ERROR | 1·1 |
| T14 | 본문 값 None | SERVICE_ERROR | 1·1 |
| T15 | 매개변수의 따옴표는 SQL로 합치지 않음 | NOT_AVAILABLE | 1·0 |
| T16 | ASCII 밖 숫자 | BAD_INPUT | 0·0 |
| T17/1 | 철회 전 | OK | 1·1 |
| T17/2 | 요청 사이 철회 후 | NOT_AVAILABLE | 1·0 |

통합 교육 사례의 자체 규칙·입력·관찰값이다. 운영 정책·정식 온톨로지 승인이 아니다.

원고 블록: `editorial:block:2fac0161-c8ad-51f0-94ea-a4749d09997b`.

<a id="CAP-C03-teaching"></a>

## 통합 사례 6: 요구에서 검증 근거까지 연결하기

이 사례는 C02 요구 검토 → C11 데이터 모델 → C10 결합 결과 → C15 입력 경계 → C14 인가 흐름 → C03 근거 검토 순서로 읽는다. 한 사례를 푸는 편집 순서이며 전체 교육 과정의 선수 학습 관계를 승인한 것은 아니다.

원인 설명·규칙·코드·실행 근거가 서로 같은 주장을 하는지 검토한다. 예를 들어 CR3의 AND 조건이 모델에서 OR로 바뀌었다면 누락된 조건을 지적한다. T03은 수강 취소와 허용 배정을 분리해 이 오류를 드러내며, T02는 수강만으로 충분하다는 오류를 드러낸다.

Python 3.12.14와 SQLite 3.53.1에서 요청 18회와 제약 거절 6건을 대조했다. 기존 코드와 비교 자료는 재실행하지 않았다. 모든 요구가 어떤 테스트에 연결된다는 사실은 운영 환경의 모든 경로·동시성·인증이 검증됐다는 뜻이 아니다.

아래 통합 실습에서 규칙별로 입력·기대 응답·실제 관찰·미검증 항목을 적는다. 공개 교재나 공식 출제 연결의 승인 없이도 편집용 ID와 검토 제안 관계를 보존해 다음 작성·검토에 사용할 수 있다.

원고 블록: `editorial:block:73996cb0-a323-5206-baef-e1908a4c8566`.

<a id="CAP-trace"></a>

## 규칙별 근거를 찾는 검토표

| 규칙 | 해당 요청 또는 변경 | 관찰·남은 범위 |
| --- | --- | --- |
| CR1 | T01, T06~T10, T16 | 엄격한 필드·형식. HTTP 파서 미검증 |
| CR2 | T06, T11 | 별도 주체 인자. 실제 인증 미구현 |
| CR3 | T01~T04, T15 | 활성 수강 AND 자료별 배정. 운영 정책 검증 아님 |
| CR4 | T02~T05, T15 | 동일 코드·본문 미조회. 시간 차이 미측정 |
| CR5 | T06~T14, T16 | 실패 모양·의존성 호출 수. 실제 장애 종류 전체 아님 |
| CR6 | T17/1~T17/2 | 요청 사이 철회. 동시 철회 원자성 미검증 |

통합 교육 사례의 자체 규칙·입력·관찰값이다. 운영 정책·정식 온톨로지 승인이 아니다.

원고 블록: `editorial:block:d729905c-9277-58d6-96e7-da7639458568`.

<a id="CAP-code"></a>

## 실행한 통합 읽기 함수

```python
"""Educational composition only; caller supplies a trusted identity and dependencies.

No HTTP/authentication, concurrency guarantee, production DB or rendering layer.
"""
import re

PERMISSION_SQL = """SELECT d.document_id
FROM document AS d
JOIN enrollment AS e ON e.offering_id = d.offering_id
JOIN document_grant AS g
 ON g.document_id = d.document_id AND g.learner_id = e.learner_id
WHERE d.document_id = ? AND e.learner_id = ?
 AND e.status = 'ACTIVE' AND g.allowed = 1"""

def read_material(payload, trusted_learner, connection, body_lookup):
    def failure(code):
        return {'ok': False, 'code': code}
    if type(payload) is not dict or set(payload) != {'document_id'}:
        return failure('BAD_INPUT')
    document_id = payload['document_id']
    if type(document_id) is not str or len(document_id) != 8:
        return failure('BAD_INPUT')
    if re.fullmatch(r'DOC-[0-9]{4}', document_id) is None:
        return failure('BAD_INPUT')
    if type(trusted_learner) is not str or not trusted_learner:
        return failure('NO_SUBJECT')
    try:
        matches = connection.execute(
            PERMISSION_SQL, (document_id, trusted_learner)
        ).fetchall()
    except Exception:
        return failure('SERVICE_ERROR')
    if len(matches) != 1:
        return failure('NOT_AVAILABLE')
    try:
        body = body_lookup(document_id)
    except Exception:
        return failure('SERVICE_ERROR')
    if type(body) is not str:
        return failure('SERVICE_ERROR')
    return {'ok': True, 'code': 'OK', 'body': body}

```

원고 블록: `editorial:block:dc9d7cbd-f3d8-52b4-8c7b-c8dcd5a4eaea`.

<a id="CAP-receipt"></a>

## 이번 통합 사례 실행 기록

**이전 원고 실행 기록.** source.snapshot.v12.json에 원형 보존했다. 이번 관찰·파일 해시는 [현재 receipt](execution.receipt.json)를 따른다. 이전 passed 플래그나 사례 파일 해시를 재사용하지 않는다.

원고 블록: `editorial:block:68a9e794-1ef6-5caf-9e11-619c536f88c6`.

## 연습과 정답

[공유 실습 1개](practice.ko.json)·[정답·해설·10점 루브릭](answers.ko.md)을 사용한다. 이 실습을 여섯 모듈의 실습으로 반복 합산하지 않는다.

## 이번 실행과 남은 범위

Python 3.12.14·SQLite 3.53.1에서 요청 18회와 제약 거절 6건이 현재 기대값과 일치했다. 호출 수·입력 보존·네 표의 상태 보존·실패 모양·교육용 sentinel의 실패 응답 미노출을 대조했다. 요청 사이 배정 철회는 두 번째 호출 전의 테스트 설정 변경이며 읽기 호출 내부 DB 변경과 구분한다.

각 연결에서 외래 키를 켜고 확인했다. 실제 로그인·세션·HTTP·동시 철회 원자성·운영 DB·직접 저장소 URL·캐시·출력 인코딩·성능은 검증하지 않았다. 주체는 테스트가 별도로 전달하고 본문은 합성 콜백이다. 이 제한된 통과를 보안 인증이나 제품 인가 정책 승인으로 확대하지 않는다.

## 원천과 개념 연결

SQLite 외래 키 지침과 OWASP의 입력·인가 분리, 기본 거절·요청마다 권한 확인의 한정된 기술 원칙을 참고했다. CR1–CR6·표·코드·숫자·반례는 자체 교육 사례다. 출제기준 문구·기출문제는 복제하지 않았고 후보 연결의 공식 매핑을 승인하지 않았다.

- `CAP-OWASP-AUTHORIZATION`: [OWASP — Authorization Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Authorization_Cheat_Sheet.html). 관련 원칙만 참고, 권리·전문가·공개 HOLD.

- `CAP-OWASP-VALIDATION`: [OWASP — Input Validation Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Input_Validation_Cheat_Sheet.html). 관련 원칙만 참고, 권리·전문가·공개 HOLD.

- `CAP-SQLITE-FK`: [SQLite — Foreign Key Support](https://www.sqlite.org/foreignkeys.html). 관련 원칙만 참고, 권리·전문가·공개 HOLD.


## draft-2 연결 현황 — 2026-10-25

C10/C11에 이어 C14/C15의 본문·추가 문항·카드를 모듈에 연결했다. C02/C03의 추가 반영은 남아 있다. 공유 원본 36개 엔티티와 caseStudy는 최신 교재 version 13에서도 동일해 초기 version 12 snapshot을 유지했다. 코드·스키마·재구성 입력·실행기·receipt·정답·루브릭은 바꾸지 않았다. 이번 신규 실행은 0회이며 이전 24개 비교를 반복 합산하지 않는다. 전문가·권리·정식 온톨로지/매핑·공개 HOLD.


## draft-3 연결 현황 — 2026-10-25

위 draft-2 절의 미반영 표기는 당시 기록이다. 이번에 C02/C03 추가 원고를 연결해 여섯 단계의 모듈 연결을 갖췄다. C03은 이 실습을 참조하며 EX3로 복제하거나 모듈 총점에 합산하지 않는다. 공유 원본 36개 엔티티·caseStudy는 최신 version 15에서도 동일하다. 코드·스키마·fixture·실행기·receipt·정답·배점은 유지하고 새 runtime 실행은 0회다. 기존 목표 표현 검토·별도 개념 분류/맥락 컬렉션·전문가·권리·정식 온톨로지/매핑·공개 HOLD는 남아 있다.
