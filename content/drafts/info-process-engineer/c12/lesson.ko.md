# 셸 스크립트

명령 파일·해석기·인자·호출 방식을 나누어 읽기

모듈 `editorial:20261024:shell-script-file:1` / 저장소 원고 draft-1 / 후보 C12 정의 draft-2 / ko-KR

정보처리기사 · 전문가 검토 HOLD · 권리 UNKNOWN/확인 HOLD · 정식 온톨로지·매핑 승인 HOLD · 운영 공개 HOLD

기존 통합 교재의 독자 집필 원고·사례를 재사용했다. 원고의 기존 ID를 유지하며 신규 집필로 중복 집계하지 않는다.

<a id="objectives"></a>
## 학습목표

- LO1: 스크립트 파일과 명령을 해석하는 셸을 구분한다.
- LO2: sh file 방식과 실행 파일 직접 호출의 조건을 구분한다.
- LO3: 인자·표준 출력·표준 오류·종료 상태를 관찰한다.

<a id="concept"></a>
## 개념 설명과 사례

<a id="block-1"></a>
### 파일과 셸의 관계

이 단원은 셸 명령을 담은 파일을 셸이 읽어 실행하는 경우를 다룬다. dash 배포판 매뉴얼과 Bash 배포 문헌에서 파일 입력·명령 인자 방식을 참고했다. 문자열·표준 입력으로 실행되는 모든 명령을 파일 기반 스크립트와 자동 동일시하지 않는다.

<a id="block-2"></a>
### 해석기를 지정하는 호출과 직접 호출

sh lesson.sh NAME은 선택한 sh가 파일을 읽는 방식이다. 이 예제에서는 읽을 수 있는 파일을 넘기며 실행 비트가 없는 상태도 관찰한다. ./lesson.sh처럼 직접 호출할 때의 실행 권한·해석기 선택 조건과 나누어 읽는다. 두 호출 방식을 모든 운영체제에서 동일하게 일반화하지 않는다.

<a id="block-3"></a>
### 자체 예제의 계약

예제는 비어 있지 않은 인자 하나를 받으면 인사 문장을 표준 출력에 쓰고 0으로 끝낸다. 인자가 없거나 비었거나 둘 이상이면 사용법을 표준 오류에 쓰고 2로 끝낸다. 종료값 2는 이 학습 예제가 정한 값이다. 데이터를 파일에 저장하거나 외부 명령을 실행하는 예제가 아니다.

<a id="block-4"></a>
### 인자를 인자로 유지한다

본문의 큰따옴표로 묶인 $1과 고정된 printf 형식을 따라 읽는다. 호출 시 'A B'를 하나의 인자로 넘기면 공백을 가진 문자열 하나로 출력한다. 실제 관찰은 아래 로컬 dash·Bash 결과로 한정하며, POSIX 규범 전체나 모든 Bash 확장을 검증했다는 뜻이 아니다.

<a id="block-5"></a>
### 호출과 관측을 분리하기

| 부분 | 예제에서의 의미 |
| --- | --- |
| lesson.sh | 명령을 담은 파일 |
| sh lesson.sh 'A B' | 선택된 sh가 파일을 읽고 인자 하나를 받음 |
| $# / $1 | 인자 수 / 첫 인자 |
| printf의 정상 출력 | 표준 출력에 인사 문장 |
| 오류 출력·exit 2 | 표준 오류에 사용법, 예제가 정한 실패 상태 |

<a id="block-6"></a>
### 문헌과 실행 환경의 구분

**아래는 원본 원고가 기록한 당시의 상태다.** 표 안의 ‘이번’은 그 집필 회차를 가리킨다. 현재 웹 접근 결과·현재 실행 결과와 동일시하지 않는다.

| 근거 | 이번 상태 |
| --- | --- |
| POSIX 2024 공식 HTML | 403으로 본문 미확보. 이전 검토 이력과 구분 |
| GNU Shell Scripts 웹 문서 | 시간 초과로 본문 미확보 |
| Debian dash / Ubuntu Bash 매뉴얼 | 선택 절 읽음. 배포 문헌으로 기록 |
| 로컬 실행 | dash 0.5.12-6ubuntu5와 Bash 5.2.21에서 각 7사례 실행 일치. 직접 호출 조건 2건도 관찰. |

<a id="block-7"></a>
### lesson.sh

[lesson.sh](lesson.sh)에 원문과 마지막 개행을 저장했다.

