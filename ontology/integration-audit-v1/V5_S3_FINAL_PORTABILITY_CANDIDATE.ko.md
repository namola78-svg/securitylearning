# V5-S3 — 마지막 5개 Windows 포터빌리티 소스 이식 후보

2026-10-30 · PR #181을 기준으로 한 격리 Draft · Canonical/권리/공개 HOLD

## 목적과 불변 기준

Windows PS21은 PR #181 `81eea4a7a43338ee974a6f10628c60a1e2f8f651`에서 108개 범위 회귀 PASS, Docker Linux PS22는 같은 HEAD에서 132개 회귀 PASS를 기록했다. 이들은 **PR #181의 증거**이며, 새 S3 HEAD의 테스트 결과로 승계하지 않는다.

원본 PR #170 `2fdc4d28f11ca619463915d46009602494eff53a`와 #181을 대조한 결과, 남은 차이 5개 파일은 총 14개 줄 수정(4개 구현 파일에서 각 2줄, Objective Review 테스트 파일에서 6줄)로 확인됐다. 함수 추가·제거는 없다.

**이식한 5개 파일:**
- `scripts/process_basics_review.py` — `str(Path)`로 직렬화하던 2개 repository-relative 경로를 `.as_posix()`로 변환
- `scripts/scheduling_basics_review.py` — 같은 범위의 2개 경로 변환
- `scripts/seven_package_companion_integration.py` — Workbook/OS 학습 자료 2개 상대경로 변환
- `scripts/six_package_sql_integration.py` — SQL Table/Select 자료 2개 상대경로 변환
- `tests/test_editorial_review_handoff.py` — 6개 텍스트 파일 I/O 호출에 명시적 `encoding="utf-8"` 추가

기존 PR #170 Git Blob SHA를 각 후보 파일에 **정확히 적용**했으며, 별도 `v5-s3-final-portability.json`에는 변경 전/후 Blob, 변경 줄 수, S1/S2를 포함한 누적 9개 구현·테스트 Blob, 승인 HOLD를 고정한다.

## 출처 검사기

`scripts/verify_v5_s3_final_portability.py`는 다음 사항을 fail-closed 검사한다.

- 부모 #181과 PR #170의 정확한 Git commit 객체 및 ancestor, 변경 경로 9개 한정(이식 5개+새 문서/manifest/검증기/테스트)
- 새 5개 파일의 부모 Git Blob·원본 Git Blob, 정확한 변경 줄 수, Windows checkout에서 원시 바이트 동일성
- 이전 S1/S2 4개 파일과 합친 총 9개 이식 파일이 현재 HEAD에서 #170 원본 Git Blob과 동일한지 여부
- 기존 V5 selection/S1/S2 원본 계약 3개 유지, V2/V3 검증기·manifest 네 개의 무단 이식 거부
- `content/` 원본 무변경, 인덱스 17모듈/68개 파일의 Git Blob 및 Windows checkout byte preservation, 카탈로그 바이트 보존
- 권리 UNKNOWN, Canonical/공개 HOLD, `publishable=false`, 학습자 Evidence/운영 DB 쓰기 없음

**성공 상태 `PASS_SCOPED_V5_S3_NINE_SOURCE_BLOBS_NOT_FULL_INTEGRATION`는 source-byte gate만 의미**한다. 누적 9개의 코드가 같은 Blob이더라도 권리/최종 의미·상품 기능 통합/실제 운영 승인 또는 과거 V2/V3 의존 계약의 신규 HEAD 검증이 되지는 않는다.

## 실제 검증할 회귀

`tests/test_v5_s3_final_portability.py` 신규 14개 부정 회귀 외에, 기존 Process(17), Scheduling(19), Seven Package(18), Six Package SQL(21), Objective Handoff(23) 등 각 test file을 새 HEAD에서 실행해야 한다. 이전 PR #181의 Input Stability(21), Security Review(30), Editorial Definition(17), S2 persisted JSON/Markdown exact checks(7)도 함께 유지한다. Docker Linux Python 3.12와 Windows Python 3.14를 별도 실행·보고하며 두 환경의 PASS를 혼동하지 않는다.

## 안전 경계

- 새 S3 HEAD 실제 Windows와 Docker 테스트: **NOT_RUN**, CI: `HOLD_ACTIONS_QUOTA`.
- 기존 `content/`, `content/validation/review/*.json` 및 `*.md` 원본, 1,179개 역사적 원본 핀, V2/V3 manifest, 기존 selection/S1/S2 계약은 일절 변경하지 않는다.
- 기존 1,179개 원본 전수 검사는 PS14의 #170 계열 검증이며, 신규 S3에서 재수행한 것으로 표시하지 않는다.
- 내부 소스 이식이 완료됐어도 전체 Semantic/Skill/Evidence/Canonical Authority 통합이나 production readiness를 승인하지 않는다.
- GitHub Actions 과금·재실행, main 병합, 공개·배포, Canonical 및 DB/Evidence 쓰기 모두 HOLD다.
