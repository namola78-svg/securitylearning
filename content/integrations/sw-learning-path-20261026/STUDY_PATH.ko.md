# SW보안약점진단원 학습 경로 — TA07·워크북·TD07

두 독립 패키지와 기존 보고서 워크북을 함께 읽는 편집 안내다. 순서는 공식 선수 관계·수료 기준이 아니다. 내부 program 분류와 기존 ID·원고·검증 근거를 보존한다.

## 읽고 작성할 순서

1. [현재 주체와 D7 read 권한 구분](../../drafts/sw-weakness/object-authorization/lesson.ko.md)
2. [원본·합성 관찰·미실행을 나눈 보고서 작성](../../drafts/sw-weakness/object-authorization/report-workbook/workbook.ko.md)
3. [업로드 메타데이터의 정확한 자료형·경계 구분](../../drafts/sw-weakness/upload-metadata/lesson.ko.md)
4. [두 단원의 판정 범위를 아래 비교표로 점검](STUDY_PATH.ko.md)

[TA07 문제·실습](../../drafts/sw-weakness/object-authorization/practice.ko.json) · [TA07 카드](../../drafts/sw-weakness/object-authorization/flashcards.ko.json) · [TD07 문제·실습](../../drafts/sw-weakness/upload-metadata/practice.ko.json) · [TD07 카드](../../drafts/sw-weakness/upload-metadata/flashcards.ko.json) · [기존7패키지 탐색 V7](../../bridges/handbook-v47/PACKAGES_V7.ko.md)

## 서로 다른 판정을 한 결과로 합치지 않기

| 구분 | TA07 객체별 인가 | TD07 메타데이터 계약 |
| --- | --- | --- |
| 질문 | 현재 주체가 D7에 read를 할 수 있는가? | .pdf 문자열과 size 값이 명시한 계약을 만족하는가? |
| 근거 | 신뢰된 세션·현재 소유권 또는 검토자 배정이라는 합성 가정 | 확장자 문자열 .pdf·bool 제외 정확한 int·1~1048576 포함 |
| 허용의 뜻 | 가상 모델의 해당 대상 read 허용 | 메타데이터 계약 통과 |
| 별도 미평가 | 업로드 인가·실제 파일 내용 안전성 | 업로드 인가·실제 파일 내용 안전성 |
| 실제 환경 | 실제 인증/HTTP/DB·동시 철회·캐시 NOT_RUN | 실제 업로드/저장/다운로드·파일 내용/악성·업로드 인가 NOT_RUN |

G1의 문서 읽기 허용은 업로드 행위 허가가 아니다. G4의 읽기 거절은 파일이 악성이라는 판정이 아니다. P1의 메타데이터 통과도 파일 안전성·업로드 주체 권한을 확인하지 않는다. P2의 크기 거절은 악성 판정이 아니다. P4의 true를1로 바꾸어 읽으면 원래 계약의 자료형을 잃는다.

## 기존 기록에서 읽은 비교 사례

이 표는 부모 receipt를 읽은 과거 합성 관찰이다. 이 안내의 검증기는 교육 모델을 실행하지 않는다. 원본 TA07·TD07 사례는 미실행 상태를 유지한다.

| 사례 | 기존 합성 관찰 | 원본 상태 | 허용하지 않는 확대 해석 |
| --- | --- | --- | --- |
| G1 | ALLOW / bodyLoads=1 | NOT_RUN | D7 read 판정을 업로드 허가나 파일 내용 안전성으로 전용하지 않는다. |
| G2 | ALLOW / bodyLoads=1 | NOT_RUN | D7 read 판정을 업로드 허가나 파일 내용 안전성으로 전용하지 않는다. |
| G3 | DENY / bodyLoads=0 | NOT_RUN | D7 read 판정을 업로드 허가나 파일 내용 안전성으로 전용하지 않는다. |
| G4 | DENY / bodyLoads=0 | NOT_RUN | D7 read 판정을 업로드 허가나 파일 내용 안전성으로 전용하지 않는다. |
| P1 | size=1048576 / ALLOW / METADATA_ALLOW | AUTHOR_EXPECTATION_NOT_EXECUTED | 메타데이터 ALLOW/REJECT를 파일 내용 안전·악성·업로드 인가 판정으로 전용하지 않는다. |
| P2 | size=1048577 / REJECT / SIZE_RANGE | AUTHOR_EXPECTATION_NOT_EXECUTED | 메타데이터 ALLOW/REJECT를 파일 내용 안전·악성·업로드 인가 판정으로 전용하지 않는다. |
| P3 | size="100" / REJECT / SIZE_TYPE | AUTHOR_EXPECTATION_NOT_EXECUTED | 메타데이터 ALLOW/REJECT를 파일 내용 안전·악성·업로드 인가 판정으로 전용하지 않는다. |
| P4 | size=true / REJECT / SIZE_TYPE | AUTHOR_EXPECTATION_NOT_EXECUTED | 메타데이터 ALLOW/REJECT를 파일 내용 안전·악성·업로드 인가 판정으로 전용하지 않는다. |

