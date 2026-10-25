# 프로그램과 프로세스 — 같은 파일의 두 실행을 나누어 읽기

<a id="lesson"></a>
2026-10-26 Asia/Seoul · 정보처리산업기사 편집 보충 원고 · draft-1 · 공식 매핑/전문가/권리 승인/공개 HOLD

운영체제 기초의 새 보충 단원이다. SQL 단원의 공식 후속·선수 관계를 뜻하지 않는다. 기존 셸·큐 원고는 범위를 비교하는 읽기 자료로 두고, 프로그램/인스턴스·상태 모형·직접 만든 자식 관찰을 이 단원에서 별도로 구성했다.

## 학습목표

- LO1: 저장된 프로그램과 실행 중인 프로세스 인스턴스를 구분한다.
- LO2: 선언한 사건 모형에서 준비·실행·대기·종료 상태와 허용 전이를 추적한다.
- LO3: 직접 만든 두 자식 프로세스의 PID·부모 PID·종료 코드를 비교한다.
- LO4: 모형 계산·현재 환경 관찰·CPU 동시 실행·실제 업무/공식 승인을 구분한다.

<a id="b1"></a>
## B1. 프로그램 파일과 실행 인스턴스를 나눈다

가상의 보고서 도구 코드 파일을 alpha 요청과 beta 요청에 각각 실행한다고 하자. 저장된 코드는 설명서처럼 실행할 내용을 담고 있고, 프로세스는 실제로 그 내용을 수행하는 실행 인스턴스다. 같은 파일이라는 이유로 두 실행을 한 개로 합치지 않는다. 이 단원은 자체 Python 파일 하나로 만든 자식 둘만 관찰한다. 실제 기관의 보고서나 장비는 사용하지 않는다.

검증기 자신도 부모 프로세스로 실행된다. 따라서 “자식2개”와 “이 실습의 부모·자식3개”는 범위를 달리한 수다. 시스템 전체 프로세스 수는 조사하지 않는다. Python 인터프리터와 스크립트 파일의 구분도 남긴다. 여기서 같은 프로그램이라는 말은 같은 child_program.py를 같은 Python 실행기로 지정한 실습 계약이지 파일 하나가 독립 실행 바이너리라는 뜻이 아니다.


<a id="b2"></a>
## B2. 실행 가능과 입출력 대기를 사건으로 구분한다

상태 읽기에는 자체 모형을 쓴다. READY는 실행할 수 있으나 아직 선택되지 않은 상태, RUNNING은 CPU에서 명령을 수행하는 상태, WAITING은 입출력 완료 조건을 기다리는 상태로 정의한다. 여기에 TERMINATED를 활동 종료 표식으로 더했다. 특정 OS의 모든 상태·표기·커널 자료구조를 구현한 것은 아니다.

dispatch는 READY→RUNNING, preempt는 RUNNING→READY, start_io는 RUNNING→WAITING, io_complete는 WAITING→READY, finish는 RUNNING→TERMINATED다. 입출력 완료가 실행 선택을 대신하지 않는다. 이 모형의 선점은 입출력 대기가 아니다. 경과 시간·우선순위·큐 정책·병렬 CPU는 계산하지 않는다.


<a id="b3"></a>
## B3. 현재 자식의 식별과 종료 결과를 관찰한다

P1/P2는 같은 파일을 지정해 만들고 입력을 주기 전에 두 Popen 객체의 poll()이 None인지 확인한다. 이는 그 시점에 종료가 확인되지 않았다는 뜻이며 두 자식이 모두 CPU를 쓰고 있다는 관찰이 아니다. 그 뒤 각각 JSON 요청을 보내 자식이 보고한 PID·부모 PID를 Popen.pid·검증기 PID와 대조한다.

PID 숫자는 실행할 때마다 달라진다. 이 실습의 같은 부모 아래 살아 있는 두 자식을 구분한 결과를 영구 장비 코드나 모든 환경의 전역 유일 식별자로 쓰지 않는다. P1에는 종료0, P2에는 의도한 종료7을 요청한다. P2의7만 보고 생성 실패라 할 수 없고 다른 프로그램의7에 같은 뜻을 부여하지 않는다.


<a id="b4"></a>
## B4. 모형 계산·현재 관찰·미확인 주장을 나눈다

