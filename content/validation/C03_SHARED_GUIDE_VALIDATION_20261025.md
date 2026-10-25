# C03 학습 안내와 공유 참조의 공통 검증

고정 기반은 #86 `2f22472ee4677a9acb1c8cecc812c8f11b7e7b4f`, 추가 원고는 #85 `93394902bb41c52345a67083fad5ef9c97983cbb`다. 기존 C02 안내 검증기를 확장하며 원고·문항·답안·학습목표를 다시 집필하지 않는다. 별도 검토 브랜치에 #85의14개 blob을 그대로 적용하고 기존 PR/main은 병합·수정하지 않는다.

동시 #87 `cd23800ab7aad129ede3ce554c93e2938abdea6d`의 경로와 범위도 대조했다. C14/C15 네 실습의 과거 영수증·함수38호출 비중복 대장은 별도이며 이번 C03 안내의 원천 상태 문자열 대조와 다르다. 그 기록·검사 코드·211회귀를 가져오거나 통과 수에 합산하지 않았다. 이번 작업은 원래 실행 harness/함수나 과거 영수증 결과를 재실행한 것이 아니다.

## 실제 구조와 기존 검사 대조

#85에는 C03 안내110개 선택 값의 개별 QA와 기존67문서 정식 엔진 기록이 있다. #86은 C02 안내92개 선택 값과69문서를 공통 검사한다. 기존 Checker·해시/포인터/경로·출처 종류·온톨로지/권리 검사, 안내 schema와 정식 엔진을 재사용한다.

C03 안내는 같은 제안 formatRevision1 안에서 추가 형태를 쓴다. 원고를 C02 모양으로 고치지 않고 다음 두 형태의 계약을 명시한다.

| 항목 | C02 원고의 형태 | C03 원고의 형태 및 검사 |
| --- | --- | --- |
| capture 참조 | sourceRecordId 별칭 포함 | 별칭 생략 가능. 실제 pointer/value/원래 위치/의미 해시와 역할별 실제 ID를 계속 검사하며 별칭이 있으면 일치 필수 |
| 카드 문구 검사 여부 | localCardTextIndependentlyParsed=false/null | cardRenderedTextIndependentlyParsed=false와 소유/실행 맥락. 두 필드를 동시에 쓰거나 둘 다 생략하면 거부 |
| 문구 차이 주석의 guideObjectiveIds | 보존된 로컬 목표 목록 | 양쪽 목표의 교집합. 새 활동 형태가 일관되게 적용된 안내에 이 규칙을 사용 |
| 목표별 확인 문항 | 문구 일치+양쪽 목표 교집합 | 동일 조건 유지. 문구 차이 주석은 계속 HOLD이며 확인 문항으로 승격하지 않음 |
| 독자 설명 입력 | given 문자열 목록 | columns/rows 표와 AUTHOR_REASONED_NOT_PRODUCT_TEST. 숫자/문자열 셀을 보존하고 입력 양식 누락·실행 완료 주장은 거부 |
| 활동 | 카드7/모듈 실습2 | 카드7/모듈 실습2/공유 참조1. 공유 소유 정의·배점을 복제하지 않음 |

이는 편집 검증 제안이며 런타임 DTO/교육 타당성/전문가 승인 계약이 아니다. 새 형태의 주석 교집합도 문구 차이 자체의 승인을 뜻하지 않는다.

## 공유 소유·대상 밖 연결·과거 상태

CAP-EX1의 경로/포인터/ID는 모듈이 선언한 sharedDocumentCase의 실제 metadata와 소유 practice로 대조한다. localFile 문자열이나 sharedOwnership 선언만 믿지 않는다. 공유 활동은 새 형태의 소유/실행 맥락이 필수이며 기존 간단 형태로 내려 이를 피할 수 없다. 공유 ID를 모듈 자산으로 추가하거나 localPracticeAnnotations=3으로 합산하면 거부한다. linkedSharedPracticeAnnotations=1은 별도 참조 수다.

목표 LO5의 대상 밖 본문5개와 CAP-EX1의 대상 밖 비교 문항3개를 원형의 순서/ID와 대조한다. 로컬 연결 목록과 나머지 원천 목록을 분리하며 누락·추가·로컬 평가 승격을 거부한다. `guideExternalLinksOnHold`의8개는 링크 발생 수이고 신규 원고·완료·성취 수가 아니다. 원형에 존재한다고 해당 원고/의미를 새로 검증한 것은 아니다.

