# 공유 사례 계약과 정식 엔진의 통합 검증

2026-10-25 KST. 최종 기준은 PR #76 HEAD `9bd0e46420c3b3759686672a64fde5a93a98fb9d`다. 작업 시작 시 #75의 통합 원고·포인터 정정을 재사용했고, 작업 중 제출된 #76의 C02/C03 공유 연결 원고도 그대로 승계했다. 기존 통합·정정·집필을 다시 구현하지 않았다. #75 기준 예비 결과는 별도 preflight-pr75 파일로 보존하고 현재 입력으로 재실행했다. #74 최종 HEAD `a427f3e5dca355416335296d6a2fb1dbf4c5e0d9`의 정식 엔진·해시 잠금·workflow·실행 이력을 검증한 바이트로 가져온 뒤 공유 사례 검사를 연결했다. main과 원본 PR 브랜치를 병합·수정하지 않은 단일 부모의 별도 Draft다.

## 범위와 재현

```bash
python3 scripts/content_integrity.py
python3 -m unittest discover -s tests -p 'test_*integrity.py' -v
# #74의 hash lock을 설치한 CPython3.12/Linux x86_64 환경
python scripts/content_schema_validation.py
python -m unittest discover -s tests -p 'test_*.py' -v
```

새 `shared_case_integrity.py`는 기존 Checker의 JSON 구조·경로/앵커·ID·출처 의미 해시·권리/승인 검사를 재사용한다. 기존 `editorial-integrity.schema.json`·온톨로지 카탈로그·원고는 보존하고 `shared-case.schema.json`에 공유 metadata/case/practice의 별도 제안 구조를 추가했다. 정식 엔진은 두 schema의 로컬 `$defs`를 결합해 실제 문서 종류별 진입점으로 검증한다. 외부 참조·네트워크 schema 조회·의존성 누락 시 통과 대체는 계속 거부한다.

| 현재 검사 | 로컬 결과 |
| --- | --- |
| 등록 모듈 | **17모듈·837자산 PASS** |
| 별도 공유 사례 | **1사례·11자산·1실습 PASS** |
| 정식 엔진 | **JSON 67개 PASS**, 제외 metadata 0 |
| 기존 목표 표현 차이 | **9건 REVIEW HOLD 경고** |
| 전체 Python | **171/171 PASS, skip 0** |
| 구성 | #76 기존107 + #74 엔진21 + 새 공유43 |
| 엔진 미설치 환경 대조 | 기존/공유149 PASS, 엔진22 NOT_RUN/skip |
| 새 학습 예제 실행 | **0회** |
| 앱/빌드/브라우저/SQL/운영 DB | **NOT_RUN** |

67문서는 모듈 metadata17·practice17·snapshot29과 공유 metadata/case/practice/snapshot4다. 모든 보조 JSON·실행 영수증·합성 fixture가 각각 JSON Schema 검증을 받았다는 뜻은 아니다. 영수증·fixture는 아래의 참조·해시·선언 정합성 검사 범위다. 공유 자산11개/실습1개를 모듈837개/34실습에 다시 합산하지 않는다.

## 공유 사례 공통 규칙

- caseId와 실습의 caseId, programme, 파일 alias·필수 파일11개·자산 ID/파일/권리 레코드의 일대일 대응을 확인한다. 공유 case/실습의 중복 소유 ID를 거부하며 원천을 다시 참조하는 것과 새 정의를 구분한다.
- 원형 caseStudy와 snapshot JSON 값·의미 SHA-256, 선택 엔티티36개·원래 교재 포인터 대장, 개별 출처 ID/포인터/해시·버전의 일치를 검사한다. 기존 출처 판과 후속 비교 기록을 새 원천 재취득으로 표시하지 않는다.
- 단계·개념 후보·목표·실제 모듈 binding·실습 objectiveReferences·반영/미반영 대장이 일치해야 한다. 반영=true는 목표 ID뿐 아니라 해당 내용 블록·문항이 대상 모듈에 실제로 있어야 한다. 관련 추가 원고를 누락한 상태에서 대장만 true로 주장하면 거부한다. 현재는 #76에서 여섯 단계의 연결을 마쳤으며 같은 검사를 적용한다.
- 실습의 원고·과제·예상 답안 표와 출처 값을 대조하고, 답안 앵커/본문·원형 루브릭·배점 합계·실습 수를 검사한다.
- EXAMPLE_TRACE 제안의 양쪽 목표·PROPOSED·canonicalRelationId=null·HOLD와 canonicalRelationsImported=0을 유지한다. 미승인 관계나 매핑을 자동 승인하지 않는다.
- 공유 자산마다 UNKNOWN/HOLD·허가 판단 null·전문가 HOLD·publishable=false가 필요하다. 권리 누락·허가 부여·공개 true·전문가/정식 승인 위조를 거부한다.
- 현재 receipt 파일의 바이트 SHA-256, receipt에 결속된 코드/SQL/fixture/실행기4개 해시, 요청·거절·검사 수와 인증/HTTP/동시 철회 미검증 선언, 요구 CR1–CR6과 요청 근거 참조를 확인한다.

