# C02·C03 공유 사례 연결 검토

2026-10-25 / PR75 위의 별도 Draft / 전문가·권리·정식 온톨로지/매핑·운영 공개 HOLD

C02 요구사항 검토와 C03 분석모델 검토에 남아 있던 자료 열람 통합 사례의 본문·문항·카드를 연결했다. C03의 추가 목표는 요구·모델·검증 근거와 미검증 범위의 추적이다. 공유 실습 CAP-EX1은 기존 파일을 참조하고 C03 EX3로 복제하지 않았다. C02의 범위는 요구사항의 명확성·일관성·검증 가능성·개발 영향 검토이며 완성 소프트웨어 동작 시험으로 확대하지 않는다.

| 후보 | 문항 | 카드 | 모듈 실습 | 별도 공유 실습 연결 | 목표 | 선택 원본 엔티티 | 모듈 자산 HOLD |
| --- | --- | --- | --- | --- | --- | --- | --- |
| C02 draft-4 | 11 | 7 | 2 | 공유 사례 참조 | 4 | 42 | 52 |
| C03 draft-4 | 11 | 7 | 2 | CAP-EX1 1개 | 5 | 56 | 57 |

이번 추가는 문항2·카드2·목표1·본문6블록이다. 새 모듈 실습은 0개이며 공유 실습의 문제·기대값·10점 루브릭·정답은 그대로다. 17모듈 합계166문항·100카드·34모듈 실습·71목표·837모듈 자산과 별도 공유1실습·11자산을 구분한다. C03 원천의 실습3개는 모듈2+연결된 공유1로 대응한다. 공유 실습은 모듈 총점에도 더하지 않았다. C02/C03 총점은 각각42/44점이며 기존 두 실습의 배점은 유지했다.

## 원고와 보존

통합 교재 version15, modified_at=2026-10-24T22:51:56.179754Z, contentRevision=1.15-context-learning-supplements-draft의 전체 텍스트를 읽고 선택 원본을 source.snapshot.v15.json에 고정했다. 로컬 snapshot pointer·원래 교재 pointer·의미 해시를 함께 기록한다. C03 공유 실습이 참조하는 다른 모듈의 원천 목표도 snapshot에 포함했으며 이를 C03의 추가 로컬 목표로 계산하지 않았다. 전체 HTML 바이트 동일성을 주장하지 않는다.

기존 문항·답안·루브릭·목표 표현·본문 블록·자산의 모든 필드와 본문/답안/검토 문서 전체 접두부를 보존했다. 기존 source.snapshot.json과 source.reconciliation.json의 표현 차이 대장, 이전 신청 사례·미실행 계획·배점도 그대로다. 기존 목표 차이9건은 원래 대장의 양쪽 값과 대조해 REVIEW HOLD 경고로 유지한다. 원본이 추가 연결됐다는 이유로 의미 동등성을 승인하지 않았다. 현재 integratedSource.reconciliationFile은 그 기존 대장을, currentAdditionReconciliationFile은 새 추가분 대장을 가리킨다.

PR75(2c1c22c262ad558cb3465c466eae791e3a1335a4)의 포인터 정정은 PR70(90a09d697b2f5b6e33c378be600d094c7fa3d708)과 같은12개 값이다. 이를 승계했으며 부모 대비 새 포인터 정정은0개다. 선행 PR·main을 수정/병합하지 않는다. 과거 FAIL/정정/검사 기록도 덮어쓰지 않았다.

## 공유 사례

C02/C03 추가분까지 연결해 여섯 단계의 모듈 연결을 갖췄다. 공유 실습의 목표 참조에서는 C02/C03 반영 여부 두 값만 true로 바꿨다. caseStudy·36개 엔티티·질문/과제/기대값/정답·코드·스키마·fixture·실행기·receipt는 보존했다. 초기 source version12를 유지하고 최신 version15에서도 원본 값이 동일함을 별도로 기록했다. 편집 연결5개는 PROPOSED/HOLD·canonicalRelationId=null이며 canonical 유입은0개다.

기존 요청18회·제약 거절6건의 파일 해시와 연결 표를 재대조했으며 새 runtime 실행은0회다. 코드 블록은 공유 파일 링크로 읽고 실행 파일을 복제하지 않는다. 원고의 과거 passed·해시를 새 관찰로 재사용하지 않는다. 실제 인증·HTTP·운영 DB·동시 철회 원자성·캐시·직접 저장소 URL·출력 인코딩·성능은 미검증이다.

