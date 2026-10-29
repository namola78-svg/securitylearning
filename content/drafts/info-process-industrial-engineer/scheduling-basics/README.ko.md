# CPU 스케줄링 보충 단원 검토

[본문·문제·카드·실습](lesson.ko.md) · [정답·해설](answers.ko.md) · [문항 구조](practice.ko.json) · [편집 그래프](learning-supplement.json)

정보처리산업기사 독자용 편집 제안이다. 목표4개·본문4절·문제6개/답안 기준18개·해설6개·카드4개·실습1개를38개 엔티티/125개 내부 PROPOSED 관계로 연결했다. 별도 문맥 후보4건과 엔티티별 권리 기록38개도 유지한다.

기반 분기의5패키지/196엔티티/607관계, SELECT37엔티티/111관계, 프로세스 보충38엔티티/120관계 및 JOIN 원형·과거 검토는 변경하지 않는다. 새38개는 별도 보충 집계이며 새 과정 패키지나 과정 완성 증가로 세지 않는다. [학습 경로 V2](../../../INFO_PROCESS_INDUSTRIAL_STUDY_PATH_20261026_V2.md)는 편집 순서 제안이지 공식 선수 관계가 아니다.

## 재사용과 새 범위

고정 PR #127 `e5f66f17749bc5b220d89b4deb9d1fd0cfc9864e`의17모듈·C06 큐·C01 측정 경계·프로세스 기초를 읽었다. 큐는 FIFO 연산, 프로세스 단원은 시간값 없는 상태 전이와 자식 PID/종료 관찰이다. 새 단원은 가상 도착/CPU량과 시간표·지표를 계산한다. 기존 원고·질문·실습을 새로 집필한 수에 넣지 않는다.

고정 교재47판의 스케줄·퀀텀·반환 시간·대기 시간·CPU 검색에서1곳(C01 측정 경계)을 확인했으며 독립 스케줄링 단원은 식별하지 못했다. 이는 최신 교재나 저장소 외부 원고가 없다는 뜻이 아니다. [source-review](source-review.json)는22개 저장소 입력의 두 해시와17모듈 목록·목표/개념4개 원형을 고정한다. CI에는 교재 전체 raw가 없어 전체 교재 재추출은 NOT_RUN이다.

[문맥 후보4건](concept-connections.json)은 가상 작업/실제 프로세스 식별, CPU 선택/FIFO 자료구조 목표, 가상 첫 실행/실제 응답 측정 목표, 검증 범위의 원형을 구분한다. 목표와 개념은 다른 종류다. 후보는 공식 동일성·과정 동등성·실제 커널 정책 승인이 아니다.

## 가정과 확인할 결과

입력3묶음×정책2개=모형 시간표6건이다. 단일 CPU, 입출력 없음, 전환 비용0, 알려진 양의 CPU 요구량, 정수 가상 단위, 같은 도착 시점은 입력 순서라는 가정을 사용한다. RR은 퀀텀2를 쓰며 구간 끝까지의 도착을 미완료 작업 재삽입보다 먼저 넣는다. 이 경계 규칙은 자체 계약이다.

- M1: 같은 도착·서로 다른 요구량. RR의 평균 응답은 작지만 평균 대기는 더 큰 반례.
- M2: 초기 유휴와 늦은 도착. 완료 시점에서 도착을 빼는 계산 확인.
- M3: 퀀텀 끝 도착. 새 작업과 미완료 작업의 재삽입 순서 확인.

[model-cases.json](model-cases.json)의 예상 시간표·첫 실행/완료 끝점은 구현 함수를 호출하지 않고 먼저 작성했다. [실행기](verify_model.py)는 전체 시간표·작업별 지표·분수 평균과 대조하고 CPU 요구량 보존, 도착 전 실행 없음, 구간 연속성, 시간/지표 수식을 별도로 검사한다. [정책 모형](scheduler_model.py)은 입력을 바꾸지 않는다. 자식 실행·실시간 대기·커널 정책 변경·성능 측정은 하지 않는다.

반환=완료-도착, 응답=첫 CPU 실행-도착이다. 대기=반환-CPU 요구량은 입출력 등이 없는 이번 모형의 전제를 함께 적는다. 지표의 응답을 API/DB/화면 지연이나 ms 측정값으로 바꾸지 않는다. 평균은 정확한 Fraction 문자열로 나타내며 조기 반올림을 하지 않는다.

## 검사와 제한

별도 제안 스키마로 supplement/practice/modelCases 3문서를 검사한다. 기존 entity/relation/rights/question/exercise/locator 정의6개를 원형으로 재사용하며 기존 공통 schema/runtime DTO를 바꾸지 않는다. 기존 hash lock·Draft202012Validator를 쓰고 외부 schema retrieval을 차단한다.

목표→본문/문제/카드/실습, 문제→해설, 개념/합성 사례/기술 참고 연결, ID·관계 종류/방향·원형·권리/공개 HOLD·본문/답안·로컬 링크를 검사한다. 모델 계산 PASS는 의미 검토·교육 효과·공식 범위·실제 OS 정책 승인이나 학습자 채점이 아니다. 이전 단원의 실제 자식 관찰과도 다른 근거다. 새38ID는 기존 작성271ID 및 재사용 JOIN ID와 충돌하지 않는다.

- [현재 모형 실행 기록](execution.receipt.json)
- [새 단원 QA](validation.json)
- [새 회귀](../../../validation/evidence/scheduling-basics/new-unit-tests.txt)
- [보존 회귀](../../../validation/evidence/scheduling-basics/preserved-unit-tests.txt)
- [기존 필수 검사](../../../validation/evidence/scheduling-basics/combined-gates.json)
- [검증 요약](../../../validation/evidence/scheduling-basics/validation-summary.json)

재현:
```bash
python content/drafts/info-process-industrial-engineer/scheduling-basics/verify_model.py
python scripts/scheduling_basics_review.py
python -m unittest discover -s tests -p 'test_scheduling_basics.py' -v
```

OSTEP 저자 공개 PDF 관찰 판1.10의 해당 절과 Python fractions 공식 문서(페이지 표기3.12.15)를2026-10-26에 한정 조회했다. 실행 Python 판은 receipt에 따로 기록한다. 원문 예제 수치·그림·문제·실행기를 복제하지 않고 자체 입력·시간표·문항·해설·코드를 작성했다. 문서 바이트 SHA·재배포 권리·독자 원고 권리 승인은 미확인이다.

정보처리산업기사 공식 기준 판·세부 항목은 미확정이며 정보처리기사 범위·배점·난도·공식 선수 관계를 가져오지 않는다. 관계 PROPOSED·canonicalId/canonicalRelationId=null·officialMappings=[]·전문가/공식 매핑/권리 승인/공개 HOLD·rightsStatus=UNKNOWN·publishable=false. 점수·합격선·자동 학습자 채점·성취 판정·canonical/학습 evidence 쓰기는 없다. 기존 V1–V5·읽기 경로·원형·검증 기록을 보존하고 원격 CI는 Draft PR에 로컬 결과와 구분해 기록한다.
