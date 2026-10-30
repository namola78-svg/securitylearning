# V5-S7 — Windows Six SQL 읽기 링크의 정확한 3개 행만 정규화

2026-10-30 · Draft / 검증 실행 전 · Source/Legacy/Authority HOLD 유지

## 선행 증거

PR #187 `cb18053ea51845e1ce0cc30bfecae4e7d83a2fc1`에서 사용자 실제 실행:

- PS28 Windows Python 3.14.5: S6 16개 중 15 PASS/1 ERROR. `six-package-sql:GENERATED_MARKDOWN_DRIFT` 오류가 `tests/test_v5_s6_successor_integrations.py::test_15_current_six_generated_outputs_match`에서 발생. Seven은 PASS. PS28의 나머지 그룹은 fail-fast로 NOT_RUN.
- PS29 Linux Docker Python 3.12: S6 16/16, S4 14/14, S2 7/7, S1 12/12 및 현대 Git/색인 검사 PASS. **같은 HEAD에서 운영체제별 결과 차이**가 확인됨.
- `scripts/six_package_sql_integration.py::render`는 `Path(stage['path']).relative_to('content')`를 Markdown 링크 경로로 문자열 보간함. Linux에서는 슬래시, Windows에서는 역슬래시가 생성됨. 저장된 `README.ko.md`는 슬래시를 사용함. 이 구조가 Windows 오류의 원인으로 특정되었으며, 새 HEAD의 실제 결과는 아직 NOT_RUN.

## 변경의 정확한 경계

부모 PR #187 파일/원본/기존 V5 S1~S6 계약과 Six/Seven legacy validator는 **그대로 유지**. 새 격리 후보는 S6 전용 새 게이트 `scripts/verify_v5_s6_successor_integrations.py`의 출력 검증을 수정한다.

`canonicalize_six_reading_rows`는 이미 재생성한 Six Package `model(root)`이 제공하는 **3개 SQL 읽기 순서 표**만 대상으로 한다. 각 행의 순서(1/2/3), 이름, `content/` 내부 상대경로, 표 링크 접두 문자열의 **정확한 한 번 등장**을 검사한다. Windows `Path`가 만든 `\` 경로를 같은 파일의 POSIX `/` 표현으로 변경하되 다른 줄·링크·근거·표현은 건드리지 않는다. 처리된 결과는 저장된 Markdown 문서와 **전체 문자열 완전 일치** 검사를 계속 받아야 한다.

예를 들어 SQL 순서의 세 번째 위치와 사용자가 작성한 Markdown 임의 변조를 글로벌 치환해서 숨기는 방식은 금지한다. Seven Package 렌더러는 변형하지 않는다.

추가 검사 14개:
- 실제 현재 OS에서 저장된 Markdown과 동등성
- `PureWindowsPath`를 이용한 Windows 시뮬레이션 및 `PurePosixPath` Linux 재현
- 정해진 3개 외 텍스트 변조·행 누락·중복·순서와 경로 확장·악성 문자열에 대한 fail-closed
- 역사적 원본 핀 변경·허위 Windows 성공·변경 파일 범위 확대 거부

신규 `v5-s7-windows-markdown.json`은 #187 고정 부모, S6 원본 검증기 Blob, 신규 변경 범위 4개 및 권한 HOLD를 선언한다. 새 S6 검증기는 `#185→#187`의 4파일 원본 차이와 `#187→S7`의 별도 4파일 차이를 독립 검증한다. 기존 역사적 소스 1,179·1,080/원본 9개/분기 3개의 출처와 이전 검증 계약은 수정하지 않는다.

## 검증 및 권한

새 HEAD의 Windows와 Linux 테스트는 **NOT_RUN**. PS28의 실패 및 PS29의 성공은 부모 #187에만 유효하다. 새로운 S7이 성공하더라도 `PASS_SCOPED_MODERN_SUCCESSOR_INTEGRATION_LEGACY_HOLD` 이상으로 승격하지 않는다.

기존 레거시 Six 21개/Seven 18개 테스트의 현대 소스 트리 실패 상태는 계속 HOLD. 역사적 fixture PS27의 39/39 성공과 분리한다. 권리 UNKNOWN, Canonical/공개 HOLD, 발행 불가. GitHub Actions 한도 소진, 원본 재고정, 병합, DB/Evidence 쓰기, 배포 금지.