모형 T1–T3의 결과와 실제 자식 P1/P2의 결과는 receipt에서 다른 목록에 기록한다. 모형 PASS는 선언 규칙과 예상 목록의 일치다. 자식 PASS는 이 환경에서의 PID·부모·종료 계약 대조다. 모형을 커널 상태 추적으로, 종료 값을 현실 업무 완료로 바꾸지 않는다.

현재 실행기의 통신 대기는 자식마다 timeout을 적용하고 오류 때도 자신이 만든 자식만 정리한다. 프로세스 생성 API 호출 자체에는 별도의 시간 보장이 없으므로 전체 작업은 CI의 제한도 적용한다. Windows·WSL·다른 OS, 실제 스케줄러 정책·성능·동시 CPU 실행·프로세스 보안 격리·학습자 제출·성취는 이 로컬 결과로 검증하지 않았다.

## 이 단원에서 선언한 전이

```mermaid
stateDiagram-v2
    READY --> RUNNING: dispatch
    RUNNING --> READY: preempt
    RUNNING --> WAITING: start_io
    WAITING --> READY: io_complete
    RUNNING --> TERMINATED: finish
```

그림은 교육 모형이며 관찰한 커널 상태 그림이 아니다. T3처럼 선언하지 않은 전이는 거부하고 직전 상태를 남긴다.

## 세 모형 사례와 예측표

<a id="t1"></a>
### T1

초기: `READY` · 사건: `["dispatch", "start_io", "io_complete", "dispatch", "finish"]`

예상: `{"accepted": true, "states": ["READY", "RUNNING", "WAITING", "READY", "RUNNING", "TERMINATED"], "rejectedEventIndex": null, "error": null}`

<a id="t2"></a>
### T2

초기: `READY` · 사건: `["dispatch", "preempt", "dispatch", "finish"]`

예상: `{"accepted": true, "states": ["READY", "RUNNING", "READY", "RUNNING", "TERMINATED"], "rejectedEventIndex": null, "error": null}`

<a id="t3"></a>
### T3

초기: `WAITING` · 사건: `["dispatch"]`

예상: `{"accepted": false, "states": ["WAITING"], "rejectedEventIndex": 0, "error": "NO_TRANSITION"}`

## 두 자식 관찰 계약

| 사례 | 요청 label | 지정 종료 값 | PID·부모 비교 |
| --- | --- | --- | --- |
| P1 | alpha | 0 | 실제 출력 PID=Popen.pid, 부모 PID=현재 검증기 PID |
| P2 | beta | 7 | P1과 다른 자식 PID, 같은 검증기 부모 |

<a id="p1"></a><a id="p2"></a>
PID의 고정 정답 숫자는 없다. 두 자식의 입력 전 미종료 확인과 각각의 출력·종료 관찰을 기록한다. 정리 뒤 남은 자식0개를 확인한다. 특정 시간 순서나 CPU 겹침은 예측하지 않는다.

## 확인 문제

<a id="q1"></a>
### Q1

같은 child_program.py를 P1과 P2로 두 번 실행했다. 관찰 대상 자식은 프로그램 파일 몇 개와 프로세스 몇 개인가? 부모 검증기도 세려면 어떻게 구분하는가?

<a id="q2"></a>
### Q2

READY와 WAITING은 둘 다 지금 CPU에서 실행하지 않는다는 점만 보면 비슷하다. 이 모형에서 다음 실행을 위해 각각 무엇이 필요한가?

<a id="q3"></a>
### Q3

T1의 사건 dispatch → start_io → io_complete → dispatch → finish를 따라 초기 상태까지6개 상태를 적어라. io_complete 직후를 RUNNING으로 적어도 되는가?

<a id="q4"></a>
### Q4

T2의 preempt 뒤 상태와 T1의 start_io 뒤 상태가 같은가? T3처럼 WAITING에서 dispatch를 바로 적용하면 어떻게 되는가?

<a id="q5"></a>
### Q5

P2가 자신의 PID를 출력하고 종료 코드7을 반환했다. 프로세스 생성 자체가 실패했다는 뜻인가? P1의 종료0은 실제 장비 점검 완료를 뜻하는가?

<a id="q6"></a>
### Q6

두 Popen.poll() 결과가 None이고 모형 T1/T2가 통과했다. 두 자식이 같은 순간 CPU에서 실행됐거나 실제 OS가 FIFO 스케줄링을 했다는 결론을 낼 수 있는가?

