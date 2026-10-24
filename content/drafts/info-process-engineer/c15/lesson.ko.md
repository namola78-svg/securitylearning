# 입력값 검증

계약·경계값·실패 처리를 실제 함수로 확인하기

모듈 `draft:foundations.input-validation.v0.2` / 저장소 원고 draft-1 / 후보 C15 정의 draft-1 / ko-KR

정보처리기사 · 전문가 검토 HOLD · 권리 UNKNOWN/확인 HOLD · 정식 온톨로지·매핑 승인 HOLD · 운영 공개 HOLD

기존 통합 교재의 독자 집필 원고·보강 사례를 재사용했다. 원고의 기존 ID를 유지하며 신규 집필로 중복 집계하지 않는다.

<a id="objectives"></a>
## 학습목표

- LO1: 구문·자료형과 업무 의미 규칙을 나누어 적는다.
- LO2: 경계·누락·null·실패 사례를 예상하고 실행 결과와 대조한다.
- LO3: 입력 검증과 인가·SQL 매개변수화·출력 인코딩의 범위를 구분한다.
- LO4: 문서 ID의 엄격한 입력 계약으로 정상·경계·누락·추가 필드를 대조하고 인가 단계와의 차이를 설명한다.

<a id="concept"></a>
## 개념 설명과 사례

<a id="block-1"></a>
### 허용 계약을 먼저 정한다

입력값 검증은 데이터를 쓰기 전에 형식·자료형과 업무 의미상의 조건을 확인하는 통제다. OWASP는 구문과 의미를 함께 검토하고, 사용 지점의 인가·질의·출력 방어를 별도로 두도록 설명한다. 이 단원의 예약 규칙·오류 코드는 자체 작성한 학습용 계약이다.

<a id="block-2"></a>
### 이번 실습의 대상과 처리 순서

함수는 이미 파싱된 Python 객체를 받는다. 필수 필드가 정확히 세 개인지, seats의 자료형·범위, 두 날짜의 표기와 실제 달력 값, 마지막으로 날짜 순서를 확인한다. 실패하면 원문 값을 되돌려주지 않는 오류 결과를 내고 끝낸다. 값의 자동 변환·누락 필드 보충·부분 저장은 하지 않는 예제다.

<a id="block-3"></a>
### 거부를 허용으로 바꾸지 않는다

문자열 '2'를 정수로 바꾸거나 잘못된 날짜를 오늘 날짜로 대신하면 허용 계약 자체가 달라진다. 이 예제는 그런 보정을 선택하지 않았다. 어떤 변환을 허용할지는 실제 서비스가 별도로 정할 문제다. 검증 통과 역시 해당 예약을 수행할 권한을 부여하지 않는다.

<a id="block-4"></a>
### 함수 실행으로 확인하지 못하는 것

이 함수는 요청 본문의 크기·중첩·중복 키 같은 파서 이전 조건과 웹 서버의 호출 경로를 검증하지 않는다. OWASP가 설명하는 파싱 전 제한과 서버의 요청 경계 검사는 별도로 필요하다. 기존 원고에서 미정이던 자유 텍스트의 길이·정규화 정책도 이 날짜·좌석 예제로 해결한 것으로 처리하지 않는다.

<a id="block-5"></a>
### 독립 학습 계약

| 대상 | 허용 조건 | 거부 처리 |
| --- | --- | --- |
| 객체·필드 | Python dict, start_date·end_date·seats만 모두 존재 | 배열·누락·알 수 없는 필드 거부 |
| seats | Python int 1~5. bool·실수·문자열·null 불허 | TYPE 또는 RANGE |
| 날짜 | ASCII YYYY-MM-DD 10자, 실제 달력 날짜 | DATE_FORMAT 또는 CALENDAR_DATE |
| 날짜 의미 | end_date가 start_date보다 늦음 | DATE_ORDER |
| 실패 결과 | INVALID_INPUT과 필드·이유 코드. 원문 값 미포함 | 예약 저장·인가·SQL 실행은 수행하지 않음 |

<a id="block-6"></a>
### 검증과 별도 방어의 구분

