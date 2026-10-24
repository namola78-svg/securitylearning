# 학습 안내 sidecar 공통 검증 — 편집 제안

고정 기반은 검증 PR #82 `a8e7e68c7c7446b55c45fb7149e2406158b27cb0`와 C02 집필 PR #81 `bfe31a351ff889c28e7ba35f9c4ace7cbee2b2a4`다. 두 작업을 새 검토 브랜치에서 결합하며 기존 브랜치/main을 병합·수정하지 않는다. #81 원고와 그 개별 QA 기록을 재사용하고 공통 검사에 빠졌던 안내 JSON 두 개를 추가한다. 승인된 런타임 DTO가 아니다.

작업 중 추가된 #83 `06bc9164bcd6cc418e5e220404e65b8d092469c8`의 경로와 검사 코드를 대조했다. 그 작업은 C14/C15 선택107개 분류와 결정적 검토 대장을 결속하는 범위이며 C02 안내 두 JSON의 계약/검사와 다르다. 양쪽은 기존 Checker/포인터/해시를 재사용한다. #83의 대장·원형·191회귀를 이번 범위에 가져오거나 통과 수에 더하지 않았다.

## 기존 검사와 이번 보강

| 기존 근거 | 기존 범위 | 이번 처리 |
| --- | --- | --- |
| #81 안내 원본/연결 QA | 선택 원형92개·해시·안내 경로·문구/목표 관계의 로컬 영수증 | 원고/영수증 보존, 반복 가능한 공통 코드·회귀로 전환 |
| #82 공통 검사와 정식 엔진 | 모듈/공유67문서, 출처 ID·kind·역할 | 그대로 재사용, 안내 metadata/source 두 문서를 추가해69문서 |
| #80 사람 검토 대장 | C02/C03 목표 차이9건 HOLD, 입력12파일 해시 | #81 입력에 맞게 결정적으로 재생성, 사람 판정0 유지 |
| 원고의 선언된 투영 해시 | 투영 알고리즘 전체가 정의되어 있다고 확인하지 않음 | 전체 captured value 해시와 독립 비교; objectiveTextSha256만 명시된 JSON 문자열 방식으로 확인 |

## 공통 규칙

`learning_guide_integrity.py`는 기존 Checker의 로컬 경로/앵커·포인터·중복 검사·의미 해시·권리 경계와 출처 종류 검사를 재사용한다. `content_integrity.py`에서 자동 호출한다. 모듈의 `learningGuide*` 파일 선언 또는 실제 learning-guide.json을 찾으면 검사하며, 소유 모듈이 없는 안내 sidecar도 거부한다.

- module 후보·programme·locale, 고정 conceptBinding/mappingReferences 의미 해시와 로컬 참조의 일치. 세 안내 파일 각각의 개별 자산 권리 레코드 필수.
- 안내 metadata/source의 원천 버전/수정 시각/개정·파일 별칭 일치. snapshot15 모듈 원천과 안내 capture17을 억지로 같은 판으로 만들지 않는다.
- 원본92개 값의 각 의미 해시와 배열 해시, 중복 원래 포인터, 지원 컬렉션/포인터 문법, local pointer의 실제 값/원래 위치/ID/해시 일치. 큰 원천의 sourcePointer와 선택 배열의 jsonPointer를 혼동하지 않는다.
- 목표·문제·활동·편집 개념의 ID 집합/중복과 종류, 본문 블록/분류/활동 참조, 로컬 문제/정답/카드/실습 파일·앵커, 공유 실습 별도 참조, 계산한 수와 선언 수의 일치.
- 질문/답안/해설을 `{prompt, answer, explanation}`으로 독립 대조한다. 문구가 일치하는 문항은 양쪽 목표 교집합을 확인하고, 목표별 확인 문제는 문구 일치까지 충족한 항목만 선택한다. 기존 문구 차이 주석은 원래 로컬 목표/HOLD를 보존하며 Q6 범위 확인에는 목표를 강제하지 않는다.
- 목표 문구 차이를 PROPOSED로 바꾸거나 held 문항을 일치한 확인 문제로 승격하지 않는다. 구분되지 않은 전체 본문 참조가 정밀 블록 앵커라고 주장하는 경우도 거부한다.
- 원고의 개념/연결은 PROPOSED, canonical ID/관계/승인 null, wrapper/기술출처 권리 UNKNOWN·공개 HOLD, publishable=false 필수. 전문가 승인·canonical 쓰기·학습자 진단/역량/증거·자동 채점/실행/문항 수 증가는 허용하지 않는다.

