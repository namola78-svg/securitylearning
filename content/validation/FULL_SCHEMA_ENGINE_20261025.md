# 정식 스키마 엔진 검증 추가

2026-10-25 KST. PR #70 HEAD `90a09d697b2f5b6e33c378be600d094c7fa3d708` 위의 독립 후속 Draft다. 기존 원고·편집 ID·권리/매핑·정정 기록과 기존 구조 subset 검증기는 보존한다. 새 엔진 실행은 제안된 편집 schema의 검증이며 **승인된 런타임 DTO나 전문가/권리/공개 승인으로의 승격이 아니다**.

## 실행 범위

`scripts/content_schema_validation.py`는 `jsonschema==4.25.1`의 `Draft202012Validator.check_schema`로 현재 schema 자체를 먼저 검사한다. 각 문서 종류의 `$defs`를 실제 진입점으로 삼아 `iter_errors`를 실행한다. `$defs`만 있는 schema 루트를 그대로 검증해서 모든 입력이 통과하는 방식은 사용하지 않는다. API는 [공식 4.25.1 문서](https://python-jsonschema.readthedocs.io/en/v4.25.1/validate/)와 대조했다.

- 모듈 17개, 각 모듈이 선언한 practice 17개, 초기/후속 snapshot 21개: **55개 JSON 문서**.
- 원래 공통 편집 검증기를 재사용해 파일/앵커·목표/답안·의미 해시·후보/판·권리/승인 경계도 함께 검사한다.
- 실제 엔진 통과와 교차 파일 정합성 통과를 분리한다. 스키마가 통과해도 잘못된 음수 포인터 등은 전체 FAIL이다.
- 외부 `$ref`/`$dynamicRef`는 미리 거부하며, registry의 미등록 참조 조회도 차단한다. 입력과 schema의 읽기 외 네트워크·예제 실행·파일 수정이 없다. 의존 패키지 설치는 검증 명령과 별도 단계다.
- 의존성이 없거나 잠금 버전과 다르면 **exit 2, fullSchemaEngine=NOT_RUN**이다. subset 통과로 대체하지 않는다. schema 설정/해석 실패도 exit 2, 실제 문서/편집 결함은 exit 1, 전체 통과는 exit 0이다.
- 오류는 파일·문서 위치·schema 위치·키워드로 보고한다. 문제/원고 본문을 오류 메시지에 다시 싣지 않는다.

`--root`는 검사할 콘텐츠 복사본, `--schema`는 검토할 로컬 schema를 지정할 수 있다. 원격 CI 판정은 이 파일 검증기의 역할이 아니므로 `remoteCI=NOT_ASSESSED`를 유지한다.

## 의존성 고정과 재현

기존 제품·표준 라이브러리 검사 환경은 바꾸지 않았다. 새 엔진은 별도 가상 환경에서 설치·검증했다.

```bash
python3 -m venv .venv-content-schema
.venv-content-schema/bin/python -m pip install --only-binary=:all: --require-hashes -r content/validation/schema-engine-linux-cp312.lock
.venv-content-schema/bin/python scripts/content_schema_validation.py
.venv-content-schema/bin/python -m unittest discover -s tests -p 'test_*.py' -v
```

잠금 파일은 이번에 검증한 **CPython 3.12 / Linux x86_64 wheel** 범위다. jsonschema와 전이 의존성 5개를 버전·SHA-256으로 고정했다. 다른 Python/OS/아키텍처에서 필요한 wheel 해시는 이 파일에 포함하지 않았으며 해당 환경 통과를 주장하지 않는다. 패키지 소스·wheel 바이너리를 저장소에 추가하지 않았다.

6개 wheel을 확보한 뒤 격리된 새 가상 환경에 **`--no-index --find-links ... --only-binary=:all: --require-hashes`**로 오프라인 설치했다. wheel 이름·버전·로컬 바이트 SHA-256은 [의존성 인벤토리](evidence/full-schema/dependency-wheels.json)에 있다. 설치된 배포판 버전도 검증 실행 때 고정값과 다시 대조한다. 해시는 재현 가능한 설치 입력 고정이며 독립 서명·권리 승인이라는 주장은 아니다.

## 로컬 검증 결과

| 대상 | 결과 |
| --- | --- |
| 현재 schema 자체 검증 | **PASS** |
| #70 원고의 JSON 55개 정식 엔진 | **PASS** |
| #70 편집 17모듈·700자산 교차 정합성 | **PASS**, 오류 0 |
| 기존 원천/저장소 목표 표현 차이 | 기존 대장과 일치하는 **9건 REVIEW HOLD 경고** |
| 새 엔진 회귀 | **21/21 PASS** |
| 기존 Python 검사 | **106/106 PASS** |
| 엔진 환경의 전체 Python | **127/127 PASS**, skip 0 |
| 엔진 미설치 기존 환경 대조 | 기존 **106 PASS**, 엔진 **21 NOT_RUN/skip** |
| 앱/빌드/브라우저/학습 예제/SQL/운영 DB | **NOT_RUN** |

회귀 검사는 실제 엔진의 anyOf·if/then·unevaluatedProperties 적용, schema 자체 오류·다른 dialect·정의 누락, 외부 참조·경로 이탈, 의존성 누락/버전 불일치, boolean/integer 구분, 권리 누락/공개 승격, 선언된 practice 파일 선택, schema PASS와 교차 파일 FAIL의 분리, 네트워크/예제 실행 금지와 입력 바이트 보존을 포함한다. `python -S`로 site packages를 배제한 CLI에서도 NOT_RUN/exit 2를 확인했다.

[현재 전체 결과](evidence/full-schema/local-full-schema-result.json), [127개 테스트 로그](evidence/full-schema/local-python-tests.txt), [기존 환경 NOT_RUN 대조](evidence/full-schema/stdlib-tests-with-not-run.txt), [검증 영수증](evidence/full-schema/verification-receipt.json)을 보존한다. #69/#70의 이전 NOT_RUN/FAIL/PASS 기록은 당시 실행 이력으로 유지한다.

## 후속 콘텐츠 #71 읽기 전용 점검

작업 시작 시 최신 원고 #71 HEAD `09d5803be3425f20bcf869e67e4ab6f95b116c19`를 확인했다. #68/#71은 #67에서 별도로 이어진 콘텐츠 Draft이며 #69/#70을 포함하지 않는다. 별도 임시 복사본의 content 파일 **203개 전부 Git blob SHA와 바이트 일치**를 확인한 뒤 두 검증을 적용했다. 이 자료를 현재 제출 브랜치에 합치거나 원고를 수정하지 않았다.

| #71 범위 | 읽기 전용 결과 |
| --- | --- |
| 17모듈·803개 모듈 자산 기록 | 교차 정합성 **FAIL**, C02/C03 기존 음수 포인터 12개 |
| JSON 문서 59개 | 정식 엔진 **PASS** |
| `document-read-case/metadata.json` | **NOT_VALIDATED_NO_SCHEMA**, 별도 공유 사례 계약 |

이 결과는 스키마 통과가 편집 참조 통과를 대신하지 못한다는 실제 대조다. #70의 포인터 정정은 별도 계열에 있으므로 #71을 통과로 표시하지 않는다. 공유 사례의 자산 11개를 803개 모듈 자산에 합산하거나 해당 metadata까지 공통 schema로 검증했다고 주장하지 않는다. 실행 영수증·합성 fixture·모든 보조 JSON이 이 59문서 schema 범위에 포함되는 것도 아니다. [#71 점검 결과](evidence/full-schema/pr71-readonly-probe.json)에 제외 경로를 명시했다.

## CI와 승인 경계

기존 편집 workflow에 별도 **Full editorial schema engine** job을 추가했다. CPython 3.12를 고정한 뒤 해시 잠금 설치 → 엔진 회귀 → 실제 schema/교차 검사 → 항상 보고서 업로드 시도로 이어진다. setup-python v6는 공식 tag 조회에서 확인한 commit `ece7cb06caefa5fff74198d8649806c4678c61a1`로 고정했다. 기존 편집 job·제품 workflow·필수 검사 설정과 예산은 보존한다.

최초 제출 `8500dea7783146a2394988a5b3aa73b180a1bc0c`에는 pip 명령의 `--only-binary=:all:` 뒤 콜론을 YAML plain scalar에 넣은 구문 오류가 있었다. 최초 push workflow run `40140218748`은 FAILURE/job 0이었다. 명령을 YAML 블록으로 정정하고 PyYAML 6.0.3으로 파싱 및 두 job 구성을 확인했다. 이는 workflow 실행 통과를 뜻하지 않는다. [최초 실패와 정정 기록](evidence/full-schema/workflow-syntax-and-initial-failure.json)을 남겼으며 엔진/회귀 코드·원고·schema는 이 정정에서 바뀌지 않았다. 기존 로컬 엔진/회귀 결과와 workflow의 구문 검사를 구분한다.

실제 원격 결과는 새 제출 HEAD의 run/job/runner/steps 조회 후 PR 본문에 기록한다. 로컬 PASS와 미설치 환경의 skip을 원격 엔진 PASS로 표시하지 않는다. 원격 job이 시작되지 않았으면 실제 검사는 NOT_RUN이다.

**전문가·권리·정식 온톨로지/매핑·운영 공개 HOLD, rights UNKNOWN, publishable=false.** main·기존 Draft 병합·배포·앱/API/운영 DB 연결·학습 evidence 쓰기는 수행하지 않았다.