| 질문 | 이 단원의 처리 |
| --- | --- |
| 형식과 업무 범위에 맞는가? | 입력 계약으로 확인 |
| 이 사용자가 예약할 수 있는가? | 인가 판단으로 별도 확인 |
| 질의에 안전하게 값을 전달하는가? | SQL 매개변수화 등 사용 지점에서 별도 처리 |
| 표시 문맥에서 안전한가? | 출력 인코딩 등 별도 처리 |

<a id="block-7"></a>
### 독립 입력 검증 함수

[booking_example.py](booking_example.py)는 원문 본문을 보존하고 끝 개행을 하나로 맞춘 파일이다.

```python
import re
from datetime import date

def validate_booking(payload):
    # 파싱된 Python 객체를 받는 독립 학습 예제다.
    def reject(field, reason):
        return {"ok": False, "code": "INVALID_INPUT",
                "field": field, "reason": reason}

    if type(payload) is not dict:
        return reject("payload", "OBJECT_REQUIRED")
    required = {"start_date", "end_date", "seats"}
    if set(payload) != required:
        return reject("payload", "FIELDS")

    seats = payload["seats"]
    if type(seats) is not int:  # bool과 실수도 거부
        return reject("seats", "TYPE")
    if not 1 <= seats <= 5:
        return reject("seats", "RANGE")

    parsed = {}
    for field in ("start_date", "end_date"):
        value = payload[field]
        if type(value) is not str or len(value) != 10:
            return reject(field, "DATE_FORMAT")
        if re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value) is None:
            return reject(field, "DATE_FORMAT")
        try:
            parsed[field] = date.fromisoformat(value)
        except ValueError:
            return reject(field, "CALENDAR_DATE")

    if parsed["end_date"] <= parsed["start_date"]:
        return reject("end_date", "DATE_ORDER")

    return {"ok": True, "code": "ACCEPTED"}
```

- 파싱된 Python 객체 대상이다. 실제 JSON 파서·HTTP 서버·DB를 포함하지 않는다.
- 이 계약은 Python int만 허용한다. 다른 파서나 스키마의 '정수' 판정과 자동으로 같다고 보지 않는다.
- 최초 발견한 실패를 반환한다. 여러 오류를 한꺼번에 나열하는 API 계약은 아니다.
- 함수의 오류 코드와 필드 이름은 학습용이며 SecurityLearning 운영 정책을 변경하지 않는다.

<a id="block-8"></a>
### 원고에 기록된 실행 근거

이 블록은 원본 교재의 **과거 실행 기록**이다. 원본 JSON은 source.snapshot.json에 보존했다. 원본 PASSED·executedInThisRevision 값은 이번 저장소 작업의 실행 판정이 아니다.

<a id="block-9"></a>
### 입력 사례

