# 프로세스·스케줄링 의미 경계 검토

2026-10-27 Asia/Seoul · 편집 검토 후보 · 의미 동일성·공식 범위·canonical·권리·운영 공개 HOLD

[탐색 안내](README.ko.md) · [원래 ID·관계·목표·원형 포인터](index.json) · [고정 입력](inputs.json)

PR #131의 HEAD `63ecedbfc3f2c35533f157feeb0a8e173929052f`와 #134의 HEAD `f5d920a288fbc645a71acda7daa27aed4d4387cc`를 대조했다. 공통 조상은 프로세스 기초 #127 `e5f66f17749bc5b220d89b4deb9d1fd0cfc9864e`다. #134는 공통 조상 대비 1커밋, #131은 8커밋이다. #131의 1208파일과 #134의 1090파일 중 1068파일은 동일한 mode/type/blob이다. 합집합 1230파일에 경로 충돌·수정·삭제가 없다.

## 프로세스 기초에서 시간표로 읽기

| 비교 | 연결하는 읽기 관점 | 유지할 의미 경계 |
| --- | --- | --- |
| 프로세스 C-PROGRAM/C-INSTANCE ↔ 스케줄링 C-INPUT | 코드 자료와 실행 인스턴스를 나눈 뒤 가상 작업의 도착·요구량을 명시 | 실제 자식 PID·부모 PID·종료 관찰은 가상 작업 이름·알려진 CPU 요구량의 측정 근거가 아니다. PID는 영구 업무 키가 아니다. |
| 프로세스 C-STATE ↔ 스케줄링 C-POLICY | 준비 상태에서 선택되거나 선점 뒤 준비로 돌아가는 사건을 시간표 읽기의 배경으로 활용 | 프로세스 단원은 시간값 없는 사건 모형과 실제 자식 관찰을 분리한다. 스케줄링은 단일 CPU·입출력 없음·전환 비용0 모형이다. 전자의 입출력 대기 사건을 후자의 CPU 대기시간과 같은 양으로 합치지 않는다. |
| 프로세스 C-OBSERVATION ↔ 스케줄링 C-SCOPE | 확인한 결과와 확인하지 않은 주장을 나눔 | 종료0/7 관찰은 정책 성능·커널 상태·현실 업무 성공·학습 성취 증거가 아니다. 계산 PASS도 실제 OS 관찰이 아니다. |

위 행들은 편집 비교 설명이다. 새 의미 관계·새 안정 ID를 만들지 않았으며 `prerequisiteOf`, `broader`, `sameAs`를 저장하지 않았다. 원래 parentBinding의 `COMPANION_TOPIC_NOT_OFFICIAL_PREREQUISITE`와 parentPackageId·parentPackagePath·SHA-256을 그대로 참조한다. 권장 읽기 순서가 공식 선수 관계나 개념의 동일성이라는 결론을 내리지 않는다.

## 기존 문맥 후보 4건

모든 후보의 원래 방향은 스케줄링 개념 → 대상 목표/개념이다. [원본 후보](../../drafts/info-process-industrial-engineer/scheduling-basics/concept-connections.json)와 [원본 source-review](../../drafts/info-process-industrial-engineer/scheduling-basics/source-review.json)의 JSON Pointer·선택값 해시·entityIdField를 보존했다. 원본 후보를 복사해 표시하는 것은 새 후보 생성이나 승인 건수 증가가 아니다.

