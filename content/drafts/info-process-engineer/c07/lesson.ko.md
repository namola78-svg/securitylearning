# 리스트: 위치와 순서를 유지하는 항목 모음

모듈 `editorial:20261024:list:1` / 원고 개정 draft-2 / C07 정의 draft-1 / ko-KR

정보처리기사 · 전문가 검토 HOLD · 권리 UNKNOWN/확인 HOLD · 정식 온톨로지·매핑 승인 HOLD · 운영 공개 HOLD

기존 원고와 통합 교재를 재사용한 저장소용 편집본이다. 기존 편집용 ID를 보존했으며 신규 단원이나 공식 기출문항으로 집계하지 않는다.

<a id="objectives"></a>
## 학습목표

- LO1: 항목의 순서와 값의 정렬을 구분한다.
- LO2: 위치 기반 삽입·삭제 뒤 순서를 추적한다.
- LO3: 리스트와 연결 리스트를 동일시하지 않는다.

도구 없이 반환값과 논리적 상태를 적는 입문 연습이다. 실제 프로그램 실행·성능·메모리 배치의 관측 결과가 아니다.

<a id="concept"></a>
## 개념 설명

### 순서가 있다는 말은 정렬되어 있다는 뜻이 아니다

리스트의 항목은 앞에서 뒤로 이어지는 순서를 가진다. [8, 3, 8]도 순서가 있는 목록이다. 작은 값부터 정렬되었다는 뜻도, 값이 중복될 수 없다는 뜻도 아니다. 이 예제는 중복을 허용하고 위치로 항목을 구분한다.

### 위치를 바꾸는 연산을 추적한다

이 단원에서는 위치 번호를 0부터 센다. insert(i, x)는 i 위치에 x를 넣어 기존 뒤 항목을 한 자리씩 뒤의 논리적 위치로 보낸다. removeAt(i)는 해당 항목을 제거해 반환한다. get(i)는 그 위치의 값을 읽기만 한다. insert는 0부터 현재 길이까지, get·removeAt은 존재하는 위치에서만 허용한다.

### 리스트와 구현 이름을 분리한다

리스트는 배열 기반이나 연결 기반 등으로 표현할 수 있다. 따라서 리스트를 곧 연결 리스트라고 정의하지 않는다. 구현을 비교할 때에는 접근 방법·삽입 위치·검색 과정·메모리 조건을 함께 기록한다. 단순히 '리스트는 항상 빠르다'라는 결론으로 대체하지 않는다.

<a id="example"></a>
## 자체 작성 추적: 위치는 0부터 시작

| 연산 | 반환값 | 연산 뒤 상태 |
| --- | --- | --- |
| 시작 | — | [A, C] |
| insert(1, B) | 없음 | [A, B, C] |
| removeAt(0) | A | [B, C] |
| append(D) | 없음 | [B, C, D] |
| get(1) | C | [B, C, D] |

append는 이 예제에서 끝에 삽입하는 연산이다. 물리적으로 메모리를 이동한다는 설명은 아니며 구현마다 다르다.

### 이 예제의 계약과 일반 개념을 구분하기

ERROR·없음은 이 원고의 표시용 결과다. ERROR는 문자열 데이터와 혼동하지 않는 오류 표기로 읽는다. 실제 API의 예외·반환 형식을 정하는 규격이 아니다. 표는 한 연산씩 순서대로 수행한 논리적 상태이며 물리적 메모리 이동이나 스레드 안전성을 증명하지 않는다.

## 혼동하기 쉬운 점

- 순서가 있으므로 값이 자동으로 정렬되어 있다는 오해.
- 리스트는 언제나 연결 리스트라는 오해.
- 위치를 안다는 조건과 그 위치를 찾아가는 과정을 구분하지 않는 오해.

<a id="review-cards"></a>
## 복습 카드

| 카드 | 앞면 | 뒷면 |
| --- | --- | --- |
| FC1 | 리스트의 순서와 정렬의 차이? | 순서는 위치 관계이고 정렬은 값에 따른 별도 배열 규칙. |
| FC2 | 리스트와 연결 리스트의 관계? | 연결 리스트는 리스트를 표현하는 한 방식이며 두 이름을 동일시하지 않는다. |