```sh
#!/bin/sh
# 자체 작성 입문 예제: 정확히 하나의 비어 있지 않은 인자를 받는다.
if [ "$#" -ne 1 ] || [ -z "$1" ]; then
    printf '%s\n' '사용법: sh lesson.sh NAME' >&2
    exit 2
fi

printf '안녕하세요, %s\n' "$1"
exit 0
```

- 코드의 /bin/sh는 이 환경에서 dash를 가리킨다. 로컬 Bash 실행은 별도 해석기로 파일을 읽는 방식으로 비교한다.
- sh file의 실행과 파일 직접 호출을 구분하여 관찰한다. Windows 등의 실행 조건은 이번 검증 범위가 아니다.
- GNU 웹 매뉴얼·POSIX 본문 미확보 상태와 기존 C12의 평가 깊이·판 사이 의미 검토는 해결로 처리하지 않는다.

<a id="block-8"></a>
### 원고에 기록된 실행 근거

이 블록은 원본 교재의 **과거 실행 기록**이다. 원본 JSON은 source.snapshot.json에 보존했다. 현재 결과는 [execution.receipt.json](execution.receipt.json)에 별도로 기록한다. 원본 PASSED는 이번 저장소 작업의 실행 판정이 아니다.

<a id="block-9"></a>
### 셸 인자 사례

| 사례 | 인자 배열 | 종료 상태 | stdout | stderr |
| --- | --- | --- | --- | --- |
| S01 인자 없음 | [] | 2 | "" | "사용법: sh lesson.sh NAME\n" |
| S02 한글 인자 | ["온톨로지"] | 0 | "안녕하세요, 온톨로지\n" | "" |
| S03 공백을 가진 인자 하나 | ["A B"] | 0 | "안녕하세요, A B\n" | "" |
| S04 빈 인자 | [""] | 2 | "" | "사용법: sh lesson.sh NAME\n" |
| S05 대시로 시작한 인자 | ["-n"] | 0 | "안녕하세요, -n\n" | "" |
| S06 두 인자 | ["A", "B"] | 2 | "" | "사용법: sh lesson.sh NAME\n" |
| S07 별표 문자열 인자 | ["*"] | 0 | "안녕하세요, *\n" | "" |

[shell-cases.json](shell-cases.json)은 원본 7개 사례의 값을 보존한다.

## 현재 검증과 해석의 경계

[verify_shell_example.py](verify_shell_example.py)는 원본 스크립트와 7사례를 임시 폴더로 복사해 선택된 로컬 셸로 읽는다. `python3 verify_shell_example.py`로 실행하면 현재 영수증을 표준 출력으로 낸다. 원고 파일의 실행 비트를 바꾸지 않으며, 임시 복사본에서만 0600과 0700 호출 조건을 비교한다.

인자는 subprocess 배열로 전달하며 eval·명령 문자열 결합을 사용하지 않는다. 최소 환경을 명시해 부모의 BASH_ENV 등 시작 파일 설정을 승계하지 않는다. 이 처리는 한정된 학습 예제를 재현하기 위한 것으로 일반 명령 실행 보안 정책을 승인하는 것이 아니다.

원고가 기록한 POSIX 403·GNU 시간 초과는 과거 집필 회차의 취득 결과다. 이번에는 배포판 매뉴얼의 관련 본문과 이전 C12 근거 보강 기록을 읽었고 POSIX/GNU 원문은 새로 취득하지 않았다. 이전 온톨로지 회차의 POSIX 지정 절 확인을 취소하지도, 이번 신규 확인으로 계산하지도 않는다. 전체 규격·모든 Bash 확장·평가 깊이·판 사이 의미 동등성은 미승인이다.

## 혼동하기 쉬운 점

- 파일을 읽는 sh와 스크립트 파일 자체를 같은 것으로 보기.
- sh file로 읽는 경우에도 항상 실행 비트가 필수라고 생각하기.
- 큰따옴표·인자 수·출력 경로를 무시하고 결과만 보기.
- 몇 개 셸 예제의 통과를 전체 POSIX·운영체제 호환성으로 확대하기.

<a id="review-cards"></a>
## 복습 카드

| 카드 | 앞면 | 뒷면 |
| --- | --- | --- |
| FC1 | 스크립트 파일과 셸의 관계? | 파일에 담긴 명령을 셸이 읽어 해석·실행한다. |
| FC2 | 파일 읽기 호출의 예? | sh lesson.sh NAME. 선택된 sh가 파일을 읽는다. |
| FC3 | 관측해야 할 세 결과? | 표준 출력·표준 오류·종료 상태. |
| FC4 | 두 셸 예제 통과의 한계? | 해당 환경·예제의 결과이며 전체 규격 적합성·다른 운영체제를 보장하지 않는다. |

