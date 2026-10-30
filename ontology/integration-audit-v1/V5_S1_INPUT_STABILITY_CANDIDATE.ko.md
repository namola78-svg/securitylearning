# V5-S1: 입력 안정성 단일 파일 이식 후보 (미승인)

2026-10-30 · PR #179 기반 격리 구현 · Canonical/권리/공개 HOLD

## 이식된 소스와 출처

- 부모 PR #179: `067d2767183327c0be248a319a5adb6dbe5bd658`
- 원본 PR #170: `2fdc4d28f11ca619463915d46009602494eff53a`
- 이식 파일: `scripts/editorial_input_stability.py` 정확히 **1개**.
- 부모 Git Blob `ff4d1d043b61c0c9ef233ace7fb16cf4c58067cf`, 원본·후보 Git Blob `994d1286fd3a11494bf559231c24563802f65939`.

변경된 기능은 단순 Windows 구분자 출력 변환과 **관찰 입력 키의 정규화·검증**이다. 역슬래시를 POSIX `/`로 치환한 다음 절대 경로, NUL, 비어 있는 세그먼트, `.`·`..` 탐색, Windows 드라이브 키를 거부한다. 동일 파일의 슬래시/역슬래시 alias에 서로 다른 해시가 들어오면 `OBSERVED_INPUT_ALIAS_HASH_CONFLICT`로 실패한다. 익숙한 기존 오류 코드 `INPUT_COVERAGE_GAP`와 `GATE_INPUT_HASH_MISMATCH`는 보존한다.

## 원본 선택 기록과 새 V5-S1 계약의 차이

`ontology/integration-audit-v1/successor-v5-selection-hold.json`은 **기존 PR #179 당시의 선택 전 기록**이며 `carried=false`를 그대로 보존한다. 이 후속 브랜치에서 하나를 이식했다는 사실은 `v5-s1-input-stability.json`과 `verify_v5_s1_input_stability.py`에 새로 별도 기록한다. 지난 증거를 수정해 과거 선택 검증을 합병 검증으로 위장하지 않는다.

범위는 변경 파일 6개(이식 원본 1, 새 계약 JSON, 감사기, 단위 테스트 2개, 문서 1개)로 제한한다. 8개 나머지 검토 소스, 4개 V2/V3 참조 전용 계약, 기존 68개 콘텐츠 핀, 역사적 원본 1,179개 파일은 이식·재작성하지 않는다.

## Windows 로컬 검증 순서

새 HEAD의 깨끗한 전체 Git clone에서 Python 3.14.5(또는 지원되는 3.12+)로 실행한다. 이 명령의 기본 테스트 범위는 **새 S1 계약 + 입력 안정성 관찰 테스트**이며, 전체 제품/온톨로지 통합은 별도 게이트다.

```powershell
$repo = 'C:\path\to\pinned-v5-s1-checkout'
$py = 'C:\Python314\python.exe'
& $py -X utf8 -B -m unittest discover -s (Join-Path $repo 'tests') -p test_v5_s1_manifest.py -v
& $py -X utf8 -B -m unittest discover -s (Join-Path $repo 'tests') -p test_input_stability_successor_s1.py -v
& $py -X utf8 -B -m unittest discover -s (Join-Path $repo 'tests') -p test_editorial_input_stability.py -v
& $py -X utf8 -B (Join-Path $repo 'scripts/verify_v5_s1_input_stability.py') --repo $repo --out (Join-Path $env:TEMP ('sl-s1-' + [guid]::NewGuid().ToString('N') + '.json'))
```

Windows 환경에서는 위 테스트가 `ROOT`에서 입력 파일들을 읽을 수 있도록 필요한 `jsonschema` 등 기존 개발 의존성을 사전에 설치해야 한다. 각 테스트/검증기의 종료 코드는 반드시 `0`이어야 한다. 추가로 `tests/test_editorial_definition_integrity.py`와 `tests/test_editorial_review_handoff.py`를 실행하여 기존 경계를 재확인한다. 결과는 Git HEAD와 별도 로컬 로그·JSON으로 보관한다. 현재 신규 HEAD의 Windows 실제 실행은 **NOT_RUN**이다.

## 승인 경계

`PASS_SCOPED_V5_S1_SOURCE_PROVENANCE_NOT_FULL_INTEGRATION`은 원본 SHA/범위 보존의 성공만 뜻한다. 실제 테스트를 수행한 별도 결과와 합쳐도 **전체 #170→#176 기능 통합**, 1,179개 역사적 원본의 새 HEAD 검증, 외부 승인, 권리 허가 또는 공개 적격성이라고 주장할 수 없다.

GitHub Actions 사용량 한도로 원격 CI **HOLD**. 원본 고정 해시, V2/V3, 기존 V5 선택 기록, main, Canonical Authority, learner Evidence, 권리 및 공개 상태를 변경하지 않는다. 병합/운영 배포도 HOLD.