[정답·해설](answers.ko.md) · [문항·비교 기준](practice.ko.json)

## 플래시카드

<a id="fc1"></a>
### FC1. 프로그램 파일 하나면 프로세스도 하나인가?

아니다. 같은 코드 파일을 여러 실행 인스턴스로 시작할 수 있다.

<a id="fc2"></a>
### FC2. 입출력 완료 직후 이 모형의 상태는?

READY다. 실제 실행 선택 dispatch를 별도 사건으로 둔다.

<a id="fc3"></a>
### FC3. PID를 영구 업무 키로 써도 되는가?

이번 실행 환경·시점에서의 식별 관찰과 영구 업무 식별 규칙을 구분해야 한다.

<a id="fc4"></a>
### FC4. 종료 코드0이면 현실 업무도 완료인가?

프로그램이 정한 결과와 실제 업무 완료·인가·공식 승인에 필요한 근거는 별개다.

<a id="exercise"></a>
## EX1. 두 자식 관찰과 세 상태 모형을 분리해 기록하기

먼저 T1–T3의 상태·거부 지점을 예측하고 두 자식의 파일/PID/부모/종료 관찰을 별도 표에 기록한다. python verify_lab.py로 확인하되 실제 커널 상태·CPU 동시 실행을 보았다고 적지 않는다.

1. [입력·예상 목록](lab-cases.json)에서 T1–T3를 손으로 추적한다.
2. P1/P2에서 고정할 값(label·종료 계약)과 실행마다 달라지는 값(PID)을 나눈다.
3. 이 폴더에서 `python verify_lab.py`를 실행한다. 모형과 자식 관찰 목록을 각각 비교한다.
4. 실제 실행하지 않았다면 자신의 관찰 칸은 NOT_RUN으로 남긴다. 제공 receipt는 작성 환경의 관찰이며 학습자 완료 기록이 아니다.
5. 예상 / 모형 결과 / 실제 자식 관찰 / 정리 여부 / 미확인 주장 순서로 기록한다.

점수·합격선·자동 채점·학습 evidence 쓰기는 없다. 모델은 운영체제·스케줄러 구현이 아니며 실습 코드는 자신이 만든 자식 두 개만 대상으로 한다.

## 기존 개념과의 연결

셸 파일과 해석기의 구분은 기존 C12의 문맥으로, FIFO 큐는 기존 C06의 자료구조 문맥으로 남긴다. READY를 실제 FIFO 큐 동작의 증거로 삼지 않는다. PID와 장비 키는 식별 범위가 다르며 개념 동일성으로 합치지 않는다. [공통 관점과 구분 후보4건](concept-connections.json)에 원형 정의/목표·포인터·값 해시와 PROPOSED 상태를 기록했다.

[편집 보충 그래프](learning-supplement.json) · [중복 집필 검토](source-review.json) · [실행 기록](execution.receipt.json)

## 기술 참고와 검토 상태

- [OSTEP: The Abstraction: The Process](https://pages.cs.wisc.edu/~remzi/OSTEP/cpu-intro.pdf): Chapter4 §4.1 and §4.4 · Observed PDF footer VERSION 1.10, copyright 2008–23; read 2026-10-26
- [Python subprocess 공식 문서](https://docs.python.org/3.12/library/subprocess.html): Popen, poll, communicate(timeout), returncode · Python3.12 documentation page reports3.12.15; runtime separately recorded
- [Python os 공식 문서](https://docs.python.org/3.12/library/os.html): os.getpid and os.getppid · Python3.12 documentation page reports3.12.15; runtime separately recorded

OSTEP는 프로그램/프로세스와 단순 상태 의미만 한정 참고했다. 사례·사건열·문항·해설·코드는 독자 작성했으며 책의 그림·연습문제·실행기를 복제하지 않았다. 원문 문서의 바이트 SHA·재배포 권리는 미확인이다. Python 문서 판과 실제 실행 Python 판을 구분한다.

정보처리산업기사 공식 기준의 판·세부 항목은 미확정이다. 정보처리기사 공식 범위·배점·난도·공식 선수 관계를 전용하지 않는다. 관계 PROPOSED·canonicalId/canonicalRelationId=null·officialMappings=[]·전문가/공식 매핑/권리 승인/공개 HOLD·rightsStatus=UNKNOWN·publishable=false.
