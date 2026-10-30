# V5-S2 — Review JSON/Markdown POSIX 경로 직렬화 격리 후보

2026-10-30 · Draft / HOLD · 진단 PS20 근거

## 원인 및 근거

PS19에서 **입력 변경이 없는데도** `objectiveReview`와 `securityReview`가 실패했다. 의도적 마지막 입력 변경 시에는 `CONTENT_INPUT_CHANGED`가 정확히 발생했다.

PS20의 직접 비교:
- Objective Review: 저장 JSON 차이 표본 51개 중 출력된 사례는 모두 `SEPARATOR_ONLY` 또는 `KEY_MISMATCH_SEPARATOR_ONLY`; Markdown은 304줄 동일 길이 및 `markdownPathSeparatorOnly=true`.
- Security Review: `review JSON is stale, altered or missing a record`라는 ValueError, JSON 차이 표본은 `SEPARATOR_ONLY`. Markdown은 **96줄이 바뀌고** `markdownSeparatorOnly=false`로 나와 경로 이외 원인이 있는지 아직 미확정. 이 차이는 성공으로 가정하지 않는다.

## 변경 범위

고정 PR #180 `a652e41e69e1c8f7caf0578681e7b886cd823c63` 위에서, PR #170 `2fdc4d28f11ca619463915d46009602494eff53a`의 다음 소스 **3개**를 바이트 동일하게 이식:
- `scripts/content_integrity.py`
- `scripts/editorial_review_handoff.py`
- `scripts/security_annotation_review.py`

표준화 목적은 저장소 상대경로의 `Path.as_posix()` 일관성을 회복하는 것이다. 기존 역사적 `content/validation/review/*.json`, `*.md`, 원본 `content/`와 기존 V5 선택/S1 manifest는 수정하지 않는다.

새 파일:
- `ontology/integration-audit-v1/v5-s2-review-serialization.json`: 각 파일의 이전 Blob와 #170 원본 Blob, 변경 범위, 검증 상태 `NOT_RUN`, Canonical/rights/publication `HOLD`.
- `scripts/verify_v5_s2_review_serialization.py`: 실제 Git 객체와 정확한 8개 변경 경로, 원본 3개 Blob, 기존 V5/S1 manifest 보존, Review artifact 변조 0건을 읽기 전용 검증.
- `tests/test_v5_s2_source_contract.py`: 불법 4번째 파일, 증거 승격, Blob 해시 변조 및 권한 승인 거부 10개.
- `tests/test_v5_s2_review_consistency.py`: 기존 Objective/Security 저장 JSON·Markdown과 재생성 결과의 **완전 동일성** 및 두 게이트 PASS, 원본 4개 파일 불변 검사 7개.

## 필수 실제 Windows 실행

- 격리된 전체 Clone에서 최신 S2 HEAD를 고정하고 Windows `core.autocrlf=true`, `git status` tracked-clean을 확인한다.
- Python 3.14.5 + 기존 `jsonschema`를 사용한다.
- V5-S2 출처 감사와 신규 10개 계약·7개 Review 회귀를 실행한다.
- 과거 `test_editorial_input_stability.py` 21개 및 `test_editorial_review_handoff.py`, `test_editorial_definition_integrity.py`를 **기존 assertion 수정 없이** 실행한다.
- Security Markdown이 여전히 다르면 FAIL/HOLD로 유지하고, 결과에 차이 원인을 별도로 기록한다. 원본 Ledger·Markdown을 재생성하거나 승인값을 변경하지 않는다.

이전 PS18의 20/21 통과·1 실패는 구 HEAD 기준 실패로 남아 있으며, PS19/PS20은 **진단**이지 PASS 승계가 아니다.

## 권한과 해석

결과 `PASS_SCOPED_V5_S2_SOURCE_PROVENANCE_REVIEW_GATES_UNVERIFIED`는 출처 검증에 국한되며 실제 두 Review 게이트의 PASS를 의미하지 않는다. 모든 테스트가 동일한 새 HEAD에서 성공한 뒤에도 범위 제한 `LOCAL_SCOPED`이며 전체 9개 소스 통합, Canonical 승인, 권리 정리, 공식 매핑/공개/배포 승인 또는 원격 CI PASS로 승격하지 않는다.

GitHub Actions는 사용 한도 초과로 재실행하지 않는다. V2/V3, 역사적 1,179핀, 콘텐츠 원본, Review 산출물, main, DB와 Learner Evidence 쓰기 모두 금지한다.
