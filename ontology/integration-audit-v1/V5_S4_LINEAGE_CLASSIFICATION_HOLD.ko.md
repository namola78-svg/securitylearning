# V5-S4 — 역사적 원본과 현재 분기 계보 분리 감사

2026-10-30 · Draft · **INVENTORY ONLY / LEGACY VALIDATORS HOLD**

## 발견 근거

PR #182 `de0e2b836383248fcb864b37a61453d7e6ccead6`의 PS23 Windows 및 PS24 Docker Linux에서 다음 기존 baseline 검증이 실패함:
- Seven Package: 18개 중 2 ERROR `PRESERVED_SOURCE_CHANGED:scripts/content_integrity.py`.
- Six Package SQL: 21개 중 2 ERROR `PRESERVED_INPUT_CHANGED:scripts/content_integrity.py`.

PS25는 역사적 원본 Git 객체+SHA-256을 Seven 1,179개 / Six 1,080개 전부 검증함. 그러나 현재 작업 트리 비교에서 Seven `1169 original + 7 V5 successor + 3 unclassified`, Six `1072 original + 5 V5 successor + 3 unclassified`가 보고됨.

GitHub의 고정 HEAD 1,552개 Git Tree 및 역사적 manifest 두 개를 직접 비교해, **미분류는 6종류가 아니라 같은 3개 파일의 두 manifest 중복**임을 확인:

| Path | 최신 Git Blob | 변경 출처 |
|---|---|---|
| `tests/test_editorial_definition_integrity.py` | `67f05546deef6d752ff9ce84601ff0c84c7fd3c7` | `eba275c79835c39ab21f6cd4c05ddfe86743bfc0` (2026-10-30, Git attribute 원본 회귀) |
| `web/eslint.config.mjs` | `32d688313cd8c4df25c804f3bb0d2dee5c671121` | `790e49045bafc759fb81b220f5961bc2d9c39105` (2026-10-29, 비공개 RDF Playwright lint 수정) |
| `web/package-lock.json` | `eef3d1ff2242d687d07c6c2f6f11c1a25d859d7d` | `a2e01946eb7001824a605a82fc76c3faad3c098b` (2026-10-29, 개발 의존성 보안 수정) |

각 최신 Blob은 해당 출처 커밋의 실제 Git Tree 값 및 PR #181/#182 현재 값과 일치한다. **이는 계보 발견이지 역사적 핀 승인이 아니다.**

## 격리 구현

PR #182를 부모로 두고, 소스·원본·Legacy Validator 코드를 전혀 변경하지 않은 별도 브랜치에 다음만 추가:
- `ontology/integration-audit-v1/v5-s4-branch-lineage.json` — 3개 비-V5 분기 소스의 원본/현재 Blob/도입 커밋, 2개 manifest의 정확한 분포를 고정.
- `scripts/verify_v5_s4_branch_lineage.py` — Git tree/commit ancestor/도입 커밋 Blob, 누적 9개 V5 소스, 3개 외부 계보, 역사적 파일의 Git SHA-256 재확인, 체크아웃 바이트, 불법 경로/누락 파일/중복에 대해 fail-closed.
- `tests/test_v5_s4_branch_lineage.py` — 14개 단위/부정 회귀, 원본 재고정·공개 승인·허위 레거시 PASS 차단.
- 이 문서.

## 해석 및 HOLD

신규 게이트의 성공 이름은 `PASS_SCOPED_V5_S4_LINEAGE_CLASSIFIED_LEGACY_VALIDATORS_HOLD`. **현재 파일들이 각자의 고정된 출처로 설명됨**만 뜻하며, 기존 Seven/Six의 2+2 ERROR를 고쳐주지 않는다. 두 Legacy Validator는 **현재 작업 트리에 과거 manifest 해시를 강제**하므로 후속 소스가 들어온 시점부터 실패할 수 있다.

정식 통합에는 두 가지를 **별도** 완료해야 한다:
1. 역사적 재현: 당시 고정 Git Blob으로 구성된 격리된 읽기 전용 검증 루트에서 기존 원본 계약을 검증한다. 기존 manifest·레거시 검증기와 그 테스트의 실패 이력을 삭제하거나 완화하지 않는다.
2. 후속 통합: S1/S2/S3의 9개 이식 파일과 이 문서의 분기 3개를 구별하는 새 Successor-aware 입력 계약·게이트로 최신 학습 통합을 검증한다. 단순 출처만 확인했다고 실제 기획/교육/보안/권리 의미 검증을 PASS 처리하지 않는다.

**최신 S4 HEAD의 Windows/Docker 실제 실행: NOT_RUN.** GitHub Actions 사용 한도 초과. Historical 1,179/1,080핀 변경 금지, V2/V3 계약/기존 V5 계약 변경 금지. GitHub main, 운영 DB, Canonical Authority, 학습자 Evidence, 배포/공개/권리 판정은 모두 HOLD.