| 사례 | 설명 | 입력 | 기대 투영 |
| --- | --- | --- | --- |
| V01 | 최소 좌석 | {"start_date": "2026-11-01", "end_date": "2026-11-02", "seats": 1} | {"ok": true, "field": null, "reason": null} |
| V02 | 최대 좌석 | {"start_date": "2026-11-01", "end_date": "2026-11-02", "seats": 5} | {"ok": true, "field": null, "reason": null} |
| V03 | 하한 아래 | {"start_date": "2026-11-01", "end_date": "2026-11-02", "seats": 0} | {"ok": false, "field": "seats", "reason": "RANGE"} |
| V04 | 상한 위 | {"start_date": "2026-11-01", "end_date": "2026-11-02", "seats": 6} | {"ok": false, "field": "seats", "reason": "RANGE"} |
| V05 | 문자열 숫자 | {"start_date": "2026-11-01", "end_date": "2026-11-02", "seats": "2"} | {"ok": false, "field": "seats", "reason": "TYPE"} |
| V06 | 불리언 | {"start_date": "2026-11-01", "end_date": "2026-11-02", "seats": true} | {"ok": false, "field": "seats", "reason": "TYPE"} |
| V07 | 실수 객체 | {"start_date": "2026-11-01", "end_date": "2026-11-02", "seats": 2.5} | {"ok": false, "field": "seats", "reason": "TYPE"} |
| V08 | null 좌석 | {"start_date": "2026-11-01", "end_date": "2026-11-02", "seats": null} | {"ok": false, "field": "seats", "reason": "TYPE"} |
| V09 | 짧은 날짜 표기 | {"start_date": "2026-1-01", "end_date": "2026-11-02", "seats": 1} | {"ok": false, "field": "start_date", "reason": "DATE_FORMAT"} |
| V10 | 없는 날짜 | {"start_date": "2026-02-30", "end_date": "2026-11-02", "seats": 1} | {"ok": false, "field": "start_date", "reason": "CALENDAR_DATE"} |
| V11 | 날짜 역전 | {"start_date": "2026-11-01", "end_date": "2026-10-31", "seats": 1} | {"ok": false, "field": "end_date", "reason": "DATE_ORDER"} |
| V12 | 같은 날짜 | {"start_date": "2026-11-01", "end_date": "2026-11-01", "seats": 1} | {"ok": false, "field": "end_date", "reason": "DATE_ORDER"} |
| V13 | 알 수 없는 필드 | {"start_date": "2026-11-01", "end_date": "2026-11-02", "seats": 1, "role": "reviewer"} | {"ok": false, "field": "payload", "reason": "FIELDS"} |
| V14 | 필수 필드 누락 | {"start_date": "2026-11-01", "seats": 1} | {"ok": false, "field": "payload", "reason": "FIELDS"} |
| V15 | null 날짜 | {"start_date": null, "end_date": "2026-11-02", "seats": 1} | {"ok": false, "field": "start_date", "reason": "DATE_FORMAT"} |
| V16 | 배열 입력 | [] | {"ok": false, "field": "payload", "reason": "OBJECT_REQUIRED"} |

[booking-cases.json](booking-cases.json)은 원본 16사례를 그대로 보존한다. 기대값의 ok·field·reason 투영과 실제 반환의 code를 구분한다.

<a id="block-10"></a>
### 두 번째 입력 계약: 문서 ID 하나만 받는다

기존 교재의 보강 사례를 재사용했다. 아래 과거형·‘이번’ 표현은 원본 집필 회차의 기록이며 이번 저장소 실행 결과는 별도 영수증에서 확인한다.

새 예제의 payload는 이미 파싱된 Python dict이며 document_id 하나만 정확히 있어야 한다. 값은 길이 8의 str, DOC-와 ASCII 숫자 네 자리의 전체 일치다. 공백 제거·대소문자 변환·전각 숫자 변환은 하지 않는다. 이 선택은 자체 교육 계약이며 모든 식별자나 한국어 자유 텍스트에 적용하는 일반 규칙이 아니다.

OWASP는 파싱된 값의 허용 규칙과 사용 지점의 인가 등을 구분한다. 이 문서 ID 검사도 존재·소유·배정을 판정하지 않는다. HTTP 원문 크기·중첩·중복 키·문자 디코딩·서버 경로의 실제 적용은 여기의 함수 앞뒤에서 따로 검토해야 한다.

<a id="block-11"></a>
### 문서 읽기 예제의 입력·의존성 계약

기존 교재의 보강 사례를 재사용했다. 아래 과거형·‘이번’ 표현은 원본 집필 회차의 기록이며 이번 저장소 실행 결과는 별도 영수증에서 확인한다.

| 대상 | 허용 | 실패 또는 별도 확인 |
| --- | --- | --- |
| payload | 정확한 Python dict, document_id만 존재 | 누락·추가 role·배열은 INVALID_INPUT |
| document_id | str 길이 8, DOC-[0-9]{4} 전체 일치 | 빈 값·null·정수·전각 숫자·공백·소문자 불허 |
| trusted_subject | 인증 경계에서 별도 전달한 비어 있지 않은 str | 이 함수는 실제 인증을 하지 않음 |
| 인가 응답 | 정확한 bool True만 허용 | 문자열 allow·정수 1 등은 NOT_AVAILABLE |
| 본문 응답 | 허용 뒤 조회한 str | 조회 예외·잘못된 타입은 SERVICE_ERROR |

자체 작성 교육용 자료. 각 행의 반환값과 남은 상태를 함께 확인한다.

<a id="block-12"></a>
### 보정 없이 거절하는 계약과 권한 주장을 구분한다