14개 원본 본문 분류 행에는 처음부터 rightsStatus가 없다. 원형을 수정하거나 UNKNOWN 값을 원래 있었던 것처럼 추가하지 않는다. 이 행들은 필수 UNKNOWN/HOLD 원천 wrapper 아래에서만 보관하며 행 자체 권리가 확인됐다는 뜻이 아니다. 다른 captured 값의 rightsStatus 누락은 거부한다. 원본 분류에 추가된 승인/권리 주장을 허용하지 않는다.

공유 블록의 `conceptHintsFromObjectives`에 선택 원형에 없는 다른 단원 개념1개가 남아 있다. 독립 원형을 취득·검증했다고 주장하거나 C02 개념으로 승격하지 않고 `guideUncapturedContextConceptsOnHold`에 명시한다. 이 목록은 기존 목표 경고9건과 다른 보류 대상이다. 정의를 새로 만들거나 canonical 관계를 만들지 않는다.

## 실행과 결과 해석

```bash
python3 scripts/content_integrity.py
python3 scripts/editorial_review_handoff.py --check
python3 -m unittest discover -s tests -p 'test_learning_guide_integrity.py' -v
python scripts/content_schema_validation.py
python -m unittest discover -s tests -p 'test_*.py' -v
```

정식 엔진은 기존6의존성 hash lock의 CPython3.12/Linux x86_64 환경에서 별도 실행한다. full engine에 `learning-guide.schema.json`의 두 정의를 연결하고 source schema 해시도 결과에 기록한다. stdlib 검사 통과만으로 정식 엔진 통과를 표시하지 않는다. 두 명령 모두 파일을 읽으며 네트워크/예제/학습자 데이터 쓰기를 하지 않는다.

검증 대상은 기존67문서+안내2문서=69다. 원형92개는 선택 레코드 수이며 독립 학습 콘텐츠/문항/권리 승인 수가 아니다. 새 가상 해설4개를 문항·실습에 다시 합산하지 않는다. 전체 모듈은17/840자산, 공유1사례/11자산/1실습은 별도다.

기존 회귀의 전체 문서 수67을 검사하는 두 assertion은69로 갱신했다. 그 초기 실패 로그를 보존한다. 기존 인계 회귀3건은 변경된 문항/목표가 이제 안내 정합성 단계에서 먼저 거부되어 대장 생성의 선행 검사 실패를 확인하도록 강화했다. 인계 기준 HEAD 표지는 최초 인계 표지임을 명확히 하고 현재 입력 최신성은 해시로 확인한다.

원시 결과·회귀 로그·바이트 보존 영수증은 `evidence/learning-guide/`에 있다. 원격 CI는 새 PR의 실제 run/job/runner/steps로 별도 판정한다. runner가 없고 steps=[]이면 NOT_RUN이다. 로컬 PASS는 원격/제품/교육 효과/권리 승인 근거가 아니다.

원고197파일과 편집 ID·정답·배점·목표 관계는 고정 #81/#82 조합과 바이트가 같다. 공식 PDF/Library 원본을 새로 취득·판독·재해시하지 않았다. 다른 미취득 컬렉션, 전문가/저작권 허가/정식 온톨로지·매핑/공개는 HOLD다. 앱/API/운영 DB 연결, canonical/학습 evidence 쓰기, 배포·결제·runner/필수 검사 설정 변경은 하지 않는다.
