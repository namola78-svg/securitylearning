# 스택: 마지막에 넣은 값부터 꺼내기

모듈 `editorial:20261024:stack:1` / 원고 개정 draft-2 / C05 정의 draft-1 / ko-KR

정보처리기사 · 전문가 검토 HOLD · 권리 UNKNOWN/확인 HOLD · 정식 온톨로지·매핑 승인 HOLD · 운영 공개 HOLD

기존 원고와 통합 교재를 재사용한 저장소용 편집본이다. 기존 편집용 ID를 보존했으며 신규 단원이나 공식 기출문항으로 집계하지 않는다.

<a id="objectives"></a>
## 학습목표

- LO1: LIFO를 설명한다.
- LO2: push·pop·top을 상태와 반환값으로 추적한다.
- LO3: 빈 스택에 대한 정책을 명시한다.

도구 없이 반환값과 논리적 상태를 적는 입문 연습이다. 실제 프로그램 실행·성능·메모리 배치의 관측 결과가 아니다.

<a id="concept"></a>
## 개념 설명

### 출구는 top이다

스택에서는 가장 나중에 넣은 항목이 먼저 제거된다. 이 규칙을 LIFO라고 한다. 새 항목을 넣는 push와 맨 위 항목을 제거하는 pop이 기본 연산이다. 이 원고의 top은 맨 위 값을 읽되 제거하지 않는 연산이다.

### 반환값과 남은 항목을 함께 본다

A를 넣고 B를 넣으면 top은 B다. pop의 반환값은 B이고, 남은 항목은 A다. 이어 C를 넣으면 다음 pop은 C를 꺼낸다. 나중에 도착한 항목이 기존 항목보다 먼저 나오는지 매 단계 확인하면 된다.

### 빈 상태도 계약에 포함한다

아래 예제에서는 빈 스택에 pop이나 top을 요청하면 ERROR를 반환하고 빈 상태를 유지한다고 정한다. 이는 학습 예제의 오류 정책이다. 실제 라이브러리를 사용할 때에는 그 API가 예외나 반환값을 어떻게 정의했는지 확인한다.

<a id="example"></a>
## 자체 작성 추적: 왼쪽은 바닥, 오른쪽은 top

| 연산 | 반환값 | 연산 뒤 상태 |
| --- | --- | --- |
| push(A) | 없음 | [A] |
| push(B) | 없음 | [A, B] |
| pop() | B | [A] |
| push(C) | 없음 | [A, C] |
| top() | C | [A, C] |
| pop() | C | [A] |
| pop() | A | [] |

표는 한 단계씩 순서대로 실행한다. 구현의 메모리 배치나 호출 스택을 나타내지 않는다.

### 이 예제의 계약과 일반 개념을 구분하기

ERROR·없음은 이 원고의 표시용 결과다. ERROR는 문자열 데이터와 혼동하지 않는 오류 표기로 읽는다. 실제 API의 예외·반환 형식을 정하는 규격이 아니다. 표는 한 연산씩 순서대로 수행한 논리적 상태이며 물리적 메모리 이동이나 스레드 안전성을 증명하지 않는다.

## 혼동하기 쉬운 점

- pop이 가장 먼저 넣은 값을 반환한다는 오해.
- top과 pop이 모두 값을 제거한다는 오해.
- 스택의 개념만으로 스레드 안전성이 보장된다는 오해.

<a id="review-cards"></a>
## 복습 카드

| 카드 | 앞면 | 뒷면 |
| --- | --- | --- |
| FC1 | 스택의 제거 순서? | LIFO: 가장 나중에 들어온 항목부터 제거. |
| FC2 | 이 단원의 top과 pop의 차이? | top은 읽기, pop은 맨 위 값을 제거해 반환. |

<a id="practice"></a>
## 연습문제와 실습

[practice.ko.json](practice.ko.json)의 3문항과 EX1을 풀고 [answers.ko.md](answers.ko.md)로 근거를 비교한다. 기존 실습의 단계별 표를 채운 후 보충 경계 사례를 점검한다. 보충 사례와 점수 배정은 이번 저장소 편집에서 추가한 제안이다.

합격선·자동 채점·학습자 성취 기록은 없다. 각 모듈 점수는 그 모듈의 교육용 검토 기준이며 자격 능력이나 다른 트랙의 점수로 합산하지 않는다.

<a id="ontology"></a>
## 온톨로지와 출제기준 참조

| 후보 | 판·모드 | PDF 물리 위치 | 유지 상태 |
| --- | --- | --- | --- |
| M05 | 2026 WRITTEN | 2쪽 | PROPOSED / UNRESOLVED |

이 후보에 2027–2029판 직접 연결을 추가하지 않는다. C04의 M19를 이 개념의 승인된 출제범위로 옮기지 않는다.

