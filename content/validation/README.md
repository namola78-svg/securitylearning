# 공통 편집 정합성 검증 — 검토 제안

## 현재 통합 검증 — 2026-10-25 KST

C14·C15 [분류 대장](review/security-annotations.md)의 네 실습 근거 표는 설계 판단과 과거 함수 기록을 구분한다. C14/EX1의 공통 영수증 경로는 실행 증거로 사용하지 않고, C14/EX2·C15/EX2의 같은 흐름22호출은 한 번만 센다. 예약16호출을 더한 고유 과거38호출과 이번 실행0회를 구분하며 원천 표기2건 HOLD를 유지한다. 기존 검사기에 영수증/fixture/코드5개 해시·선언 정합성 검사를 보완했으며 원고나 과거 영수증을 수정하지 않았다.

C14·C15 대장에 PR82의 기존 종류/역할 검사까지 연결한 현재 후보는 [출처 종류 통합 기록](C14_C15_SOURCE_KIND_INTEGRATION_20261025.md)을 따른다. 원고·분류 대장은 보존하며 로컬201회귀·정식67문서 검사와 C14/C15 격리 변조4건을 구분해 기록한다. 아래 #78/#83의 기록은 각 원래 고정 입력의 결과다.

C14·C15의 후속 기존 분류·목표 연결은 [선택 원천 및 검토 대장](review/security-annotations.md)을 참조한다. 별도 `python3 scripts/security_annotation_review.py --check`가 읽기 전용 결속·재생성 검사를 수행한다. 정식 엔진67문서 범위와 별개이며 전문가·의미·공식 매핑 승인이나 새로운 학습 실행 근거가 아니다.

현재 기준은 Draft #78 HEAD `bee3cc45f494bf6a1060dd52cd865bc2c119f517`이다. [공유 계약과 정식 엔진 설명](SHARED_CASE_INTEGRATION_20261025.md), [C14·C15 검토 인계](../SECURITY_MODULE_HANDOFF_20261025.md), [이번 결과](../evidence/security-handoff/current-result.json), [171개 회귀 로그](../evidence/security-handoff/python-tests.txt)를 참조한다.

로컬에서 **JSON67개 정식 엔진 PASS / 17모듈·837자산 PASS / 공유1사례·11자산·1실습 PASS / Python171개 PASS(skip0)**다. 기존 목표 차이9건 REVIEW HOLD, 원격 실제 CI NOT_RUN, 제품·학습 예제 runtime NOT_RUN이며 전문가·권리·공식 매핑·공개 승인을 뜻하지 않는다.

정식 엔진 재현은 기존 hash lock을 설치한 CPython3.12/Linux x86_64 환경에서 `python scripts/content_schema_validation.py`와 `python -m unittest discover -s tests -p 'test_*.py' -v`를 실행한다. 의존성 누락은 NOT_RUN/실패이며 subset으로 대체 통과하지 않는다.

## 아래는 초기 PR69의 고정 입력·당시 결과

아래 PR67 기준700자산·105회귀·포인터12개 FAIL·정식 엔진 NOT_RUN은 역사 기록이다. 현재 #78의 837자산·171회귀·67문서와 혼용하지 않는다. 최초 결과와 검증 한계를 삭제하거나 현재 PASS로 덮어쓰지 않았다.

2026-10-25 KST. 적용 기준은 PR #67 HEAD `db7a2689a37931f7f57055570ade0af53967bc0c`이다. #60 이후 추가·동기화된 원고가 이미 있어 최신 17개 후보 모듈을 읽는다. 이 검증 규칙과 JSON 구조는 편집 도구의 제안이며 승인된 런타임 DTO·온톨로지·공개 gate가 아니다.

```bash
python3 scripts/content_integrity.py
python3 -m unittest discover -s tests -p 'test_content_integrity.py' -v
python3 -m unittest discover -s tests -p 'test_*.py' -v
```

검증기는 입력을 읽고 JSON을 stdout으로 출력한다. 정상은 exit 0, 결함·누락·설정 문제는 exit 1이다. 네트워크·패키지 설치·셸/SQL/학습 예제 실행·앱/API/DB 연결과 파일 수정은 수행하지 않는다. `--root`로 임시 복사본을 검사할 수 있다. 규칙과 고정 온톨로지 카탈로그는 검증기 소스와 같은 저장소 위치에서 읽으므로 검사 대상 콘텐츠가 카탈로그를 대체하지 못한다.

## 기존 검사와의 역할 대조