공유 활동과 그 목표 연결에 달린 미취득 보조 개념은 공유 원천 맥락에서만 HOLD 참조로 남긴다. 일반 로컬 주석의 미존재 개념 연결을 허용하지 않는다. `guideUncapturedContextConceptsOnHold`의 기존1개는 원천 판별 선택 범위의 한계이며 C03 다른 판의 개념을 가져와 C02의 보류를 자동 해제하지 않는다.

C03 활동의 과거 상태3개는 source annotation과 captured entity 양쪽의 문자열과 일치해야 한다. EX1은 AUTHOR_REASONED_EXAMPLE_NOT_PRODUCT_TEST, EX2는 NEW_SYNTHETIC_TRACE_EXECUTED_SEE_STRUCTURE_RECEIPT, CAP-EX1은 PYTHON_SQLITE_CAPSTONE_EXECUTED다. 모두 `executionMeaning=CARRIED_FORWARD_SOURCE_METADATA_NOT_THIS_GUIDE_EXECUTION`이며 이번 실행이 아니다. `guideHistoricalExecutionReferences`는 각 항목의 newExecution=NOT_RUN/HOLD를 명시한다. 원천의 learnerCompletionState를 COMPLETE로 바꾸거나 exampleRerunInThisRevision=true로 승격하는 것도 거부한다.

## 재현과 보존

```bash
python3 scripts/content_integrity.py
python3 scripts/editorial_review_handoff.py --check
python3 -m unittest discover -s tests -p 'test_shared_guide_integrity.py' -v
python scripts/content_schema_validation.py
python -m unittest discover -s tests -p 'test_*.py' -v
```

정식 엔진과 전체 회귀는 기존6의존성 hash lock의 CPython3.12/Linux x86_64 환경을 사용한다. stdlib 회귀와 정식 엔진은 구분한다. 기존 전체 문서 수 assertion 두 개는69→71로 갱신하고, 새 anyOf/oneOf와 권리/실행 경계도 실제 정식 엔진으로 검사한다. 어떤 schema 기능도 자체 완전 구현했다고 주장하지 않는다. stdlib 교차 검사는 두 형태의 필수 필드/상호 배제를 명시적으로 검사한다.

검증 대상은17모듈/843자산, 공유1사례/11자산/1실습 별도, 안내2개/선택202레코드, 정식71문서(기존67+안내4)다. source capture는 모듈15/C02 안내17/C03 안내19를 그대로 구분한다. 통합 교재19의 전체871자산 색인·다른 lab/관계를 가져오지 않는다.

#85 입력 변경에 맞게 기존 사람 검토 JSON/Markdown을 다시 생성한다. C02/C03 목표 차이9건은 HOLD이며 검토자/판정/근거 모두 null이다. 재생성은 사람 검토 완료가 아니다. 원고200파일·#85 변경14개는 고정 조합의 Git blob과 바이트가 일치한다. 공유 소유12파일·공식 판/정의/매핑·기존 개별 실행 영수증도 보존한다.

원시 결과·변조 회귀·초기 구조 오류·보존 영수증은 `evidence/c03-guide/`에 있다. 초기 표 schema에서 숫자900/901/1200/1201초 셀을 문자열로만 제한해22개 회귀가 선행 구조 오류로 실패한 기록을 보존했다. 원고를 바꾸지 않고 표 셀 계약을 실제 숫자/문자열로 바로잡았다. 이 산술 자료를 실제 제품 실행으로 표시하지 않는다.

로컬 결과는 원격/제품 PASS가 아니다. 새 PR의 실제 job/runner/steps는 제출 후 별도로 확인하며 실행 단계가 없으면 NOT_RUN이다. 전문가·권리·정식 온톨로지/공식 매핑·공개 HOLD, rights UNKNOWN·publishable=false를 유지한다. 앱/API/운영 DB 연결·학습 evidence/canonical 쓰기·새 외부 원본 취득·예제 실행·공개/배포·결제/runner/필수 검사 설정 변경은 하지 않는다.