공식 위치·판·해시는 PR31 고정 기록에서 승계했다. 이번 Q-net URL 접근·PDF 재취득·재해시·본문 대조는 하지 않았다. PDF 쪽수는 물리 페이지다. 짧은 항목 식별 정보 외의 공식 문장·표·기출문제는 옮기지 않았다. 2027–2029판은 2027-01-01부터이며 2026으로 소급하지 않는다.

### 이번 원고의 경계

고정 용량·호출 스택·동시성·구현별 성능은 다루지 않는다.

<a id="sources"></a>
## 원천 사실과 독자 집필의 구분

후보 정의·범위·매핑 상태는 고정 GitHub 기록에서 확인했다. NIST 항목의 정의·주석은 이번에 읽은 기술 참고이며 공식 자격 범위 승인 근거가 아니다. 사례·반환표·문항·정답·실습은 기존 독자 집필 원고를 재사용했다. 공식 원문 예제·도표·기출문제를 복제하지 않았다. 독창성에 대한 작성 진술은 독립 권리 심사를 대신하지 않는다.

- [NIST DADS: stack](https://xlinux.nist.gov/dads/HTML/stack.html), 정의·주석 관련 본문 확인 2026-10-24. 링크된 구현·논문 전체는 확인하지 않았다.

기존 원고·통합 교재의 ID·개별 권리와 고정 커밋은 [module.json](module.json), 재사용·보강·미해결 검토는 [AUTHORING_REVIEW.md](AUTHORING_REVIEW.md)를 따른다.


---

## draft-3 추가 사례 — 2026-10-25

위 원문은 draft-2를 보존했다. 그 안의 시점·문항 수·총점·미실행 설명은 이전 집필 단계 기록이다. 기존 문제·실습의 내용과 루브릭은 유지하며 현재 추가분과 module.json을 함께 읽는다. 신규 코드는 기존 종이 실습 EX1을 실행했다는 증거가 아니다.

이번 보강은 성공·실패의 상태 코드와 반환값·남은 내용을 함께 추적한다. 이전 표의 ERROR는 추상 오류 표현이고, 새 구현은 EMPTY·FULL·INDEX_ERROR를 구분하는 별도 교육 계약이다. None도 정상 항목이므로 값 칸만으로 실패를 판단하지 않는다.

### 추가 목표 LO4

취소 기록을 LIFO로 추적하고 빈 상태와 None 항목의 성공을 구분한다.

<a id="source-block-5"></a>

### 실행 취소 기록: 가장 최근 변경부터 꺼낸다

A는 제목 변경, B는 굵게 표시, C는 색상 변경의 기록이라고 하자. A와 B를 기록한 뒤 취소할 기록을 꺼내면 B다. 그 뒤 C를 기록하고 다시 취소하면 C가 먼저 나온다. 아래 표는 기록을 보관하고 꺼내는 순서만 구현한다. 편집기 문서를 실제로 되돌리는 역연산·재실행(redo)·분기 이력은 별도로 설계해야 한다.

파이썬 list의 append와 마지막 pop을 스택 저장에 사용한다. top은 마지막 항목을 읽고 남긴다. 원래 list.pop이 빈 목록에 내는 예외 대신 이번 구현은 EMPTY를 반환하도록 먼저 검사한다. Python 표준 API 자체가 이 상태 튜플을 반환한다는 뜻은 아니다.

원고 ID: `editorial:block:f5e1e9f1-d27c-5af5-9527-34260c67e4a3`. 참고: `editorial:reference:fe7fcf8f-b807-5002-8e7d-39a53fcdd2ca`.

<a id="source-block-6"></a>

### 반환 상태와 내용의 단계별 대조

| 순서 | 연산 | 반환 (상태, 값) | 연산 뒤 상태 |
| --- | --- | --- | --- |
| 1 | push('A') | ('OK', None) | ['A'] |
| 2 | push('B') | ('OK', None) | ['A', 'B'] |
| 3 | top() | ('OK', 'B') | ['A', 'B'] |
| 4 | pop() | ('OK', 'B') | ['A'] |
| 5 | push('C') | ('OK', None) | ['A', 'C'] |
| 6 | pop() | ('OK', 'C') | ['A'] |
| 7 | pop() | ('OK', 'A') | [] |
| 8 | pop() | ('EMPTY', None) | [] |
| 9 | top() | ('EMPTY', None) | [] |
| 10 | push(None) | ('OK', None) | [None] |
| 11 | top() | ('OK', None) | [None] |
| 12 | pop() | ('OK', None) | [] |

자체 작성 교육용 자료. 각 행의 반환값과 남은 상태를 함께 확인한다.

원고 ID: `editorial:block:3d045f22-9e8e-54f4-a5a6-d9ea29e1172d`. 참고: 독자 교육 사례.

<a id="source-block-7"></a>

### None이라는 데이터와 빈 스택은 다르다

표의 9번째 행까지는 빈 스택이다. 10번째에서 None을 넣으면 항목이 하나 존재한다. 11번째 top의 반환은 (OK, None)이며 상태는 [None]이다. 다음 pop은 성공해 실제 항목을 제거한다. EMPTY의 값 칸도 None이지만 상태 코드와 남은 항목 수가 다르다.

조회 후 내용이 같아야 하고, 성공한 pop은 정확히 한 항목을 제거해야 한다. 빈 pop 실패는 다른 기록을 만들거나 기존 내용을 바꾸지 않아야 한다. 반환값만 맞는지 보지 말고 남은 상태까지 대조한다.

원고 ID: `editorial:block:e0402710-19e4-592d-8c1f-d3da3f59dc00`. 참고: 독자 교육 사례.

<a id="source-block-8"></a>

### 직접 실행할 수 있는 교육용 구현

```python
class TeachingStack:
    def __init__(self):
        self._items = []

    def snapshot(self):
        return list(self._items)

    def push(self, value):
        self._items.append(value)
        return ('OK', None)

    def top(self):
        if not self._items:
            return ('EMPTY', None)
        return ('OK', self._items[-1])

    def pop(self):
        if not self._items:
            return ('EMPTY', None)
        return ('OK', self._items.pop())
```

- 패키지 structure_examples.py의 같은 클래스 정의다.
- 공개 snapshot은 평탄한 값 목록의 복사본이다. 중첩 객체 복사·동시 접근·성능을 검증한 예제가 아니다.

원고 ID: `editorial:block:2bf1176c-5dc7-5143-b106-db17c83b13fa`. 참고: `editorial:reference:fe7fcf8f-b807-5002-8e7d-39a53fcdd2ca`.

<a id="additional-cards"></a>

### 추가 복습 카드

| ID | 앞면 | 뒷면 |
| --- | --- | --- |
| FC3 | 스택의 (OK, None)과 (EMPTY, None)의 차이는? | 전자는 저장 항목을 성공적으로 읽거나 제거한 결과일 수 있다. 후자는 빈 상태로 실패했다. 상태 코드를 함께 본다. |
| FC4 | 실행 취소 예제에서 검사할 두 결과는? | 꺼낸 기록과 남은 기록의 순서. 문서 역연산·redo까지 자동 구현되지는 않는다. |

### 실행과 기술 원천의 경계

공유 [예제 코드](../c04/structure_examples.py)·[기대 추적](../c04/trace-cases.json)·[실행기](../c04/verify_structure_examples.py)·[현재 관찰](../c04/execution.receipt.json)을 사용한다. 새 스택 12단계·큐 13단계·리스트 12단계와 기본 API 대조 4개를 한 번의 공유 실행으로 확인한다. 이 수를 각 모듈에 반복 합산하지 않는다. 현재 실행 환경과 파일 해시는 receipt에 기록하며 이전 원고 실행과 구분한다.

공식 기준·기출문제는 복제하지 않았다. 정의·API 동작은 아래 기술 원천의 한정된 참고이고, 용량 2·FULL 거절·엄격한 위치 검사·상태 튜플은 독자 교육 계약이다. Python 문서 표시 판본 3.12.15와 현재 실행 Python 3.12.14를 동일 패치 판본으로 표시하지 않는다.

- `editorial:reference:8dce5f85-969a-554c-aed8-56e06d3f3626` / T-NIST-2: [NIST DADS: stack](https://xlinux.nist.gov/dads/HTML/stack.html) — Definition and Note. 2026-10-25 관련 본문 재확인. Q-Net 범위·매핑 승인 근거가 아니다.

- `editorial:reference:fe7fcf8f-b807-5002-8e7d-39a53fcdd2ca` / DS-PY-TUTORIAL: [Python 3.12 — Data Structures](https://docs.python.org/3.12/tutorial/datastructures.html) — §5.1, §5.1.1, §5.1.2. 2026-10-25 관련 본문 재확인. Q-Net 범위·매핑 승인 근거가 아니다.

출제기준 참조는 module.json의 programme·conceptBinding·mappingReferences에 연결했다. 이전 고정 기록의 버전·PDF 위치를 승계했으며 이번에 공식 PDF를 재판독하지 않았다. PROPOSED/UNRESOLVED를 확정 출제범위로 승격하지 않는다. 전문가·저작권·정식 온톨로지/매핑·운영 공개는 HOLD다.


## draft-4 보충 읽기 — 미완료 괄호를 LIFO로 추적하기

[괄호 중첩 사례·15행 종이 추적·자율 확인6개](bracket-nesting-case.ko.md)에서 가장 최근 여는 괄호와 다음 닫는 괄호를 비교한다. 정상·종류 불일치·빈 상태·닫힘 누락을 구분하며, 기존7문항·4카드·2실습·30점에 합산하지 않는다. 기존 취소 기록·코드·실행 영수증을 보존하고 새 예제 실행은 없다.
