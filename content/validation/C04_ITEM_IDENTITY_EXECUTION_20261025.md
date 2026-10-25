# C04 값·항목·위치 사례: 독립 실행 회귀

2026-10-25 KST. 기준 PR #103, parent `64f909f440fe2659f18ad149f9bd56e058c648e5`.

## 변경과 재현

`tests/test_c04_item_identity_integrity.py`는 기존 `TeachingStack`, `TeachingQueue`, `TeachingList`를 직접 불러온다. 새 구현이나 값만 비교하는 대체 모델을 만들지 않는다. `Item(tag, value)`는 독자적인 가상 접수표 자료이며 Python 객체 동일성·메모리 주소·canonical ID가 아니다.

원고 `item-identity-case.ko.md`의 S1–S4/Q1–Q5/L1–L6 다섯 열을 읽어 실행한다. 각 행에서 이전 상태, 결과 코드, 반환 항목, 다음 상태를 각각 비교한다. 항목과 상태에는 tag와 value가 모두 포함된다. 연속 행은 같은 구조 인스턴스에서 실행하며 표 사이에는 새 인스턴스로 초기화한다. 허용된 연산만 파싱하고 `eval`을 사용하지 않는다. 행 누락·중복·순서 변경도 거절한다.

별도 B1은 리스트 시작 상태에서 L1/L2를 실행해 얻은 상태에서 출발한다. 원고 분기 문장의 현재 위치·removeAt 인자·다음 상태를 읽고, R18:K 반환과 `[R20:M, R17:K, R19:L]`을 확인한다. L3–L6 뒤에 분기를 연결하지 않는다. L1/L2 재생은 신규 표 행 수에 중복 합산하지 않는다.

```bash
python3 content/drafts/info-process-engineer/c04/verify_structure_examples.py --output legacy-result.json
python3 tests/test_c04_item_identity_integrity.py --receipt identity-result.json
python3 -m unittest discover -s tests -p 'test_c04_item_identity_integrity.py' -v
```

첫 명령은 기존 검증이고 둘째/셋째는 같은 신규 테스트 묶음의 직접 실행/CI 발견 실행이다. 두 번 실행했다고 테스트 수를 합산하지 않는다. 수집된 JSON은 실행 시각·Python 버전·입력 SHA-256·실제/기대 상태를 기록한다.

## 이번 실제 로컬 실행

| 범위 | 실제 결과 | 근거 |
| --- | --- | --- |
| 기존 trace-cases.json | 37단계 PASS | `evidence/c04-item-identity-execution/legacy-execution.json` |
| 기존 Python 기본 동작 비교 | 4건 PASS | 같은 기존 실행 영수증, 합계 41검사 |
| 신규 unittest | 15테스트 PASS, skip 0 | `new-tests.log`, `new-execution.json` |
| 신규 원고 표 | 15행 PASS (스택4/큐5/리스트6) | 신규 영수증 records |
| 별도 선택 분기 | 1개 PASS | branchRecords B1 |
| 추가 경계의 전후/반환 기록 | 30개 PASS | additionalBoundaryRecords, 표/분기 수와 별도 |
| unittest 발견 경로 | 같은 15테스트 PASS | `discovery-tests.log` |
| 원고·기존 코드/검증기·trace | 부모 Git blob 일치 | `input-preservation.json` |
| 기존 전체 573회귀·정식 schema 71문서 | 이번 작업에서는 NOT_RUN | #103의 과거 결과를 이번 실행으로 전용하지 않음 |
| 제품/브라우저/앱/API/운영 DB | NOT_RUN | 이 실행은 교육용 Python 예제에 한정 |

추가 경계는 리스트의 음수, bool(True/False), 실수, 문자열, None, 길이 초과 및 get/removeAt의 길이 인덱스 거절을 다룬다. 0·마지막 유효 위치·맨 끝 insert 성공과 빈 리스트 경계도 확인한다. 빈 리스트의 직접 assertion은 30개 기록 수에 추가하지 않는다. 큐 Q2는 FULL·반환 없음·상태 보존을 확인하고 Q3 명시적 제거 뒤 Q4를 별도 삽입으로 실행한다.

