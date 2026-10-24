# 최신 통합 원고의 정식 스키마 엔진 검증

2026-10-25 / Asia/Seoul. PR76 위의 별도 통합 후보. 전문가·권리·정식 온톨로지/매핑·공개 HOLD.

## 결과

PR76의 C14/C15와 후속 원고를 포함한 등록 모듈 전체에 PR74의 기존 정식 엔진을 재사용했다. 새 엔진·원고·문항을 중복 작성하지 않았다.

| 검사 | 현재 입력의 실제 로컬 결과 |
| --- | --- |
| 제안된 편집 schema 자체 | jsonschema 4.25.1 Draft202012Validator.check_schema PASS |
| module 17 + practice 17 + snapshot 29 | **JSON 63문서 정식 엔진 PASS** |
| 편집 교차 파일 정합성 | **17모듈·837모듈 자산 PASS**, 오류 0 |
| 원천/저장소 목표 표현 차이 | **9건 REVIEW HOLD 경고** 유지 |
| 정식 엔진 회귀 | **21/21 PASS** |
| PR76의 콘텐츠/온톨로지/DTO 회귀 | **107/107 PASS** |
| 엔진 환경 전체 Python | **128/128 PASS, skip 0** |
| python -S로 의존성 제외 | **NOT_RUN / exit 2**, SCHEMA_ENGINE_UNAVAILABLE |
| 앱·브라우저·학습 예제·SQL·운영 DB·실제 인증/HTTP | **NOT_RUN** |

837개는 모듈 자산 검토 레코드 수이고 63개는 module/practice/snapshot JSON 문서 수다. 이 두 수를 합산하거나 제품 테스트·교육/권리 승인 수로 바꾸지 않는다.

`document-read-case/metadata.json`은 **NOT_VALIDATED_NO_SCHEMA**다. 공유 사례의 별도 자산 11개는 837개에 포함하지 않으며, 모든 보조 JSON·fixture·실행 영수증이 정식 schema 범위에 포함되는 것도 아니다. 현재 결과 JSON의 documents와 scopeExclusions가 실제 포함/제외 목록이다.

## 고정 입력과 보존

- 부모 PR76 HEAD: 9bd0e46420c3b3759686672a64fde5a93a98fb9d.
- 재사용 PR74 HEAD: a427f3e5dca355416335296d6a2fb1dbf4c5e0d9.
- 정식 엔진 실행기·lock·독립 엔진 job을 포함한 workflow와 과거 설명/근거는 PR74 파일을 재사용했다.
- `tests/test_content_schema_engine.py`는 실제 통합 fixture의 문서 수 단언 **55→63 한 값만 변경**했다. 21개 회귀의 나머지 검증·거부 기대는 그대로다.
- 기존 `scripts/content_integrity.py`, schema 제안·카탈로그·기존 회귀 파일, 모든 원고·목표·문항·답안·루브릭·편집 ID·초기/후속 snapshot·권리·매핑·공개 상태는 부모 바이트 그대로다.
- PR74의 700자산/55문서와 별도 PR71 803자산/59문서 결과는 당시 이력으로 보존했다. 이번 837자산/63문서 결과는 별도 evidence 경로로 기록했다. PR75에 남긴 이전 정식 엔진 NOT_RUN도 당시 입력/회차 기록으로 유지한다.

원본 PR74/75·main 브랜치를 수정하거나 병합하지 않았다. 정식 엔진이 승인된 runtime DTO를 정의하거나 개념/매핑을 승격하는 변경은 없다.

## 의존성과 재현

CPython 3.12.14 / Linux x86_64의 새 venv를 사용했다. 기존 제품·기본 Python 환경에 패키지를 설치하지 않았다. PR74의 `schema-engine-linux-cp312.lock`과 여섯 wheel 이름·SHA-256을 바꾸지 않았다. 캐시에서 확보한 wheel을 잠금 해시와 재대조한 뒤 `--no-index --find-links ... --only-binary=:all: --require-hashes`로 새 환경에 설치했다. 설치된 배포판 버전도 실행기가 잠금 값과 대조했다. wheel 바이너리·패키지 소스·venv는 Git에 넣지 않았다.

```bash
python3 -m venv .venv-content-schema
.venv-content-schema/bin/python -m pip install --only-binary=:all: --require-hashes -r content/validation/schema-engine-linux-cp312.lock
.venv-content-schema/bin/python scripts/content_schema_validation.py
.venv-content-schema/bin/python -m unittest discover -s tests -p 'test_*.py' -v
```

wheelhouse를 별도로 확보한 오프라인 환경에서는 설치 명령에 `--no-index --find-links /path/to/wheelhouse`를 추가한다. 잠금은 CPython3.12/Linux x86_64 wheel 범위이며 다른 OS·Python·아키텍처 통과를 주장하지 않는다. 패키지 확보와 설치는 검증 실행과 별도 단계다. 검증 자체는 네트워크 조회·원고 수정·학습 예제 실행을 하지 않는다.

엔진은 schema 자체를 먼저 검사하고 각 문서의 `$defs`에 실제 진입한다. 외부 ref/dynamicRef·미등록 schema 조회는 차단한다. schema PASS와 편집 정합성 PASS를 분리하며 의존성 누락 때 subset으로 대신 통과하지 않는다. 이 동작은 PR74의 기존 구현을 그대로 사용했다.

## 근거

- [현재 63문서·837자산 결과](evidence/integrated-full-schema/current-result.json)
- [128개 회귀 원시 로그](evidence/integrated-full-schema/python-tests.txt)
- [의존성 제외 대조](evidence/integrated-full-schema/missing-engine-result.json)
- [바이트 보존·원천 재사용·wheel/입력 해시 영수증](evidence/integrated-full-schema/verification-receipt.json)

검사 종료 후 결과의 각 inputSha256과 정식 엔진 documents의 파일 해시를 실제 바이트와 대조했다. 후보 입력으로 가져온 부모 파일·재사용 파일도 원격 Git blob과 비교했다. 위 PASS는 해당 고정 입력의 구조/참조/승인 경계 검사에 한정된다.

## CI와 HOLD

PR74의 두 job workflow를 바이트 그대로 재사용했다. 기존 제품 workflow·runner/필수 검사 설정·예산·결제는 변경하지 않았다. 새 HEAD의 실제 run/job/runner/steps 결과는 제출 후 PR 본문에 기록하며 실행 단계가 없으면 NOT_RUN이다. 로컬128개 PASS를 원격 PASS로 표시하지 않는다.

목표 표현 차이9건과 교육 정확성·저작권/허가·전문가·정식 온톨로지/공식 매핑·운영 공개는 **HOLD**, rights UNKNOWN, publishable=false다. C14의 설계 활동과 C15의 입력 검증, 별도 인가·SQL 매개변수화·출력 인코딩의 경계와 모든 후보 정의/판/공식 PDF 위치를 유지한다. 공식 PDF를 다시 취득·해시·판독하거나 실제 사람 판단·canonical 관계·학습 evidence를 생성하지 않았다. 배포·운영 DB·앱/API 연결·main 병합은 없다.


검증 준비 중 C02/C03 후속 PR76이 제출돼 그 고정 HEAD를 부모로 채택했다. PR75 입력의 JSON61문서·819자산 PASS는 예비 관찰이며 이번 최종 결과는 PR76의 63문서·837자산에 대해 원고 바이트 대조 후 새로 실행한 결과다. PR76이 임시 경로에서 수행한 엔진 검증을 현재 후보의 실행 근거로 전용하지 않았으며, 이번에는 기존 구현을 repository/CI에 함께 연결하고 전체128개를 실행했다.
