# C04 식별표 회귀: 기존 전체 테스트와 추가 통합 검사

2026-10-25 KST. PR #105의 검증 입력 HEAD는 `c99cdbf254fb2ee14e3624a376d77ba90338369f`다. 기존 C04 15행/분기 실행 기록은 별도 이력으로 보존한다. 이번 추가 변경은 이 보고서와 근거 파일뿐이며 원고·코드·검증기·schema·잠금 파일·workflow를 바꾸지 않는다.

## 실제 실행 결과와 판정

**VALIDATION_HOLD**. 전체 테스트를 수집해 실행했지만 정식 엔진 의존성 부재로 61개가 건너뛰어졌다. 588개 전체 PASS나 정식 71문서 PASS로 표시하지 않는다.

| 범위 | 선택/실행 완료 | PASS | NOT_RUN/skip | 실패/오류 |
| --- | --- | --- | --- | --- |
| 기존 회귀 | 573 | 512 | 61 | 0/0 |
| 신규 C04 회귀 | 15 | 15 | 0 | 0/0 |
| 합계 | 588 | 527 | 61 | 0/0 |

4개 독립 프로세스에 test ID 순서로 147개씩 나누어 실행했다. 테스트 수집·완료·PASS/skip ID 다중집합이 같고 누락/중복은 0이다. 완료 JSON과 텍스트 로그의 개별 PASS ID 및 종료 요약도 일치한다. 각 프로세스 exit는 0이지만 skip이 있으므로 각 묶음의 판정은 PARTIAL이다. unittest의 성공 종료를 전체 PASS로 전용하지 않는다.

61개 skip의 사유는 모두 정식 엔진 미설치다. 사유별 수는 `regression-summary.json`, 개별 ID와 사유는 `batch-*.json`에 있다. 신규 C04 테스트15개는 모두 실제 실행 PASS다. 여러 프로세스의 클래스 초기화에서 재생하는 표는 원고의 새 행 수에 중복 합산하지 않는다. 기존37단계/4비교의 이전 실제 실행과 신규15행/분기 영수증은 `evidence/c04-item-identity-execution/`의 별도 기록이다.

## 필수 통합 검사

| 필수 검사 | 이번 결과 |
| --- | --- |
| 편집 정합성 | PASS: 17모듈·845자산·619정의·603본문 정의 연결 |
| 정식 Draft202012 엔진 | NOT_RUN: SCHEMA_ENGINE_UNAVAILABLE, CLI exit2 |
| 목표 검토 대장 | PASS: 9건·사람 판정0 |
| 보안 검토 대장 | PASS: 107원천 기록·실습 근거4개·사람 판정0 |
| 입력 안정성 | PASS: 콘텐츠237파일·검증 기준14파일·관측211파일, 변화/누락/해시 불일치0 |

필수 5개 중 4개 PASS/1개 NOT_RUN이므로 기존 통합 검증기의 전체 출력은 FAIL/exit2다. 이는 누락된 필수 엔진을 통과로 간주하지 않는 결과이며 원고/코드 결함을 새로 발견했다는 의미로 해석하지 않는다. 보안 대장의 과거38함수 호출은 과거 실행을 읽은 것이며 이번 예제 실행 수가 아니다. 제품/브라우저/앱/API/운영 DB 검사는 NOT_RUN이다.

## 엔진 설치의 실제 제약

검사 환경에는 attrs26.1.0·typing_extensions4.16.0이 있고 jsonschema·jsonschema-specifications·referencing·rpds-py가 없다. 별도 깨끗한 가상 환경에서 기존 잠금 파일을 사용해 `--only-binary=:all: --require-hashes` 설치를 시도했지만 첫 패키지 attrs26.1.0부터 확보하지 못해 exit1로 끝났다. 원격 저장소나 잠금 버전의 잘못이라고 확정하지 않는다. 설치 실패 로그와 배포판 확인 결과를 각각 남긴다.

기존 잠금 파일의 버전·해시를 바꾸거나 가짜 배포판 정보를 만들지 않았다. 정식 검증을 완료하려면 기존 `schema-engine-linux-cp312.lock`과 해시가 일치하는 6개 wheel을 사용할 수 있는 CPython3.12/Linux 환경에서 설치한 뒤 동일588회귀와 정식71문서 검사를 다시 실행해야 한다. 원격 Actions 실행·결제/runner 설정의 변경은 이번 범위에서 하지 않는다.

## 입력 보존과 첫 시도 정정

검사에 필요한 원고·검증/테스트·검토 대장·ontology 등 329개 원격 파일을 가져왔다. 전체 저장소 checkout을 주장하지 않는다. 미취득433개에는 제품 파일과 과거 검증 로그 등이 포함되며, 현재 검증기가 관측한211입력과 기준14파일의 보존은 통합 검사에서 별도로 확인했다.

첫 전체 실행 뒤 최종 Git blob 대조에서 로컬 C11 `source.reconciliation.json`에 마지막 빈 줄 하나가 더 있음을 발견했다(8482바이트; 고정 원격은8481바이트). 원인은 확정하지 않았다. 그 실행은 현재 PASS 근거에서 제외하고 `attempt-1-correction.json`에 결과와 차이를 남겼다. 원격 파일은 바꾸지 않고 고정 Git blob의 정확한 바이트로 로컬 복사본을 복원한 뒤 동일588회귀와 필수 검사를 다시 실행했다.

채택한 두 번째 실행은 **329파일 전부 실행 전/후 원격 Git blob 내용과 일치**, 불일치0이다. 입력 manifest에는 경로별 Git blob/SHA-256, 후속 대조에는 변경 경로0과 manifest SHA-256을 남겼다. 로컬 바이트 대조는 서명이나 원자적 전역 snapshot의 증명이 아니다.

## 근거와 재현

근거 디렉터리는 `evidence/c04-item-identity-integration/`이다.

- `batch-0..3.json` / `.log`: 실제 선택·완료·PASS·skip·종료 로그.
- `regression-summary.json`: 기존573/신규15 구분, 개별 로그 대조, PARTIAL 판정.
- `editorial-validation.json`, `full-schema.json`: 기존 필수 검증기의 원래 출력.
- `dependency-availability.json`, `schema-install.log`: 의존성 확인/설치 실패.
- `materialized-inputs-before.json`, `materialized-inputs-after.json`: 채택 실행의 원격 바이트 대조.
- `attempt-1-correction.json`: 제외한 첫 시도와 로컬 복원 기록.
- `run_c04_regression_batch.py`: 테스트 본문을 바꾸지 않고 완료/skip을 수집하는 재현용 runner.

```bash
python3 content/validation/evidence/c04-item-identity-integration/run_c04_regression_batch.py --root . --batch 0 --output /tmp/c04-batch-0.json
```

batch1/2/3도 같은 방식으로 실행한다. 통상적인 전체 발견 명령은 `python3 -m unittest discover -s tests -p 'test_*.py' -v`다. 예제 실행 기록, 테스트 개수, 기본 라이브러리 동작 비교 수는 서로 다른 집계다.

전문가 승인·권리 확인·정식 온톨로지/공식 매핑·운영 공개 **HOLD**, rights UNKNOWN, `publishable=false`를 유지한다. 학습 evidence/canonical 쓰기·병합·공개·배포는 하지 않았다. 새 증거 커밋의 원격 CI 결과는 PR 본문에 별도로 관찰한다.