기존 교재의 보강 사례를 재사용했다. 아래 과거형·‘이번’ 표현은 원본 집필 회차의 기록이며 이번 저장소 실행 결과는 별도 영수증에서 확인한다.

doc-0001이나 DOC-０００１을 자동으로 바꿔 받으려면 규칙과 비교·저장·인가의 표현을 함께 다시 정해야 한다. 이번 코드는 변환하지 않는 규칙을 선택했으므로 둘 다 INVALID_INPUT이다. 문자열 숫자나 소유자 role을 조용히 보정·추가해 주지 않는다.

role: owner라는 필드를 보낸 요청은 우선 허용 필드 계약에 맞지 않는다. 그 필드를 거절했다는 사실만으로 서버의 인증이 안전하다는 증명이 되지는 않는다. 정상 payload를 보냈더라도 trusted_subject와 대상별 인가 판단은 별도다.

<a id="block-13"></a>
### 교육용 문서 읽기 함수: 입력과 인가의 연결

기존 교재의 보강 사례를 재사용했다. 아래 과거형·‘이번’ 표현은 원본 집필 회차의 기록이며 이번 저장소 실행 결과는 별도 영수증에서 확인한다.

[secure_read_example.py](secure_read_example.py)는 원문 본문을 보존하고 끝 개행을 하나로 맞춘 파일이다.

```python
"""Original teaching example; caller identity and decision source are preconditions."""
import re


def read_document(payload, trusted_subject, permission_lookup, content_lookup):
    """No HTTP, authentication, database, logging, caching, or atomic revocation."""
    def reject(code):
        return {'ok': False, 'code': code}

    if type(payload) is not dict or set(payload) != {'document_id'}:
        return reject('INVALID_INPUT')
    document_id = payload['document_id']
    if type(document_id) is not str or len(document_id) != 8:
        return reject('INVALID_INPUT')
    if re.fullmatch(r'DOC-[0-9]{4}', document_id) is None:
        return reject('INVALID_INPUT')

    # This value must come from the trusted authentication boundary, not payload.
    if type(trusted_subject) is not str or not trusted_subject:
        return reject('NOT_AVAILABLE')
    try:
        allowed = permission_lookup(trusted_subject, document_id)
    except Exception:
        return reject('SERVICE_ERROR')
    # A missing, malformed, or merely truthy result does not grant access.
    if allowed is not True:
        return reject('NOT_AVAILABLE')

    try:
        content = content_lookup(document_id)
    except Exception:
        return reject('SERVICE_ERROR')
    if type(content) is not str:
        return reject('SERVICE_ERROR')
    return {'ok': True, 'code': 'CONTENT', 'content': content}
```

- 패키지 secure_read_example.py와 같은 코드다.
- 반환 코드는 함수의 교육용 결과이며 HTTP 상태 코드·운영 정책이 아니다.
- 인증된 주체·신뢰 가능한 인가 콜백은 전제이며 이 함수의 검증 대상이 아니다.

<a id="block-14"></a>
### 실행한 20개 시나리오: 호출 수는 인가:본문

기존 교재의 보강 사례를 재사용했다. 아래 과거형·‘이번’ 표현은 원본 집필 회차의 기록이며 이번 저장소 실행 결과는 별도 영수증에서 확인한다.