| 기존 근거 | 실제 범위 | 이번 처리 |
| --- | --- | --- |
| #53·#55 | C02·C03 편집 원고와 각 로컬 검사 기록 | 내용·ID·기록 유지, 공통 검사로 재실행 가능하게 함 |
| #56–#60 | 자료구조·DB 루틴·계획/성능·관계 모델·셸/OSI의 포장과 개별 로컬 검사 | 파일/목표/출처/권리/후보 연결의 공통 규칙을 추출 |
| **#54** | 공식 원천 검증 workflow·문서·테스트, content 변경 없음 | 콘텐츠 PR로 계산하지 않고 독립 원천 검증으로 구분 |
| `scripts/integration_contract_validation.py` | synthetic DTO V1과 구조 검사 subset | 기존 `_schema_errors` 재사용. 런타임 DTO나 기존 schema 수정 없음 |
| `scripts/ontology_validation.py` | synthetic 온톨로지 관계·버전·승인 경계 | 그대로 유지. 콘텐츠 형식을 이 fixture로 변환하지 않음 |
| C01/C04/C09-B/C11/C12/C15의 개별 `verify_*.py`·예제 | 합성 산술·문서 연산 모델·선택 로컬 실행 | 다시 구현하거나 실행하지 않음. 콘텐츠 링크를 읽는 것은 실행 통과 판정이 아님 |
| #61–#67 | 후속 원고 및 원천 동기화·17후보 색인 | 최신 부모에 포함된 내용 그대로 검사 |

원래 #53–#60의 실제 base/HEAD와 변경 경로를 조회했다. #53·#55–#60에는 저장소 공통 콘텐츠 검증기가 없었다. 기존 원고의 개별 검사는 설명된 범위의 근거이며 새 검증기의 통과 기록으로 전용하지 않는다.

## 공통 규칙

| 영역 | 거부 조건 및 해석 |
| --- | --- |
| 구조·신원 | 필수 객체/배열/문자열/boolean 누락·오타입, 중복 JSON 키·NaN/Infinity, moduleId 중복, 정의된 편집 sourceEntityId의 모듈 간 중복, 모듈 내 LO/B/Q/EX/자산/루브릭 ID 중복. 반복 참조와 버전별 snapshot의 같은 ID는 신규 정의 중복으로 세지 않음 |
| 목표·문제·답안 | 존재하지 않는 LO, 잘못된 sourceObjectiveIds, 후보 불일치, 문제/해설 권리 레코드 쌍 누락, 다른 문제의 답안 앵커, 답안 절의 modelAnswer/rationale 불일치, 루브릭 합계·총 배점 불일치 |
| 기존 표현 차이 | 원천 목표와 로컬 목표 차이는 같은 모듈 정정 대장의 ID·양쪽 목표 목록·보존 처리 기록과 일치해야 함. 기록된 차이는 경고/HOLD이며 의미 동등성·정확성 승인 아님. 목표를 억지로 붙이지 않은 `SCOPE_BOUNDARY_CHECK_NO_OBJECTIVE_FORCED` 문항 허용 |
| 파일·앵커 | content 밖으로 나가는 경로·symlink, 절대 경로·URL을 파일로 사용, 누락 파일, 없는/중복 명시 앵커, 잘못된 JSON 포인터·대상 ID. `jsonPointer`와 JSON 파일의 `fragment` 표기 모두 지원. 배열의 음수·선행 0·범위 밖 인덱스 거부 |
| 원천 snapshot | 선택 엔티티 배열의 정렬 JSON SHA-256, 각 source reference의 ID·의미 해시·포인터·명시된 Library 버전/수정 시각 일치. snapshot 내부 포인터와 원래 큰 bundle의 포인터를 구분. snapshot의 원래 포인터 대장으로 후자를 검증. 전체 HTML/ZIP/PDF 바이트 해시라고 주장하지 않음 |
| 온톨로지·출제기준 | PR31 고정 bundle에서 추출한 정의 개정/정의문·후보 ID·고정 커밋/경로/blob/포인터·검토 binding 해시, 매핑별 대상·원천·판·PDF 위치 일치. 후보에 실제 존재하는 매핑 집합만 허용. **C09-A에 M09를 생성하지 않고, M19를 C05–C07로 확장하지 않음** |
| 권리·승인·공개 | 각 자산의 rights UNKNOWN·verification HOLD·허가/권한 판단 null·전문가 HOLD·publishable false 필수. 출처의 UNKNOWN/HOLD 누락도 거부. PROPOSED/UNRESOLVED·canonical ID/승인 null·authority HOLD 유지. true·APPROVED·허가 부여·쓰기 수 증가를 통과로 승격하지 않음 |
| 색인 | 존재할 때 색인의 moduleId/후보·경로 집합·문항/목표/실습/카드/자산 수와 실제 콘텐츠 비교. 모듈 삭제나 카드/권리 레코드 누락을 묵인하지 않음 |