<a id="practice"></a>
## 연습문제와 실습

[practice.ko.json](practice.ko.json)의 3문항과 EX1을 풀고 [answers.ko.md](answers.ko.md)로 근거를 비교한다. 기존 실습의 단계별 표를 채운 후 보충 경계 사례를 점검한다. 보충 사례와 점수 배정은 이번 저장소 편집에서 추가한 제안이다.

합격선·자동 채점·학습자 성취 기록은 없다. 각 모듈 점수는 그 모듈의 교육용 검토 기준이며 자격 능력이나 다른 트랙의 점수로 합산하지 않는다.

<a id="ontology"></a>
## 온톨로지와 출제기준 참조

| 후보 | 판·모드 | PDF 물리 위치 | 유지 상태 |
| --- | --- | --- | --- |
| M07 | 2026 WRITTEN | 3쪽 | PROPOSED / UNRESOLVED |

이 후보에 2027–2029판 직접 연결을 추가하지 않는다. C04의 M19를 이 개념의 승인된 출제범위로 옮기지 않는다.

공식 위치·판·해시는 PR31 고정 기록에서 승계했다. 이번 Q-net URL 접근·PDF 재취득·재해시·본문 대조는 하지 않았다. PDF 쪽수는 물리 페이지다. 짧은 항목 식별 정보 외의 공식 문장·표·기출문제는 옮기지 않았다. 2027–2029판은 2027-01-01부터이며 2026으로 소급하지 않는다.

### 이번 원고의 경계

배열·연결 리스트의 구체적 구현과 연산별 비용 증명은 후속 단원이다.

<a id="sources"></a>
## 원천 사실과 독자 집필의 구분

후보 정의·범위·매핑 상태는 고정 GitHub 기록에서 확인했다. NIST 항목의 정의·주석은 이번에 읽은 기술 참고이며 공식 자격 범위 승인 근거가 아니다. 사례·반환표·문항·정답·실습은 기존 독자 집필 원고를 재사용했다. 공식 원문 예제·도표·기출문제를 복제하지 않았다. 독창성에 대한 작성 진술은 독립 권리 심사를 대신하지 않는다.