| 원래 source | 원래 target / 종류 | 검토 후보와 반례 |
| --- | --- | --- |
| C-INPUT `editorial:concept:3fc3f569-0ced-5090-a309-d5c9cffa6b5e` | C-INSTANCE `editorial:concept:37531393-db48-5e28-aa9e-90e9e7fdc8b0` / concept | DIFFERENT_DOMAIN_CONTEXT 유지. 가상 작업 A는 모형 입력 이름이며 실행 때마다 달라질 수 있는 실제 PID가 아니다. 알려진 burst 값을 실제 CPU 사용량으로 바꿀 근거가 없다. |
| C-POLICY `editorial:concept:cda97af6-e3f5-563b-a102-ed31e1eb0259` | C06 LO1 `editorial:objective:83d4e637-a83b-5599-b01a-9d25363741fb` / objective | “FIFO를 설명한다”는 자료구조 목표를 참조한다. 큐에서 먼저 꺼내는 규칙만으로 CPU 완료·선점·퀀텀 경계를 설명할 수 없다. RR에서는 미완료 작업이 재삽입된다. 목표를 concept로 재발급하거나 FIFO=FCFS=RR로 합치지 않는다. |
| C-METRIC `editorial:concept:da8ff925-11eb-594f-94f0-4ee00d67b4b9` | C01 LO4 `editorial:objective:a7518683-42a0-5c1b-9906-7f4a80b0b47c` / objective | DIFFERENT_MEASUREMENT_CONTEXT 유지. 원래 문구는 “가상 자료의 평균·최근접 순위 p95·오류율을 계산하고 측정 조건과 목표 요구를 구분한다.” 실제 API/DB/화면의 측정 경계를 다루지만 실제 수집 완료를 뜻하지 않는다. 스케줄링 응답=첫 CPU 실행-도착이며 p95·오류율 계산 목표와 같지 않다. 스케줄링 M1의 평균 응답 개선과 평균 대기 악화도 서로 다른 지표다. |
| C-SCOPE `editorial:concept:5b3baa31-7b36-5151-be60-7b9279eb6773` | S-EVIDENCE-SCOPE `editorial:concept:6ce5ba0e-9cbe-513f-a4ae-2ad40e13f4e2` / concept | SHARED_EVIDENCE_PRACTICE_CANDIDATE 유지. 관찰·계획·계산의 범위를 구분하는 공통 관점은 있으나 단원 범위와 원래 개념 정의의 동일성은 별도 전문가 판단이다. 같은 문구만으로 canonical related나 sameAs를 승인하지 않는다. |

`relatedEditorialContext`는 기존 편집 참조 어휘다. canonical 관계 계약의 `related`는 concept→concept이며 대칭 조회/export 정책을 가진다. 목표를 대상으로 하는 위 두 참조를 이 어휘로 바꾸거나 역관계를 저장하지 않는다. 새 relation type 등록·confidence·valid-time·검토자 값을 꾸며 canonical DTO를 만들지 않는다.

## 학습목표·문항·해설의 연결

스케줄링 기존 LO1–LO4 안정 ID 4개와 125내부 관계를 재사용한다. 각 목표의 본문·문항·카드·실습, 문항의 해설 경로를 원래 방향으로 확인한다. 개념에서 문항을 찾는 화면/도구용 색인은 들어오는 `usesConcept`를 조회하고, 그 문항에서 나가는 `targetsObjective`·`hasExplanation`을 따라간다. 조회를 위해 역방향 관계를 생성하지 않는다. 원래 목표/개념을 재발급하지 않으며 목표 경로 존재를 성취 판정으로 사용하지 않는다.

C06/C01 목표는 정보처리기사 후보 모듈의 원래 참조다. 정보처리산업기사 독자에게 편집 문맥으로 제안할 뿐 목표의 과정 소속, 공식 범위·배점·난도·평가 동일성을 전용하지 않는다. S-EVIDENCE-SCOPE의 기존 1회 재사용은 #131의 집계대로 유지한다.

7독립 패키지/250편집 엔티티/816내부 관계/26목표 경로를 유지하며 스케줄링은 별도 보충38엔티티/125관계/4경로다. 범위 내 고유 ID는346+38=384개이고 저장소 전체 자산 수·승인 개념 수·과정 완성도는 아니다. 원래 `packageId` 필드명은 보충 식별자를 보존하기 위해 유지하며 독립 패키지 집계 근거로 사용하지 않는다.

## 근거·검증·남은 판단

기존 원고·답·해설·locator·참고문헌·권리 기록·실행 receipt·schema·검증기와 source-review의 원본 근거를 보존한다. OSTEP/Python 외부 원문을 이번에 새로 열람·권리 확인했다고 주장하지 않는다. 고정 교재47판의 raw 재추출도 새로 수행하지 않는다. 링크와 기존 출처 기록은 전재권이나 최신 공식 출제범위를 승인하는 증거가 아니다.

구조 검사에는 실제 JSON Schema Draft202012 엔진과 고정 의존성을 사용한다. JSON 검증과 읽기 경로 검증은 RDF 파싱이나 SHACL 실행이 아니다. 고정 입력에는 실행 가능한 `.ttl` shapes가 없고 SHACL_VALIDATION_PLAN.md는 계획이므로 RDF/SHACL은 NOT_RUN으로 남긴다. 기존 runtime DTO·운영 projection에 미승인 편집 엔티티를 투입하지 않는다.

전문가 검토자·판정은 null이다. 의미 동일성·공식 기준 판/세부 항목·canonical 승인·권리 확인·운영 공개는 HOLD, rightsStatus=UNKNOWN, publishable=false다. canonical/학습 evidence 쓰기0. 원격 CI·제품·브라우저·운영 DB·실제 커널 측정·학습자 성취는 각 실제 실행 범위를 벗어나 PASS로 표시하지 않는다.