<a id="practice"></a>
## 연습과 실습

[practice.ko.json](practice.ko.json)의 6문항과 1실습을 풀고 [answers.ko.md](answers.ko.md)로 근거를 비교한다.

문항 12점과 실습 8점은 교육용 편집 배점이다. 자동 채점·합격선·역량 판정·학습자 evidence 쓰기는 없다.

<a id="ontology"></a>
## 온톨로지와 출제기준 참조

| 후보 | 판·모드 | 물리 PDF 위치 | 연결 수준 | 현재 상태 |
| --- | --- | --- | --- | --- |
| M12 | 2026 필기 | 8쪽 | LEAF | PROPOSED / UNRESOLVED / HOLD |
| M22 | 2027-2029 필기 | 7쪽 | LEAF | PROPOSED / UNRESOLVED / HOLD |

후보 정의·판·근거 위치는 PR31 고정 기록에서 승계했다. 공식 PDF 재취득·재해시·본문 대조는 이번에 수행하지 않았다. 원천 위치 확인은 공식 매핑·출제범위 승인과 다르다.

구판 shell script와 신판 쉘 스크립트의 표기를 보존한다. 구판 네트워크 7 계층을 신판 OSI 계층형 모델의 동의어로 자동 승인하지 않는다. 판 사이 평가 깊이와 의미 동등성은 별도 검토 대상이다.

[짝 모듈](../c13/lesson.ko.md)은 별도의 독립 학습 주제다. 정식 선수 학습 관계 승인이 아니다.

## 출처와 독자 집필 구분

기술 원천의 관련 절을 읽고 의미를 요약했다. 가상 호출·인자 사례와 문제·해설·카드·실습은 기존 독자 집필 자료다. 공식 기준 문장·기출문제·논문 그림·문서 예제를 복제하지 않았다. 권리 주체·허가·공개 권한은 아직 확인되지 않았다.