검사 민감도도 확인했다. 같은 K값을 가지지만 잘못된 R17 반환, 같은 K값을 가지지만 잘못된 R18 생존, FULL 대신 오래된 항목을 밀어내는 큐의 세 가상 결함은 각각 반환 항목·다음 상태·결과 코드 비교에서 검출된다. 이전 상태의 식별표 순서 변경도 실행 전에 검출된다. 결함 클래스는 테스트 안에만 존재하며 기존 교육 코드는 수정하지 않는다.

## 자율 확인 6개와 실행 계약 대조

원고의 여섯 답안 예시를 직접 읽어 아래 실행 사실과 대조했다. 각 행은 독립 이름의 회귀로 남긴다. 자동 검사는 답안의 핵심 사실을 확인하며 자유로운 모든 한국어 표현의 의미 동등성·교육 효과를 자동 판정하지 않는다.

| 확인 | 실행 근거와 해설 대조 | 회귀 |
| --- | --- | --- |
| 1 | S2는 R18 반환/R17 생존, Q3는 R17 반환/R18 생존. 두 반환값 K의 일치가 같은 접수표임을 뜻하지 않음 | test_answer_1_* |
| 2 | Q2는 FULL이고 상태 유지. Q3의 제거 후 Q4는 OK. 자동 제거·재시도 없음 | test_answer_2_* |
| 3 | L4는 OK이며 R17을 반환. L1에서 선택한 R18은 다음 상태에 남아 선택 의도는 미충족 | test_answer_3_* |
| 4 | R18은 L2 직후 위치2, L5 직전 위치1. 식별표/값은 보존됨 | test_answer_4_* |
| 5 | 길이3에서 removeAt(3)는 INDEX_ERROR/상태 유지. 같은 상태의 insert(3, 항목)는 OK | test_answer_5_* |
| 6 | 결과 코드·반환 내용·남은 내용으로 축약한 S2/Q3 기록은 동일. 식별표를 포함하면 구분됨 | test_answer_6_* |

원고의 여섯 해설과 실행 계약 사이에 불일치를 발견하지 않았다. 확인6의 업무 완료·내구성·동시 처리·진본성 미입증 한계도 그대로 유효하다. 테스트에 접수표 식별표를 넣었다고 실제 업무의 신원·권한·원자성을 증명하지 않는다.

## CI·보존·승인 경계

기존 editorial workflow에 신규 테스트 경로 trigger와 두 실행 step, 두 결과 artifact 경로만 추가한다. 기존 회귀 step·정식 엔진 step·의존성·timeout·permissions·runner는 보존한다. 신규 테스트는 기존 `test_*integrity.py` 및 `test_*.py` 발견에도 포함된다. 직접 실행 step은 기존37/4와 신규15/분기의 영수증을 분리해 남기는 목적이며, 중복 실행을 신규 검사 수로 합산하지 않는다.

기존 원고, Teaching 구현, verify_structure_examples.py, trace-cases.json, 과거 execution.receipt.json, module/practice, ontology/매핑/권리 상태는 수정하지 않는다. 기존 원고의 ‘수작업/미실행’ 문장은 집필 당시 사실로 보존하며 이번 실행 범위는 이 별도 문서와 새 영수증으로 기록한다. 새 예제 실행을 과거 영수증에 덮어쓰지 않는다.

전문가 승인 **HOLD**, 권리 **UNKNOWN/HOLD**, 정식 온톨로지/공식 매핑 **HOLD**, 운영 공개 **HOLD**, `publishable=false` 유지. 승인·학습자 evidence/canonical 쓰기·병합·공개·배포·CI 재실행·계정 결제/runner 설정 변경은 수행하지 않는다. 새 Draft의 원격 run/job/steps 결과는 PR 본문에 별도 관찰하며 로컬 PASS를 원격 PASS로 표시하지 않는다.