| 사례 ID | 자체 가상 상황 | 기대·관찰 결과 코드 | 단계별 인가:본문 호출 |
| --- | --- | --- | --- |
| S01 | 소유자 정상 | CONTENT | 1:1 |
| S02 | 현재 배정 검토자 정상 | CONTENT | 1:1 |
| S03 | 미배정자 거절 | NOT_AVAILABLE | 1:0 |
| S04 | 미인증 주체 | NOT_AVAILABLE | 0:0 |
| S05 | 요청의 role 필드 거절 | INVALID_INPUT | 0:0 |
| S06 | 빈 ID | INVALID_INPUT | 0:0 |
| S07 | 길이 초과 ID | INVALID_INPUT | 0:0 |
| S08 | 전각 숫자 ID | INVALID_INPUT | 0:0 |
| S09 | 정수 ID | INVALID_INPUT | 0:0 |
| S10 | 필수 필드 누락 | INVALID_INPUT | 0:0 |
| S11 | 배열 입력 | INVALID_INPUT | 0:0 |
| S12 | 권한 조회 예외 | SERVICE_ERROR | 1:0 |
| S13 | 문자열 허용 응답 거절 | NOT_AVAILABLE | 1:0 |
| S14 | 정수 허용 응답 거절 | NOT_AVAILABLE | 1:0 |
| S15 | 본문 조회 예외 | SERVICE_ERROR | 1:1 |
| S16 | null ID | INVALID_INPUT | 0:0 |
| S17 | 소문자 접두어 | INVALID_INPUT | 0:0 |
| S18 | 뒤 공백 거절 | INVALID_INPUT | 0:0 |
| S19 | 문서 ID 변경은 별도 인가 | CONTENT → NOT_AVAILABLE | 1:1 / 1:0 |
| S20 | 요청 사이 검토자 배정 철회 | CONTENT → NOT_AVAILABLE | 1:1 / 1:0 |

자체 작성 교육용 자료. 각 행의 반환값과 남은 상태를 함께 확인한다.

<a id="block-15"></a>
### 반환값·호출 수·입력 보존을 함께 확인했다

기존 교재의 보강 사례를 재사용했다. 아래 과거형·‘이번’ 표현은 원본 집필 회차의 기록이며 이번 저장소 실행 결과는 별도 영수증에서 확인한다.

20개 시나리오에서 함수 호출은 총 22회다. 각 호출의 결과와 콜백 호출 수, payload가 바뀌지 않았음을 대조했다. 거절 응답에는 가상 본문과 예외 표시 문자열이 없는지도 확인했다. 이는 이 코드와 가상 데이터에서 관찰한 동작이며 실제 정보 유출 가능성을 모두 검사한 것은 아니다.

이전 날짜·좌석 검증 함수의 16개 실행 기록은 이번에 재실행하지 않고 보존했다. 새 문서 읽기 함수 실행이 예전 요구·모델의 검증 계획 6개를 실행한 것으로 계산되지 않는다. 웹 브라우저·HTTP·인증·DB·네트워크·운영 로깅 시험은 하지 않았다.

<a id="block-16"></a>
### 이번 문서 읽기 예제의 실행 기록

기존 교재의 보강 사례를 재사용했다. 아래 과거형·‘이번’ 표현은 원본 집필 회차의 기록이며 이번 저장소 실행 결과는 별도 영수증에서 확인한다.

이 블록은 원본 교재의 **과거 실행 기록**이다. 원본 JSON은 source.snapshot.json에 보존했다. 원본 PASSED·executedInThisRevision 값은 이번 저장소 작업의 실행 판정이 아니다.

## 현재 검증과 해석의 경계

C14의 설계 관점과 C15의 두 검증 계약은 서로 다른 교육 범위를 가진다. 문서 읽기 코드·실행기는 C15에 한 번만 저장하고 C14에서는 같은 예제를 참조한다. 같은 22호출을 두 모듈의 실행으로 합산하지 않는다.

[verify_security_examples.py](verify_security_examples.py)를 `python3 verify_security_examples.py`로 실행하면 두 예제의 현재 영수증 JSON을 표준 출력으로 낸다. 예약 16사례와 문서 읽기 20시나리오·22호출을 별도 묶음으로 기록한다.

예약 입력·기대 투영은 원문 그대로다. 문서 읽기 입력/콜백 fixture와 실행기는 기존 계약·20행 표·과거 관찰을 바탕으로 새로 재구성했다. 원래의 실행기나 전체 입력 fixture를 확보했다고 표시하지 않는다. 원본 caseSha256은 과거 기록으로만 보존하며 새 fixture 바이트/값 해시와 혼동하지 않는다.

현재 실행은 파싱된 Python 객체와 가상 콜백만 사용한다. 입력 불변성·반환값·콜백 호출 수를 비교하며, 예외 표시 문자열과 가상 본문이 거절 응답에 없는지도 확인한다. HTTP 크기·중첩·중복 키·인증·DB·시간 차이·캐시·동시 철회·운영 로깅은 검증하지 않는다.