| 기술 자료 | 근거 위치 | 용도 |
| --- | --- | --- |
| [SH1](https://manpages.debian.org/bookworm/dash/dash.1.en.html) | Overview; Invocation; Quoting; positional parameters; printf | 제한된 기술 참고 / 공식 매핑 승인 아님 |
| [SH2](https://manpages.ubuntu.com/manpages/noble/man1/bash.1.html) | DESCRIPTION; ARGUMENTS; COMMAND EXECUTION | 제한된 기술 참고 / 공식 매핑 승인 아님 |

단원·내용 블록·문제·카드·실습별 원본 편집 ID·snapshot 포인터·해시는 [module.json](module.json)과 [source.snapshot.json](source.snapshot.json)에 연결했다. 학습목표 연결은 AI 편집 제안이다.


---

## draft-2 원고 보완 — 2026-10-25

위 본문은 draft-1의 원문이다. 당시 문항 수·배점·문헌 취득·실행 상태는 역사 기록으로 보존했다. 기존 문항·실습·루브릭·코드·실행기·receipt·초기 snapshot·도식을 유지하고 아래 추가분과 현재 메타데이터를 함께 읽는다.

이번 원본은 통합 교재 version 13이다. 선택 원본 엔티티만 별도 고정했다. 별도 개념 분류 컬렉션은 이번 반영·정식 온톨로지 승인에 포함하지 않는다.

### 추가 목표 LO4

인용된 파일 경로·입출력·명시적 종료 상태를 함께 확인하고 파이프라인의 최종 상태와 개별 실패를 구분한다.

<a id="source-block-10"></a>

### 두 번째 스크립트: 가상 파일 하나를 읽는다

새 read_one_file.sh는 파일 경로 인자 하나를 받고 일반 파일이면 cat의 표준 입력 리다이렉션으로 읽어 표준 출력에 전달한다. 원본을 수정하는 명령은 넣지 않았다. 인자 수가 틀리거나 일반 파일이 아니거나 읽기 명령이 실패하면 예제에서 정한 코드로 끝낸다.

이전 인사 스크립트의 exit 2와 다른 계약이다. 새 코드의 64·66·74도 모든 셸에 공통인 필수 의미로 외우지 않는다. 이 예제는 읽을 파일이 신뢰된 임시 시험 자료라는 조건에서 실행했다. 실제 파일 접근 권한·심볼릭 링크·경합·표준 출력 실패 전체를 보장하는 도구가 아니다.

원고 ID: `editorial:block:bb1a01ca-2241-51c2-8bcc-8aae5b26cf7d`.

<a id="source-block-11"></a>

### 새 스크립트의 입출력·종료 계약

| 조건 | 표준 출력 | 표준 오류 | 종료 상태 |
| --- | --- | --- | --- |
| 정상 일반 파일 | 파일 내용 | 없음 | 0 |
| 인자 수가 1 아님 | 없음 | ONE_FILE_ARGUMENT_REQUIRED | 64 |
| 일반 파일이 아님 | 없음 | REGULAR_FILE_REQUIRED | 66 |
| cat 명령 실패 | 일부가 이미 나왔을 수도 있음 | READ_FAILED와 명령 자체의 오류 가능 | 74 |

자체 작성 교육용 자료. 각 행의 반환값과 남은 상태를 함께 확인한다.

원고 ID: `editorial:block:6ab658a1-5c67-559b-b48d-e964856f4c74`.

<a id="source-block-12"></a>

### 경로를 인자로 유지하고 옵션 해석과 구분한다

큰따옴표로 묶인 "$1"은 경로의 공백·별표를 분할·파일명 확장 대상으로 만들지 않도록 한다. 코드의 cat < "$1"은 경로를 cat의 옵션 인자로 넘기는 대신 셸이 열어 표준 입력으로 연결한다. -report.txt라는 이름도 이 예제에서는 파일 경로로 처리한다.

큰따옴표가 파일 존재·읽기 권한·경로 신뢰성까지 보장하는 것은 아니다. [ -f "$1" ] 검사와 실제 읽기 사이에 대상이 달라질 수 있고, 정상 파일이라도 읽기 명령은 실패할 수 있다. 그래서 if cat ...의 결과를 보고 성공과 실패를 명시적으로 반환한다.

원고 ID: `editorial:block:06385038-bbc8-5357-bffe-ad8da71c902b`.

<a id="source-block-13"></a>

### 교육용 파일 읽기 스크립트

```sh
#!/bin/sh
# Original teaching contract: one regular-file operand; read without modifying it.
if [ "$#" -ne 1 ]; then
    printf '%s\n' 'ONE_FILE_ARGUMENT_REQUIRED' >&2
    exit 64
fi
if [ ! -f "$1" ]; then
    printf '%s\n' 'REGULAR_FILE_REQUIRED' >&2
    exit 66
fi
if cat < "$1"; then
    exit 0
else
    printf '%s\n' 'READ_FAILED' >&2
    exit 74
fi

```

- 패키지 read_one_file.sh와 같은 코드다. 신뢰된 PATH의 cat을 사용한다는 전제가 있다.
- 시험은 해석기 경로로 파일을 읽어 실행했다. 직접 실행 권한·shebang 동작을 이번에 재시험한 것은 아니다.
- 출력 중 일부가 전송된 뒤 실패하면 이미 출력한 데이터를 되돌리지 못한다. 원자적 출력 도구가 아니다.

원고 ID: `editorial:block:c4ad7f9c-98ef-55b6-96e6-fc2097d3d359`.

<a id="source-block-14"></a>

### 같은 기대값을 두 해석기에서 대조한 결과

| 사례 | 기대 종료값 | 두 해석기 결과 |
| --- | --- | --- |
| plain.txt | 0 | dash·Bash 모두 출력/오류/상태 일치 |
| two words.txt | 0 | dash·Bash 모두 출력/오류/상태 일치 |
| report*.txt | 0 | dash·Bash 모두 출력/오류/상태 일치 |
| -report.txt | 0 | dash·Bash 모두 출력/오류/상태 일치 |
| 학습.txt | 0 | dash·Bash 모두 출력/오류/상태 일치 |
| missing | 66 | dash·Bash 모두 출력/오류/상태 일치 |
| no arguments | 64 | dash·Bash 모두 출력/오류/상태 일치 |
| two arguments | 64 | dash·Bash 모두 출력/오류/상태 일치 |
| directory | 66 | dash·Bash 모두 출력/오류/상태 일치 |
| injected cat failure | 74 | dash·Bash 모두 출력/오류/상태 일치 |

자체 작성 교육용 자료. 각 행의 반환값과 남은 상태를 함께 확인한다.

원고 ID: `editorial:block:69c41175-2572-5a61-8c4f-bcd77154dba8`.

<a id="source-block-15"></a>

### 마지막 명령의 성공을 앞 명령의 성공으로 바꾸지 않는다

별도 관찰 명령 false | true 뒤에 곧바로 status=$?를 저장하고 출력했다. 이번 기본 호출의 dash와 Bash에서 파이프라인 상태는 0이었다. 앞 명령 false가 실패했어도 마지막 true의 상태와 다르다. pipefail을 요청하지 않은 이 두 실행 조건의 관찰이며 모든 셸·옵션의 동일 동작을 주장하지 않는다.

파일 읽기 스크립트의 if cat ...은 검사할 명령을 조건에 직접 둔다. 실패를 출력 뒤의 성공한 printf 상태로 덮어쓰지 않고 exit 74로 전달한다. set -e 한 줄이나 마지막 출력만으로 모든 실패 처리가 완성된다고 설명하지 않는다.

읽기 실패 분기는 임시 PATH에 둔 가상 cat이 5를 반환하도록 하여 관찰했다. 실제 권한 거부나 디스크 오류를 발생시킨 시험은 아니다. 공백·별표·앞 하이픈·한글 파일명, 누락·인자 수·디렉터리도 자체 임시 자료로 확인했고 종료 후 시험 폴더를 제거했다.

원고 ID: `editorial:block:45cb5845-6b7d-5008-a96f-82de2761867b`.

<a id="source-block-16"></a>

### 2026-10-25 로컬 셸 예제 실행 기록

**이전 원고 실행 기록.** 원형은 현재 source snapshot에 보존했다. 이전 passed 플래그·입력 파일 해시를 현재 관찰로 재사용하지 않는다. 이번 파일 읽기의 새 관찰은 file-read.receipt.json을 따른다. 초기 인사 예제는 재실행하지 않았다.

원고 ID: `editorial:block:eca49bff-6a52-53f8-ae8f-e5796ef2d8f5`.

<a id="additional-cards"></a>

### 추가 복습 카드

| ID | 앞면 | 뒷면 |
| --- | --- | --- |
| FC5 | 큰따옴표로 경로를 묶어도 별도로 확인할 것은? | 파일 대상·권한·신뢰성·경합과 실제 명령의 종료 결과다. |
| FC6 | 파이프라인 0이 의미하지 않는 것은? | 모든 구성 명령의 성공을 자동으로 의미하지 않는다. 선택한 셸·옵션의 상태 규칙을 확인한다. |

### 새 실행과 원고의 이전 기록

[스크립트](read_one_file.sh)·[재구성 사례](file-read-cases.json)·[실행기](verify_file_read.py)·[현재 receipt](file-read.receipt.json). 자체 임시 자료의 20회 읽기·구문 2회·기본 파이프라인 2회가 일치했다. 임시 자료를 삭제했으며 초기 인사 예제의 실행은 갱신하지 않았다. 원고의 결과 표는 원고 관찰이고, 현재 결과는 새 receipt에서 구분한다.

새 입력·검증기는 원고 코드·표·계약에서 명시적으로 재구성했다. 보지 못한 원래 파일·입력 바이트·해시와 같다고 주장하지 않는다. 가상 cat 반환 실패는 실제 권한·디스크·출력 장애·부분 출력 복구 시험이 아니다. 직접 실행·symlink·경합·원자적 출력·네트워크·POSIX 적합성은 검증하지 않았다.

### 원천 사실과 교육 설명의 구분

추가 설명의 기술 원천은 아래 선택 절이다. 설명·가상 입력·반례·문제·실습은 독자 교육 자료이며 공식 출제기준·기출문제를 복제하지 않았다. 초기 문헌 취득 기록은 당시 사실로 남겼다. 배포판 매뉴얼 확인은 POSIX 규범 전체 검증이 아니다.

- `editorial:reference:a42a845f-5deb-5a6c-a7f7-42c07fad4d46` / NS-DEBIAN-DASH: [Debian bookworm — dash(1)](https://manpages.debian.org/bookworm/dash/dash.1.en.html) — Quoting; Redirections; Command Exit Status; Pipelines. 2026-10-25 관련 본문 확인. 공식 시험 범위 승인이 아니다.

기존 conceptBinding·programme·mappingReferences·officialSourceRecords의 정의·판·PDF 위치를 그대로 승계했다. 공식 PDF 재판독·판 사이 의미 동등성·출제 깊이를 승인하지 않았다. 모든 연결 후보는 PROPOSED/UNRESOLVED, rights UNKNOWN, publishable=false, 전문가·저작권·정식 온톨로지/매핑·운영 공개 HOLD다.