- [NIST DADS: list](https://xlinux.nist.gov/dads/HTML/list.html), 정의·주석 관련 본문 확인 2026-10-24. 링크된 구현·논문 전체는 확인하지 않았다.

기존 원고·통합 교재의 ID·개별 권리와 고정 커밋은 [module.json](module.json), 재사용·보강·미해결 검토는 [AUTHORING_REVIEW.md](AUTHORING_REVIEW.md)를 따른다.


---

## draft-3 추가 사례 — 2026-10-25

위 원문은 draft-2를 보존했다. 그 안의 시점·문항 수·총점·미실행 설명은 이전 집필 단계 기록이다. 기존 문제·실습의 내용과 루브릭은 유지하며 현재 추가분과 module.json을 함께 읽는다. 신규 코드는 기존 종이 실습 EX1을 실행했다는 증거가 아니다.

이번 보강은 성공·실패의 상태 코드와 반환값·남은 내용을 함께 추적한다. 이전 표의 ERROR는 추상 오류 표현이고, 새 구현은 EMPTY·FULL·INDEX_ERROR를 구분하는 별도 교육 계약이다. None도 정상 항목이므로 값 칸만으로 실패를 판단하지 않는다.

### 추가 목표 LO4

위치 삭제와 값 삭제를 구분하고 엄격한 위치 계약의 실패 뒤 상태를 확인한다.

<a id="source-block-5"></a>

### 같은 값 두 개: 어느 위치를 지울 것인가

시작 상태는 [A, B, A]다. removeAt(2)는 두 번째 A가 있는 위치 2를 제거해 [A, B]를 남긴다. 첫 번째 A를 값으로 찾는 연산과는 다르다. 뒤이어 위치 1에 X를 넣으면 [A, X, B]가 되고 B의 위치는 1에서 2로 바뀐다. 위치 번호를 항목의 영구 식별자로 사용하지 않는다.

이번 TeachingList는 위치를 bool이 아닌 int로만 받고, get·removeAt은 0≤i<n, insert는 0≤i≤n에서 허용한다. 음수·너무 큰 값·True는 INDEX_ERROR이고 상태를 보존한다. 이 규칙은 교재의 엄격한 인터페이스다. 파이썬 list 자체의 음수 인덱스·삽입 범위 처리와 구분한다.

원고 ID: `editorial:block:059befe0-d6c4-574b-8a12-1292b00beb3b`. 참고: 독자 교육 사례.

<a id="source-block-6"></a>

### 반환 상태와 내용의 단계별 대조

| 순서 | 연산 | 반환 (상태, 값) | 연산 뒤 상태 |
| --- | --- | --- | --- |
| 1 | get(1) | ('OK', 'B') | ['A', 'B', 'A'] |
| 2 | removeAt(2) | ('OK', 'A') | ['A', 'B'] |
| 3 | insert(1, 'X') | ('OK', None) | ['A', 'X', 'B'] |
| 4 | get(2) | ('OK', 'B') | ['A', 'X', 'B'] |
| 5 | removeAt(-1) | ('INDEX_ERROR', None) | ['A', 'X', 'B'] |
| 6 | insert(99, 'Z') | ('INDEX_ERROR', None) | ['A', 'X', 'B'] |
| 7 | get(3) | ('INDEX_ERROR', None) | ['A', 'X', 'B'] |
| 8 | insert(3, None) | ('OK', None) | ['A', 'X', 'B', None] |
| 9 | get(3) | ('OK', None) | ['A', 'X', 'B', None] |
| 10 | removeAt(3) | ('OK', None) | ['A', 'X', 'B'] |
| 11 | insert(True, 'Z') | ('INDEX_ERROR', None) | ['A', 'X', 'B'] |
| 12 | removeAt(0) | ('OK', 'A') | ['X', 'B'] |

자체 작성 교육용 자료. 각 행의 반환값과 남은 상태를 함께 확인한다.

원고 ID: `editorial:block:086f284d-17fb-50d6-963c-5962d9add0c2`. 참고: 독자 교육 사례.

<a id="source-block-7"></a>

### 값 삭제와 파이썬 기본 위치 규칙을 구분한다

Python list.remove(x)는 값이 x와 같은 첫 항목을 삭제한다. 따라서 [A, B, A]에서 remove(A)의 결과는 [B, A]이고, 이 사례 removeAt(2)의 [A, B]와 다르다. 이 교재의 removeAt은 내부에서 pop(index)를 사용하며 제거한 항목을 돌려준다.

파이썬 기본 목록의 [-1]은 마지막 항목을 가리킨다. 또한 기본 insert의 큰 위치는 끝 삽입으로 처리될 수 있다. 이번 TeachingList는 실제 접근 전에 유효 범위를 검사해 이 동작을 거절한다. get(n)은 없던 위치라 실패하지만 insert(n, x)는 끝에 넣는 유효 연산이라는 차이도 확인한다.

원고 ID: `editorial:block:02f85eaf-c118-51f9-a4cd-c773fe7d9a63`. 참고: `editorial:reference:fe7fcf8f-b807-5002-8e7d-39a53fcdd2ca`, `editorial:reference:d3e62d74-1332-5974-ad13-583f5f772877`.

<a id="source-block-8"></a>

### 직접 실행할 수 있는 교육용 구현

```python
class TeachingList:
    """Explicit strict indices, distinct from Python list's native conventions."""
    def __init__(self, values):
        self._items = list(values)

    def snapshot(self):
        return list(self._items)

    def get(self, index):
        if type(index) is not int or not 0 <= index < len(self._items):
            return ('INDEX_ERROR', None)
        return ('OK', self._items[index])

    def insert(self, index, value):
        if type(index) is not int or not 0 <= index <= len(self._items):
            return ('INDEX_ERROR', None)
        self._items.insert(index, value)
        return ('OK', None)

    def removeAt(self, index):
        if type(index) is not int or not 0 <= index < len(self._items):
            return ('INDEX_ERROR', None)
        return ('OK', self._items.pop(index))
```

- 패키지 structure_examples.py의 같은 클래스 정의다.
- 공개 snapshot은 평탄한 값 목록의 복사본이다. 중첩 객체 복사·동시 접근·성능을 검증한 예제가 아니다.

원고 ID: `editorial:block:657829dd-cf0b-5bba-9198-c3db66d61249`. 참고: `editorial:reference:d3e62d74-1332-5974-ad13-583f5f772877`.

<a id="additional-cards"></a>

### 추가 복습 카드

| ID | 앞면 | 뒷면 |
| --- | --- | --- |
| FC3 | removeAt(2)와 remove(A)는 같은 연산인가? | 아니다. 하나는 위치를 선택하고 다른 하나는 값과 같은 첫 항목을 선택한다. 중복값에서 결과가 달라질 수 있다. |
| FC4 | 길이 n에서 읽기와 삽입의 끝 경계는? | 이 교육 계약의 get·removeAt은 n 미만, insert는 n까지 허용한다. 위치는 영구 식별자가 아니다. |

### 실행과 기술 원천의 경계

공유 [예제 코드](../c04/structure_examples.py)·[기대 추적](../c04/trace-cases.json)·[실행기](../c04/verify_structure_examples.py)·[현재 관찰](../c04/execution.receipt.json)을 사용한다. 새 스택 12단계·큐 13단계·리스트 12단계와 기본 API 대조 4개를 한 번의 공유 실행으로 확인한다. 이 수를 각 모듈에 반복 합산하지 않는다. 현재 실행 환경과 파일 해시는 receipt에 기록하며 이전 원고 실행과 구분한다.

공식 기준·기출문제는 복제하지 않았다. 정의·API 동작은 아래 기술 원천의 한정된 참고이고, 용량 2·FULL 거절·엄격한 위치 검사·상태 튜플은 독자 교육 계약이다. Python 문서 표시 판본 3.12.15와 현재 실행 Python 3.12.14를 동일 패치 판본으로 표시하지 않는다.

- `editorial:reference:50e781ee-176f-5e37-9329-91d38f2c5d08` / T-NIST-4: [NIST DADS: list](https://xlinux.nist.gov/dads/HTML/list.html) — Definition and Note. 2026-10-25 관련 본문 재확인. Q-Net 범위·매핑 승인 근거가 아니다.

- `editorial:reference:d3e62d74-1332-5974-ad13-583f5f772877` / DS-PY-SEQUENCE: [Python 3.12 — Mutable Sequence Types](https://docs.python.org/3.12/library/stdtypes.html#mutable-sequence-types) — Mutable Sequence Types와 Common Sequence Operations의 인덱스·슬라이스 규칙. 2026-10-25 관련 본문 재확인. Q-Net 범위·매핑 승인 근거가 아니다.

- `editorial:reference:fe7fcf8f-b807-5002-8e7d-39a53fcdd2ca` / DS-PY-TUTORIAL: [Python 3.12 — Data Structures](https://docs.python.org/3.12/tutorial/datastructures.html) — §5.1, §5.1.1, §5.1.2. 2026-10-25 관련 본문 재확인. Q-Net 범위·매핑 승인 근거가 아니다.

출제기준 참조는 module.json의 programme·conceptBinding·mappingReferences에 연결했다. 이전 고정 기록의 버전·PDF 위치를 승계했으며 이번에 공식 PDF를 재판독하지 않았다. PROPOSED/UNRESOLVED를 확정 출제범위로 승격하지 않는다. 전문가·저작권·정식 온톨로지/매핑·운영 공개는 HOLD다.


## draft-4 보충 읽기 — 연속 삭제 뒤의 다음 위치

[세 방법·10단계 종이 추적·자율 확인6개와 해설](multi-delete-case.ko.md)에서 원래 위치의 재사용, 뒤쪽부터 삭제, 삭제 뒤 현재 위치 재확인을 비교한다. 남은 항목의 상대 순서와 정렬·중복 제거·구현 비용을 구분한다. 기존7문항·4카드·2실습·30점에 합산하지 않는 설명이며 기존 코드·실행 영수증을 보존한다. 새 예제 실행은 없다.
