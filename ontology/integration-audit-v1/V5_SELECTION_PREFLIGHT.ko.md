# Successor V5 소스 선택 사전계약 — 검토 전용 / HOLD

작성: 2026-10-30 · SecurityLearning · V5 **준비 단계**, 실제 소스 이식 아님

## 근거와 정확한 기준

- 공통 조상: `7d5f522302b7dd0f3a9e172cd0cc76d70c11f373`
- PR #170 원본 HEAD: `2fdc4d28f11ca619463915d46009602494eff53a`
- PR #176 정책 후보 HEAD: `5cd71c5de4ff688a8aa85c7f3a8b72f2c322fded`
- PR #178 분기 감사 HEAD: `db1b7cc2a78e642a15d380853e3c8d871dd1758c`
- PS16의 Windows 출력: `PASS_SCOPED_INVENTORY_ONLY_HOLD_INTEGRATION`, 오프라인 회귀 10개 및 실제 분기 인벤토리 감사 PASS. 신규 V5 이식 승인이나 기능 통합 PASS는 아님.

원본 저장소 변경 경로 16개(#170) / 129개(#176)의 교집합은 바이트가 동일한 3개이다. #170 전용 13개 파일은 의미가 다른 두 유형으로 구분한다.

## 검토 대상 9개

`scripts/content_integrity.py`, `scripts/editorial_input_stability.py`, `scripts/editorial_review_handoff.py`, `scripts/process_basics_review.py`, `scripts/scheduling_basics_review.py`, `scripts/security_annotation_review.py`, `scripts/seven_package_companion_integration.py`, `scripts/six_package_sql_integration.py`의 8개 구현 및 `tests/test_editorial_review_handoff.py` 1개가 **수동/독립 검토 대상**이다.

각 파일의 `sourceBlobSha`(#170)와 `targetBlobSha`(#176)를 `successor-v5-selection-hold.json`에 동결했다. 이 파일들은 서로 다른 실제 구현이며, `carried=false`와 `decision=REVIEW_HOLD`가 기본이다. 해시가 일치해도 의미 동일성·권리·회귀 성공을 자동 승인하지 않는다.

## 참조 전용 4개 (복사 금지)

PR #170의 V2/V3 manifest 및 그 검증기 2개는 **원래 #161/#170 이력과 고정 변경 파일 범위에 종속된 역사적 계약 자산**이다. V5 준비 HEAD에서 단순 복사하거나 기존 manifest의 고정 해시를 갱신하지 않는다.

실제 통합 코드가 선정된 후에는 출처 해시와 원본 기준을 새 독립 V5 manifest/검증기로 표현해야 한다. 이 문서 및 JSON은 그 이전의 **소스 선택 검토 기록**일 뿐 최종 V5 successor provenance가 아니다.

## 실제 검증기

`scripts/verify_v5_selection_preflight.py`는 원본 전체 Git 객체가 있는 로컬 clone에서 PR #170/176/178의 정확한 SHA, 공통 조상, 신규 변경 파일 범위(본 manifest·검증기·회귀·이 문서의 4개), 9개 후보의 양쪽 실제 Git Blob, 이식 0건, 4개 참조 전용 파일의 #176/V5 HEAD 부재, 공통 3개 동일 Blob, 승인 HOLD를 확인한다. 이 결과의 성공 명칭은 반드시 `PASS_SCOPED_V5_SELECTION_ONLY_INTEGRATION_HOLD`이다.

`tests/test_v5_selection_preflight.py`에는 구조·해시·권한·이식 상태 변조를 거부하는 오프라인 회귀 10개가 포함된다.

### Windows 로컬 실행

Python 3.12 이상, Git, 세 정확한 HEAD 객체가 존재해야 한다. 격리된 **신규 V5 Draft HEAD**로 전체 clone한 뒤 PowerShell에서 아래 두 명령을 실행한다.

```powershell
$repo = 'C:\path\to\clean-v5-draft-clone'
$python = 'C:\Python314\python.exe'
& $python -X utf8 -B -m unittest discover -s (Join-Path $repo 'tests') -p test_v5_selection_preflight.py -v
& $python -X utf8 -B (Join-Path $repo 'scripts/verify_v5_selection_preflight.py') --repo $repo --out (Join-Path $env:TEMP ('sl-v5-selection-' + [guid]::NewGuid().ToString('N') + '.json'))
```

검증은 원본 Git 파일을 **읽기만** 한다. `--out`은 저장소 바깥에 존재하지 않는 신규 경로로 지정한다. 해당 시점의 SHA와 로그/JSON을 개별 보존한다. 기능 병합이나 사전 선택 승인이 자동으로 일어나지 않는다.

## 이후 실제 기능 통합을 위한 필수 관문

1. 9개 변경 구현의 차이·보안 영향·포함 범위를 개별 승인 없이 검토하고, **보류 판단을 명시적으로 해소**할 수 있는 검증 근거를 확보한다.
2. 별도 격리 통합 HEAD에서 채택할 소스 코드만 반영한 후 새로운 V5 successor provenance(변경 전/후 Git Blob, SHA-256, 이전 원본 참조, 보류 상태)를 작성한다. 현재 V2/V3 원본 파일은 유지한다.
3. 결합 HEAD의 68개 원본·1,179개 역사적 기준과 변경된 successor 파일을 구분해 검증하고 양쪽 보안·편집·온톨로지·SHACL/HTML 회귀를 재실행한다.
4. 원격 CI는 Actions 사용 한도 복구 전까지 HOLD로 유지하고 과금 가능한 재실행은 하지 않는다. 병합 및 배포 승인 또한 별도 게이트다.

**권리 UNKNOWN / Canonical HOLD / Publication HOLD / publishable=false / CanonicalWrites=0 / LearnerEvidenceWrites=0.** 기존 원본 핀을 수정하지 않고 GitHub Actions, main, 운영 환경에도 쓰지 않는다.
