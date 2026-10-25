# 큐: 먼저 넣은 값부터 꺼내기

모듈 `editorial:20261024:queue:1` / 원고 개정 draft-2 / C06 정의 draft-1 / ko-KR

정보처리기사 · 전문가 검토 HOLD · 권리 UNKNOWN/확인 HOLD · 정식 온톨로지·매핑 승인 HOLD · 운영 공개 HOLD

기존 원고와 통합 교재를 재사용한 저장소용 편집본이다. 기존 편집용 ID를 보존했으며 신규 단원이나 공식 기출문항으로 집계하지 않는다.

<a id="objectives"></a>
## 학습목표

- LO1: FIFO를 설명한다.
- LO2: enqueue·dequeue·front의 결과를 추적한다.
- LO3: 일반 큐와 다른 처리 규칙을 구분한다.

도구 없이 반환값과 논리적 상태를 적는 입문 연습이다. 실제 프로그램 실행·성능·메모리 배치의 관측 결과가 아니다.

<a id="concept"></a>
## 개념 설명

### 추가는 뒤, 제거는 앞

큐에서는 먼저 들어온 항목이 먼저 제거된다. 이를 FIFO라고 한다. 이 단원의 enqueue는 뒤에 항목을 넣고, dequeue는 앞 항목을 제거해 반환한다. front는 앞 값을 읽기만 하는 연산으로 정한다.

### 새로 들어와도 앞선 항목을 추월하지 않는다

가상 접수 A, B가 대기하는 중 A를 꺼내고 C를 넣으면 남은 순서는 B, C다. 다음에 꺼내는 값은 B다. 이 예제는 도착 순서만 사용한다. 중요도나 마감 시각에 따라 순서를 바꾸고 싶다면 다른 규칙을 별도로 정의해야 한다.

### 큐 개념과 서비스 보장을 구분한다

FIFO를 안다고 메시지 전달 횟수, 재시도, 서버 간 순서 보장을 알 수 있는 것은 아니다. 이 원고는 단일 큐의 연산 순서만 다룬다. 빈 큐의 dequeue와 front는 예제 계약상 ERROR를 반환하고 상태를 유지한다.

<a id="example"></a>
## 자체 작성 추적: 왼쪽은 front, 오른쪽은 rear

| 연산 | 반환값 | 연산 뒤 상태 |
| --- | --- | --- |
| enqueue(A) | 없음 | [A] |
| enqueue(B) | 없음 | [A, B] |
| dequeue() | A | [B] |
| enqueue(C) | 없음 | [B, C] |
| front() | B | [B, C] |
| dequeue() | B | [C] |
| dequeue() | C | [] |

배열 인덱스나 원형 버퍼의 내부 위치를 의미하지 않는 논리적 순서다.

### 이 예제의 계약과 일반 개념을 구분하기

ERROR·없음은 이 원고의 표시용 결과다. ERROR는 문자열 데이터와 혼동하지 않는 오류 표기로 읽는다. 실제 API의 예외·반환 형식을 정하는 규격이 아니다. 표는 한 연산씩 순서대로 수행한 논리적 상태이며 물리적 메모리 이동이나 스레드 안전성을 증명하지 않는다.

## 혼동하기 쉬운 점

- 최근에 넣은 항목을 먼저 꺼내는 구조라는 오해.
- 큐를 쓰면 업무의 모든 우선순위 요구가 자동으로 해결된다는 오해.
- FIFO만으로 분산 시스템의 전달 보장이 결정된다는 오해.

<a id="review-cards"></a>
## 복습 카드

| 카드 | 앞면 | 뒷면 |
| --- | --- | --- |
| FC1 | 일반 큐의 제거 순서? | FIFO: 가장 먼저 들어온 항목부터 제거. |
| FC2 | 이 단원의 enqueue와 dequeue 위치? | 뒤에 추가하고 앞에서 제거한다. |

<a id="practice"></a>
## 연습문제와 실습

[practice.ko.json](practice.ko.json)의 3문항과 EX1을 풀고 [answers.ko.md](answers.ko.md)로 근거를 비교한다. 기존 실습의 단계별 표를 채운 후 보충 경계 사례를 점검한다. 보충 사례와 점수 배정은 이번 저장소 편집에서 추가한 제안이다.

합격선·자동 채점·학습자 성취 기록은 없다. 각 모듈 점수는 그 모듈의 교육용 검토 기준이며 자격 능력이나 다른 트랙의 점수로 합산하지 않는다.

<a id="ontology"></a>
## 온톨로지와 출제기준 참조

| 후보 | 판·모드 | PDF 물리 위치 | 유지 상태 |
| --- | --- | --- | --- |
| M06 | 2026 WRITTEN | 2쪽 | PROPOSED / UNRESOLVED |

이 후보에 2027–2029판 직접 연결을 추가하지 않는다. C04의 M19를 이 개념의 승인된 출제범위로 옮기지 않는다.