## 현재 검증

[정식 엔진·편집 검사 결과](REQUIREMENTS_CAPSTONE_INTEGRITY.json)와 [보존/연결 영수증](evidence/requirements-capstone-verification.json), [회귀 로그](evidence/requirements-capstone-tests.txt)를 구분한다.

- 고정 PR74 a427f3e5dca355416335296d6a2fb1dbf4c5e0d9의 정식 실행기·schema·helper·카탈로그·lock6파일을 원격 Git blob과 바이트가 같게 임시 경로에 취득했다. 원래 줄바꿈도 보존했다. 엔진 구현·의존성 lock·workflow를 이 브랜치에 추가하지 않았다.
- CPython3.12/Linux x86_64의 별도 venv에6개 해시 잠금 wheel을 --no-index/--find-links/--only-binary/--require-hashes로 설치했다. 설치된6개 버전도 고정값과 대조했다. 전역 환경·제품 의존성은 수정하지 않았고 wheel을 Git에 넣지 않았다.
- jsonschema.Draft202012Validator로 schema 자체와 module17/practice17/snapshot29, 총63문서 PASS. 외부 schema/network retrieval은 비활성화됐다. 공유 metadata.json은 별도 계약이므로 NOT_VALIDATED_NO_SCHEMA다. 모든 보조 JSON까지 정식 schema가 있다는 주장은 하지 않는다.
- 현재 편집 교차 검사17모듈·837자산 PASS, 오류0·기존 목표 차이 경고9 HOLD. 정식 schema PASS와 원천/참조/권리/배점 교차 검사 PASS를 구분한다.
- PR75의 기존 콘텐츠 회귀는 기대 자산 수819→837 한 값만 갱신했고 [68/68 PASS](evidence/requirements-capstone-tests.txt). 정상/변조/누락·원천 참조·경로·권리/승인 승격 차단과 기존 음수 포인터12개 재주입 거부를 포함한다. 원본 수정·네트워크·subprocess 금지 대조도 기존 회귀에 포함돼 있다. 이번에127개 전체 Python 또는 제품 검사를 실행했다고 주장하지 않는다.

원고 보존·기존 대장 바이트·새 원본 값/해시·목표/문제/공유 실습 참조·68개 색인 파일 해시·HOLD도 별도로 점검한다. 재현 시에는 위 고정 PR74 실행기/lock의 임시 checkout에서 해시 잠금 venv를 만들고 `python scripts/content_schema_validation.py --root <이 콘텐츠 checkout>`을 실행한다. PR75의 `python -m unittest discover -s tests -p test_content_integrity.py -v`는 이 브랜치에서 재현한다. 원격 CI는 제출 HEAD의 run/job/steps를 별도로 기록하며 로컬 PASS를 원격 PASS로 전용하지 않는다.

## 아직 승인되지 않은 것

선택한 후보 단원의 추가 원고 연결 대기는0이지만 기존 표현 검토2모듈·목표 차이9건, version15의 별도 온톨로지/문항·카드·실습 분류/목표 링크/맥락 보충 컬렉션, 교육 정확성·전문가·권리·공식 출제범위·7트랙 검토는 남아 있다. 구조·참조 통과는 교재 완성/학습 효과/역량 판정이 아니다.

개념 후보 ID·자격 트랙·정의 개정·출제기준 버전·PDF 위치·권위 경계를 그대로 유지했다. C02 M02/M17은2026/2027–2029 필기 PDF1쪽, M28/M34는 해당 실기 PDF12/11쪽이다. C03 M03/M18은 해당 필기 PDF1쪽, M29/M35는 해당 실기 PDF12/11쪽이다. 모두 PROPOSED/UNRESOLVED이며 공식 PDF를 재판독·재해시하거나 공식 매핑으로 승인하지 않았다.

원천의 한정된 기술 사실과 독자 설명·가상 계약·문제를 구분했고 공식 출제기준 문구·기출문제 본문은 복제하지 않았다. rights UNKNOWN, publishable=false. 전문가·저작권/재이용 허가·정식 온톨로지/매핑·운영 공개 HOLD. 앱/API·운영 DB·학습 evidence·canonical·배포·선행 브랜치·기존 workflow/runner/결제 설정 변경 없음.