## 혼동하기 쉬운 점

- 파싱에 성공하면 업무상 유효성도 확인됐다고 생각하기.
- 입력을 자동으로 고쳐 받아도 같은 계약이라고 보기.
- 검증 함수가 허용하면 사용자 권한도 있다고 보기.
- 로컬 함수 사례 통과를 실제 웹 경로 전체의 보안 시험으로 보기.

<a id="review-cards"></a>
## 복습 카드

| 카드 | 앞면 | 뒷면 |
| --- | --- | --- |
| FC1 | 구문 검증과 의미 검증의 차이? | 자료형·형식 확인과 업무상 값·관계 조건 확인의 차이. |
| FC2 | 이 예제에서 거부 뒤 하는 일? | 정해진 오류 결과를 반환하고 종료. 자동 보정·부분 저장 없음. |
| FC3 | 검증 통과가 뜻하지 않는 것? | 인가·안전한 질의 작성·출력 처리 완료를 뜻하지 않는다. |
| FC4 | 경계 사례를 고르는 기준? | 최소·최대·바깥 값, 다른 자료형, 누락·null, 필드 간 관계를 나누어 본다. |
| FC5 | 입력 형식 통과와 대상별 인가는 같은가? | 아니다. 유효한 ID 형식은 그 문서를 읽을 권한이나 존재를 보장하지 않는다. |
| FC6 | 이 예제의 반환 코드만으로 HTTP 상태를 알 수 있는가? | 아니다. 순수 함수의 교육용 코드다. HTTP 응답 매핑과 요청 경계는 구현·검증하지 않았다. |

<a id="practice"></a>
## 연습과 실습

[practice.ko.json](practice.ko.json)의 10문항과 2실습을 풀고 [answers.ko.md](answers.ko.md)로 근거를 비교한다.

문항 20점과 실습 18점은 교육용 편집 배점이다. 자동 채점·합격선·역량 판정·학습자 evidence 쓰기는 없다.

<a id="ontology"></a>
## 온톨로지와 출제기준 참조

| 후보 | 판·모드 | 물리 PDF 위치 | 연결 수준 | 현재 상태 |
| --- | --- | --- | --- | --- |
| M15 | 2026 필기 | 9쪽 | LEAF | PROPOSED / UNRESOLVED / HOLD |
| M25 | 2027-2029 필기 | 8쪽 | LEAF | PROPOSED / UNRESOLVED / HOLD |

후보 정의·판·근거 위치는 PR31 고정 기록에서 승계했다. 공식 PDF 재취득·재해시·본문 대조는 이번에 수행하지 않았다. 원천 위치 확인은 공식 매핑·출제범위 승인과 다르다.

C14는 설계 DETAIL, C15는 입력데이터 검증 및 표현 LEAF의 미승인 연결이다. C15의 입력 검증 원고를 인가·출력 인코딩·SQL 매개변수화 전체와 동일시하지 않는다. 필기와 실기의 위치·범위를 각각 보존한다.

[짝 모듈](../c14/lesson.ko.md)은 설계 근거와 입력 검증의 역할을 비교하는 보충 링크다. 정식 선수 학습 관계 승인이 아니다.

## 출처와 독자 집필 구분

기술 원천의 관련 절을 읽고 의미를 요약했다. 가상 문서·예약·콜백과 문제·해설·카드·실습은 기존 독자 집필 자료다. 공식 기준 문장·기출문제·논문 그림·문서 예제를 복제하지 않았다. 권리 주체·허가·공개 권한은 아직 확인되지 않았다.