`editorial-integrity.schema.json`은 위 구조 제안이다. 기존 저장소의 dependency-free schema **subset** 검사기를 재사용한다. 사용하는 키워드는 type/required/properties/additionalProperties/const/enum/items/minItems/uniqueItems/minLength/pattern/minimum/$ref이다. **정식 JSON Schema 2020-12 엔진 실행은 NOT_RUN**이다. 외부 schema 엔진 적합성이나 모든 JSON Schema 기능을 구현했다고 주장하지 않는다. 구조 검사 뒤 교차 파일/의미 해시/승인 경계 검사를 별도로 수행한다.

## 고정 온톨로지 입력

`ontology-catalog.json`은 이 저장소의 PR31 커밋 `014315756832f43234e0d24351c703edc502cb4a`에서 아래 파일을 읽고 필요한 필드만 추출한 오프라인 비교 자료다.

| 원본 경로 | Git blob |
| --- | --- |
| `ontology/QNET_INFO_PROCESS_ENGINEER_REVISED_DRAFTS_20261020.json` | `39991e71476f53247f6335194806c80c72c50789` |
| `ontology/QNET_INFO_PROCESS_ENGINEER_VERSIONED_REVIEW_WORKSHEET_20261023.json` | `c6ac9e7f41e684b295d310ed105862ddc4ad788b` |

취득한 원본 바이트의 Git blob과 검토표 83개 subjectBindingSha256을 다시 계산해 일치함을 확인했다. 카탈로그는 17정의·38매핑·2공식 출처·83검토 binding ID/해시를 담는다. 코드의 SHA-256 고정값으로 카탈로그 누락/변조를 거부한다. 이 checksum은 검토 가능한 비교 기준이며 같은 PR에서 코드와 자료를 함께 바꾸는 공격까지 방지하는 독립 서명은 아니다. 기준 갱신은 별도 검토와 테스트·고정값 갱신이 필요하다. 공식 PDF 재취득/재해시는 수행하지 않았다.

## 이번 로컬 결과

- Python 3.12.14. 신규 콘텐츠 회귀 **66/66 PASS**, 기존 온톨로지/DTO **39/39 PASS**, 합계 **105/105 PASS**.
- 실제 부모 원고 검사: **FAIL, exit 1**. 17모듈·700자산 기록 검사, C02·C03 Q1–Q6의 `/questions/-1` **12개 오류** 검출. [결과 JSON](evidence/local-content-result.json), [테스트 로그](evidence/local-python-tests.txt).
- 원천/로컬 목표 차이 9건은 기존 정정 대장과 일치해 `PRESERVED_OBJECTIVE_VARIANT_REVIEW_HOLD` 경고. C02 4건·C03 5건이며 승인하지 않음.
- 정상 C12 검증과, 전체 원고를 임시 복사한 뒤 그 12개 포인터만 정정한 정상 대조 검사를 통과했다. **원래 원고는 수정하지 않았다.** 이는 원고의 의미·교육 효과·권리 승인이나 정상 운영 근거가 아니다.
- 변조/누락은 ID 중복, 목표/정답 연결, 음수 인덱스, 포인터/해시/판/정의, 승인 승격, 권리 누락, 파일·앵커·경로 이탈·symlink, 잘못된 JSON, 배점, CLI 실패 종료를 포함한다. 입력 바이트 보존과 network/subprocess 금지도 검사한다.
- 앱·빌드·브라우저·SQL·학습 예제·운영 DB·정식 schema 엔진: **NOT_RUN**. 제품 코드 변경 없음.

실제 콘텐츠 결함을 예외 목록에 넣거나 통과로 덮지 않는다. 신규 workflow의 실제 콘텐츠 단계도 이 부모 입력에서는 실행된다면 exit 1이 예상된다. 회귀 테스트 성공과 콘텐츠 통과는 서로 다른 결과다.

## CI 판정

`.github/workflows/content-integrity.yml`은 기존 제품 workflow와 별도로 표준 라이브러리 회귀 검사 후 실제 콘텐츠를 검사하고 실패해도 JSON 업로드를 시도한다. 기존 제품 검사·timeout·의존성·필수 검사 설정은 수정하지 않는다.

검증기 자체 출력의 `remoteCI=NOT_ASSESSED`는 이 로컬 파일 검사기가 GitHub 실행을 판정하지 않는다는 뜻이다. 원격 상태는 새 제출 HEAD의 Actions run/job/steps로 별도 기록한다. runner 미할당·steps 없음이면 원격 실제 검사는 **NOT_RUN**이며 로컬 통과를 원격 통과로 표시하지 않는다. 제출 시 관측은 PR 본문에 기록한다.

원고·기존 편집 ID·main·선행 Draft를 보존한다. 전문가/권리/매핑 승인, 공개·배포·앱/API·운영 DB 연결, 학습 evidence 쓰기는 수행하지 않는다. UNKNOWN/HOLD·publishable=false 유지.