공식 위치·판·해시는 PR31 고정 기록에서 승계했다. 이번 Q-net URL 접근·PDF 재취득·재해시·본문 대조는 하지 않았다. PDF 쪽수는 물리 페이지다. 짧은 항목 식별 정보 외의 공식 문장·표·기출문제는 옮기지 않았다. 2027–2029판은 2027-01-01부터이며 2026으로 소급하지 않는다.

### 이번 원고의 경계

우선순위 큐·덱·원형 큐 구현·분산 메시지 전달 보장은 후속 범위다.

<a id="sources"></a>
## 원천 사실과 독자 집필의 구분

후보 정의·범위·매핑 상태는 고정 GitHub 기록에서 확인했다. NIST 항목의 정의·주석은 이번에 읽은 기술 참고이며 공식 자격 범위 승인 근거가 아니다. 사례·반환표·문항·정답·실습은 기존 독자 집필 원고를 재사용했다. 공식 원문 예제·도표·기출문제를 복제하지 않았다. 독창성에 대한 작성 진술은 독립 권리 심사를 대신하지 않는다.

- [NIST DADS: queue](https://xlinux.nist.gov/dads/HTML/queue.html), 정의·주석 관련 본문 확인 2026-10-24. 링크된 구현·논문 전체는 확인하지 않았다.

기존 원고·통합 교재의 ID·개별 권리와 고정 커밋은 [module.json](module.json), 재사용·보강·미해결 검토는 [AUTHORING_REVIEW.md](AUTHORING_REVIEW.md)를 따른다.


---

## draft-3 추가 사례 — 2026-10-25

위 원문은 draft-2를 보존했다. 그 안의 시점·문항 수·총점·미실행 설명은 이전 집필 단계 기록이다. 기존 문제·실습의 내용과 루브릭은 유지하며 현재 추가분과 module.json을 함께 읽는다. 신규 코드는 기존 종이 실습 EX1을 실행했다는 증거가 아니다.

이번 보강은 성공·실패의 상태 코드와 반환값·남은 내용을 함께 추적한다. 이전 표의 ERROR는 추상 오류 표현이고, 새 구현은 EMPTY·FULL·INDEX_ERROR를 구분하는 별도 교육 계약이다. None도 정상 항목이므로 값 칸만으로 실패를 판단하지 않는다.

### 추가 목표 LO4

용량 2의 FIFO에서 가득 찬 삽입을 거절하고 기존 대기 순서를 보존하는지 추적한다.

<a id="source-block-5"></a>

### 접수 대기열 두 칸: 가득 차면 무엇을 할까

새 가상 접수 규칙은 용량 2, 뒤에서 접수하고 앞에서 처리, 가득 차면 새 접수를 FULL로 거절하는 것이다. 기존 항목은 버리지 않는다. A와 B가 기다릴 때 C의 첫 접수는 실패한다. A를 처리해 한 칸이 생긴 뒤 C를 다시 접수하면 B 다음에 놓인다. 실패한 C가 이미 접수되었다고 계산하면 처리 건수가 틀어진다.

구현은 상한을 설정하지 않은 deque를 내부에 두고 enqueue 전에 길이를 검사한다. front는 맨 앞 값을 읽되 제거하지 않는다. 이 코드는 한 스레드에서 순서대로 호출하는 연습이다. 길이 검사와 추가가 분리되어 있으므로 동시 생산자 환경의 용량 보장을 이 코드로 주장하지 않는다.

원고 ID: `editorial:block:53e5971c-8231-57fe-b7be-18078b5029b5`. 참고: `editorial:reference:336fa3f1-3d1b-576b-94bd-48f134e40fb5`.

<a id="source-block-6"></a>

### 반환 상태와 내용의 단계별 대조

| 순서 | 연산 | 반환 (상태, 값) | 연산 뒤 상태 |
| --- | --- | --- | --- |
| 1 | enqueue('A') | ('OK', None) | ['A'] |
| 2 | enqueue('B') | ('OK', None) | ['A', 'B'] |
| 3 | enqueue('C') | ('FULL', None) | ['A', 'B'] |
| 4 | dequeue() | ('OK', 'A') | ['B'] |
| 5 | enqueue('C') | ('OK', None) | ['B', 'C'] |
| 6 | front() | ('OK', 'B') | ['B', 'C'] |
| 7 | dequeue() | ('OK', 'B') | ['C'] |
| 8 | dequeue() | ('OK', 'C') | [] |
| 9 | dequeue() | ('EMPTY', None) | [] |
| 10 | front() | ('EMPTY', None) | [] |
| 11 | enqueue(None) | ('OK', None) | [None] |
| 12 | front() | ('OK', None) | [None] |
| 13 | dequeue() | ('OK', None) | [] |

자체 작성 교육용 자료. 각 행의 반환값과 남은 상태를 함께 확인한다.

원고 ID: `editorial:block:c4249ba4-dc28-59dd-a545-7eb262bf1538`. 참고: 독자 교육 사례.

<a id="source-block-7"></a>

### maxlen을 지정하는 것과 신규 거절은 다르다

Python deque(maxlen=2)에 A와 B가 들어 있을 때 append(C)를 실행하면 왼쪽 A가 버려지고 [B, C]가 된다. 이것은 이번 접수 계약의 FULL·[A, B] 결과와 다르다. 용량이 있다는 공통점만 보고 구현을 바꾸지 않는다. 라이브러리의 각 연산을 확인한다. 특히 bounded deque의 insert는 가득 찬 append와 다른 오류 동작을 갖는다.

이 접수 큐의 선착순은 이 단일 객체 안의 성공한 삽입과 제거 순서다. 서버 간 순서, 전달 횟수, 재시도 중복, 긴급 항목 우선 처리나 영구 저장까지 보장하는 설명으로 확장하지 않는다.

원고 ID: `editorial:block:f3ed840e-ee18-5681-a8ef-992db9a98399`. 참고: `editorial:reference:336fa3f1-3d1b-576b-94bd-48f134e40fb5`.

<a id="source-block-8"></a>

### 직접 실행할 수 있는 교육용 구현

```python
from collections import deque

class TeachingQueue:
    """Capacity is fixed at two for this example; reject new items when full."""
    def __init__(self):
        self._items = deque()

    def snapshot(self):
        return list(self._items)

    def enqueue(self, value):
        if len(self._items) == 2:
            return ('FULL', None)
        self._items.append(value)
        return ('OK', None)

    def front(self):
        if not self._items:
            return ('EMPTY', None)
        return ('OK', self._items[0])

    def dequeue(self):
        if not self._items:
            return ('EMPTY', None)
        return ('OK', self._items.popleft())
```

- 패키지 structure_examples.py의 같은 클래스 정의다.
- 공개 snapshot은 평탄한 값 목록의 복사본이다. 중첩 객체 복사·동시 접근·성능을 검증한 예제가 아니다.

원고 ID: `editorial:block:f7a043ad-f677-5e44-a896-151c35f375a3`. 참고: `editorial:reference:336fa3f1-3d1b-576b-94bd-48f134e40fb5`.

<a id="additional-cards"></a>

### 추가 복습 카드

| ID | 앞면 | 뒷면 |
| --- | --- | --- |
| FC3 | 이번 접수 큐의 FULL 뒤에도 보존할 것은? | 기존 항목과 순서. 거절된 새 접수는 처리 대기 건수에 포함하지 않는다. |
| FC4 | deque의 maxlen이 신규 거절 정책을 자동 구현하는가? | 아니다. 가득 찬 deque의 append는 반대쪽 항목을 버린다. 계약에 맞는 처리가 필요하다. |

### 실행과 기술 원천의 경계

공유 [예제 코드](../c04/structure_examples.py)·[기대 추적](../c04/trace-cases.json)·[실행기](../c04/verify_structure_examples.py)·[현재 관찰](../c04/execution.receipt.json)을 사용한다. 새 스택 12단계·큐 13단계·리스트 12단계와 기본 API 대조 4개를 한 번의 공유 실행으로 확인한다. 이 수를 각 모듈에 반복 합산하지 않는다. 현재 실행 환경과 파일 해시는 receipt에 기록하며 이전 원고 실행과 구분한다.

공식 기준·기출문제는 복제하지 않았다. 정의·API 동작은 아래 기술 원천의 한정된 참고이고, 용량 2·FULL 거절·엄격한 위치 검사·상태 튜플은 독자 교육 계약이다. Python 문서 표시 판본 3.12.15와 현재 실행 Python 3.12.14를 동일 패치 판본으로 표시하지 않는다.

- `editorial:reference:fd19bb7f-ab32-5f47-aa47-1cf08b39af50` / T-NIST-3: [NIST DADS: queue](https://xlinux.nist.gov/dads/HTML/queue.html) — Definition and Note. 2026-10-25 관련 본문 재확인. Q-Net 범위·매핑 승인 근거가 아니다.

- `editorial:reference:336fa3f1-3d1b-576b-94bd-48f134e40fb5` / DS-PY-DEQUE: [Python 3.12 — collections.deque](https://docs.python.org/3.12/library/collections.html#collections.deque) — deque maxlen 설명, append, popleft. 2026-10-25 관련 본문 재확인. Q-Net 범위·매핑 승인 근거가 아니다.

출제기준 참조는 module.json의 programme·conceptBinding·mappingReferences에 연결했다. 이전 고정 기록의 버전·PDF 위치를 승계했으며 이번에 공식 PDF를 재판독하지 않았다. PROPOSED/UNRESOLVED를 확정 출제범위로 승격하지 않는다. 전문가·저작권·정식 온톨로지/매핑·운영 공개는 HOLD다.


## draft-4 보충 읽기 — 큐의 제거 순서와 작업 완료 구분

[가상13사건·집계표·자율 확인6개와 해설](work-completion-case.ko.md)에서 FIFO 제거 순서와 완료 사건, 대기 용량과 전체 항목 수를 구분한다. 기존7문항·4카드·2실습·30점에 합산하지 않는 종이 사례다. 기존 코드·실행 영수증을 보존하며 완료 기능 구현이나 새 예제 실행은 없다.