## 철회와 소유권 중첩

같은 reviewer7/D7의 직렬 모델 기록은 ALLOW→DENY다. owner7/D7은 검토자 배정을 철회해도 소유권이 남아 ALLOW→ALLOW다. G4 거절은 현재 소유권도 배정도 없다는 전제에서 읽는다. 이 기록은 동시 철회·캐시 일관성이나 업로드 인가를 보장하지 않는다.

## 원형 개념과 ID

아래는 기존 정의의 재사용 안내다. 두 단원의 개념을 sameAs·정식 계층·선수·새 의미 후보로 연결하지 않는다.

| 기존 편집 개념 | 정의 |
| --- | --- |
| 소프트웨어 보안 설계 (`editorial:concept:d33736c2-1e2a-5097-809b-58ea1e93c06f`) | 자산·보안 요구·위험에 대응하는 구성과 데이터 흐름의 보호 방식을 결정하는 활동. |
| 대상별 인가 (`editorial:concept:896e3d6a-e30f-5e5c-80e3-8b9bd952b710`) | 신뢰된 주체가 특정 대상에 특정 행위를 할 수 있는지 현재 조건으로 판단하는 과정. |
| 검증 근거의 범위 (`editorial:concept:6ce5ba0e-9cbe-513f-a4ae-2ad40e13f4e2`) | 실행·관찰·계획의 상태와 적용 환경을 구분해 확인한 주장과 미검증 주장을 나누는 개념. |
| 입력값 검증 (`editorial:concept:cce87c1e-fe69-58ce-bafc-5030f995eee7`) | 데이터를 사용하기 전에 형식·자료형 및 업무 의미의 조건을 확인하는 통제. |
| 입력 구문 검증 (`editorial:concept:23adb81c-ba65-5d0d-9427-984a1b1a0de9`) | 필드·형식·자료형 등 입력의 구문 조건을 확인하는 검증. |
| 입력 업무 규칙 검증 (`editorial:concept:a6f0fb5d-98af-530e-a37d-4b3f91d8b393`) | 구문을 통과한 입력이 정해진 업무 의미·범위·상호 조건에 맞는지 확인하는 검증. |

## 보고서에 남길 구분

대상과 행위 → 현재 주체/권한 조건 → 입력 계약의 조건 → 코드에서 보이는 사실 → 해당 합성 모델의 관찰 → 실제 파일/서비스/인가의 미실행 범위 순서로 적는다. TA07 워크북의 빈 답안과 관찰 칸은 학습자가 작성하기 전까지 미기록 상태다. 예시 답안을 학습자 수행·점수로 저장하지 않는다.

이 통합으로 새 패키지·문항·온톨로지 엔티티가 늘지 않는다. 기존7패키지/250편집 엔티티/816내부 관계/26목표 경로 중 SW는2패키지/54엔티티/209관계/5목표다. 패키지 보유 과정6·전체 완성 과정0·정보처리기사 후보17모듈 집계를 유지한다.

[통합 범위·재현](README.ko.md) · [기계 판독 경로](index.json) · [고정 부모/보존](lineage.json) · [이번 검증](validation.json)

공식 매핑·canonical ID·전문가·권리 확인·공개 HOLD, 권리 UNKNOWN·검토자/판정=null·publishable=false.