**영수증을 읽고 해시를 확인한 것은 새 runtime 실행이 아니다.** 기존 18요청·6제약 거절을 이번 새 테스트 수에 더하지 않는다. caseStudy의 원래 `executionReceiptFile`은 원형 원천의 파일명 이력이며 현재 실행 영수증은 metadata의 명시 경로로 구분한다. 실제 인증·HTTP·PostgreSQL·동시 철회 원자성·운영 데이터·성능을 검증했다고 표시하지 않는다.

## 회귀·실패 기록

새43개 회귀는 정상/무실행/바이트 보존과 권리·허가·공개·승인 변조, 중복 ID, 목표/후보/단계·미반영 상태 승격, source/receipt 해시·음수 포인터·파일 경로 이탈, 답안·배점·원형 루브릭, 요구-요청 근거·실습 중복 집계, 정식 엔진의 공유 계약 적용을 검사한다.

처음 전체168개 실행에서는 작업본에 기존 ontology fixture가 빠져25오류, 새 테스트 복사본에 상위 AUTHORING_REVIEW 링크 문서가 빠져1실패가 발생했다. 원격 부모의 ontology13개를 바이트 그대로 확보하고 새 테스트가 전체 content 입력을 복사하게 정정했다. 검사를 제거하거나 missing-file 예외를 넣지 않았다. 이후 추가한 답안/루브릭 변조 검사까지 포함한 최종171개가 통과했다. [최초 실패](evidence/shared-case-integration/initial-test-environment-failure.txt), [최종 로그](evidence/shared-case-integration/python-tests.txt)를 구분해 보존한다.

## 보존·남은 검토

원고·문제·정답·편집 ID·목표·snapshot·기존 실행 영수증·권리·38개 미승인 매핑은 #76과 바이트 동일하다. 색인68개 파일의 Git blob SHA도 실제 입력과 일치한다. 기존700/803/819자산 및 subset/엔진 결과는 각 원래 HEAD의 과거 이력으로 유지하며 현재 통과로 전용하지 않았다. [현재 정합성](evidence/shared-case-integration/current-integrity.json), [정식 엔진](evidence/shared-case-integration/current-full-engine.json), [보존·검증 영수증](evidence/shared-case-integration/verification-receipt.json)에 현재 범위를 기록했다.

여섯 모듈의 공유 원고 연결은 #76의 완료 기록을 승계한다. 기존 목표 표현 차이9건과 별도 version15 분류/목표/맥락 보충 컬렉션 검토, 의미 정확성·교육 효과·공식 범위/판의 동등성·권리/재이용 허가·사람 전문가 검토는 계속 남아 있다. 형식·편집 정합성 PASS를 승인으로 바꾸지 않는다.

기존 편집 workflow에는 공유 검사 파일 경로를 추가했고, 표준 라이브러리 job은 모듈/공유 회귀를, 해시 고정 엔진 job은 전체 Python 회귀와 정식 검사를 실행하도록 연결했다. PyYAML6.0.3으로 최종 YAML 문법을 확인했다. 기존 제품 workflow·runner/필수 검사·결제 설정은 보존했다. 원격 결과는 새 제출 HEAD의 run/job/runner/steps 조회 후 PR 본문에 기록하며 로컬171 PASS나 skip을 원격 PASS로 표시하지 않는다.

**UNKNOWN/HOLD·publishable=false 유지.** main/선행 Draft 병합·운영 공개·배포·앱/API/운영 DB 연결·학습 evidence 쓰기는 수행하지 않았다.