| 기술 자료 | 근거 위치 | 용도 |
| --- | --- | --- |
| [IV1](https://cheatsheetseries.owasp.org/cheatsheets/Input_Validation_Cheat_Sheet.html) | Introduction; Input Validation Strategies; Parse Safely, Then Validate; Structured Data; Common Pitfalls | 제한된 기술 참고 / 공식 매핑 승인 아님 |
| [SEC-OWASP-INPUT](https://cheatsheetseries.owasp.org/cheatsheets/Input_Validation_Cheat_Sheet.html) | Introduction; Input Validation Strategies; Parse Safely, Then Validate; Common Pitfalls | 제한된 기술 참고 / 공식 매핑 승인 아님 |
| [SEC-OWASP-AUTH](https://cheatsheetseries.owasp.org/cheatsheets/Authorization_Cheat_Sheet.html) | Deny by Default; Validate the Permissions on Every Request; Exit Safely when Authorization Checks Fail | 제한된 기술 참고 / 공식 매핑 승인 아님 |
| [SEC-OWASP-ERROR](https://cheatsheetseries.owasp.org/cheatsheets/Error_Handling_Cheat_Sheet.html) | Introduction; Objective; Proposition | 제한된 기술 참고 / 공식 매핑 승인 아님 |

단원·내용 블록·문제·카드·실습별 원본 편집 ID·snapshot 포인터·해시는 [module.json](module.json)과 [source.snapshot.json](source.snapshot.json)에 연결했다. 학습목표 연결은 AI 편집 제안이다.


---

<a id="source-sync-v13"></a>
## 추가 원고: 공유 자료 열람 사례

기존 본문과 과거 실행 표현은 이전 집필 회차 기록으로 보존한다. 아래 내용은 통합 교재 version 13의 기존 추가 원고다. [공유 사례](../document-read-case/lesson.ko.md)의 코드·입력·실행 기록을 참조하며 이 모듈에서 다시 저장하거나 실행 수를 중복 합산하지 않는다.

공유 사례의 수강·배정 조건은 자체 가상 교육 계약이다. 실제 인증·HTTP·운영 DB·저장소 직접 접근·캐시·동시 철회 원자성은 미검증이다. 입력 검증·대상별 인가·질의 매개변수화·출력 인코딩은 별도 통제다.

<a id="source-block-17"></a>
### 통합 사례 4: 본문 입력에서 학습자 ID를 받지 않는다

이번 입력은 이미 파싱된 Python dict이며 document_id 필드 하나만 허용한다. 숫자로 변환하거나 공백을 잘라 문법을 맞춰 주지 않는다. 학습자 ID를 추가한 dict는 BAD_INPUT으로 끝나고 권한 SQL·본문 조회가 모두 0회다. 실제 HTTP JSON 파서·본문 크기 제한을 시험한 것은 아니다.

문서 ID는 길이 8인 str이고 전체가 DOC-[0-9]{4}와 일치해야 한다. 소문자 접두사·정수·뒤 개행·전각 숫자의 경계 입력을 각각 거절했다. 문법을 통과한 DOC-9999도 실제로 존재하거나 허용됐다는 뜻은 아니다.

신뢰된 주체는 함수의 별도 인자로 전달된다. 테스트에서 s1을 인자로 넣은 것은 로그인이나 세션 검증의 실행 근거가 아니다. 제품에서는 그 인자가 어떤 경계에서 나온 것인지 별도로 구현·검증해야 한다.

<a id="source-block-18"></a>
### 실제 입력 경계 사례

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

### 추가 연습문제 Q11

T06에서 입력 dict에 learner_id=s1을 추가했는데 별도 신뢰된 주체는 s2다. 어느 ID로 읽기를 계속하는가?

[정답·해설·평가 기준](answers.ko.md#q11)

<a id="source-card-7"></a>
### 추가 복습 카드

| 앞면 | 뒷면 |
| --- | --- |
| T06에서 입력 dict에 learner_id=s1을 추가했는데 별도 신뢰된 주체는 s2다. 어느 ID로 읽기를 계속하는가? | 어느 ID로도 계속하지 않는다. 추가 필드를 거절해 BAD_INPUT으로 끝나며 권한·본문 호출은 모두 0회다. |

참고: [OWASP — Input Validation Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Input_Validation_Cheat_Sheet.html) — Validate Structured Data; Regular Expressions. 관련 본문만 확인했으며 가상 데이터·코드·문항은 원고의 독자 교육 자료다. 원문 본문·예제는 복제하지 않았다.

현재 배점 제안: 문항 22점 + 실습 18점 = 40점. 기존 EX1·EX2와 루브릭은 보존했다. 합격선·자동 채점·학습자 evidence 쓰기는 없다.

전문가·권리 확인·정식 매핑 승인·운영 공개 HOLD, publishable=false.
