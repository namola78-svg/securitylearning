# V5-S11 — 기존 Actions 2개와 신규 Actions 24개 계보 재검증

2026-10-30 · SecurityLearning · **Draft / S10 원본 수정 금지 / GitHub Actions 실행 금지 / 병합 HOLD**

## PS34 Windows 실패 및 실제 원인

사용자의 PR #193 HEAD `dce8a518558d9719c230e6ddf95a1e413041b57a` 고정 Windows PS34에서는 `s10-contract-18`이 **18/18 PASS**하고, `s10-static-workflow-git-audit`가 `PR191_OR_MODERN_WORKFLOWS_CHANGED`로 HOLD(exit 2)했다.

GitHub의 `truncated=false` 전체 Git Tree와 PR #192→#193 실제 변경 파일 4개를 재조회했다. 과거 `main` 스냅샷 `3d8985622cd61150a8f735eef23e7a58a9a49a4c`에도 다음 2개가 원래 존재한다.

- `.github/workflows/pr-ci.yml`: 원본 Git Blob `6144fadaf740de3023934b8da5ca1399b8e5b41a`
- `.github/workflows/pr10-evidence-archive.yml`: 원본 Git Blob `369678497b9883d554b95a190c800c1a1c427d08`

#192 부모 및 #193 HEAD에는 두 원본과 신규 24개 **총 26개**가 있다. 두 원본 Blob은 동일하고, #192→#193에서는 해당 YAML 자체가 한 개도 변경되지 않았다.

실패 원인은 기존 S10 감사기의 `require(not old_workflows and parent==current, ...)`라는 **기존 원본이 0개라는 잘못된 전제**다. 새 수정에서는 기존 워크플로가 없다고 주장하지 않는다.

## S11의 정확한 변경

- 기존 S10 감사기 `scripts/verify_v5_s10_workflow_static.py` **한 파일만 수정**, 정해진 원본 2개와 24개 신규 워크플로를 결합한 26개 트리를 검증.
- `v5-s11-workflow-baseline.json`: 원래 S10 검증기와 manifest의 정확한 Git Blob, 두 기존 workflow Git Blob, 2+24=26 계보 분리, PS34 실패 이력과 명시적 HOLD.
- `tests/test_v5_s11_workflow_baseline.py`: 17개 positive/negative 테스트. 기존 두 워크플로 누락/변조, 신규 파일 누락/변조/삽입, 잘못된 mode, false PASS, 권한 승격, 파일 범위 확대 시 fail-closed.
- 이 문서.

원래 S10 계약 `v5-s10-actions-static-risk.json`과 24개 YAML의 Git Blob 목록은 **수정하지 않는다**. 이전 S10 소스·manifest Blob도 고정해 변경되지 않았는지 확인하며, **#192→#193의 4파일 S10 범위**와 **#193→S11의 4파일 범위**를 별도로 감사한다.

## 유효한 PASS와 여전히 남는 HOLD

S11이 통과할 경우에도 의미는 `PASS_SCOPED_V5_S11_ORIGINAL_AND_NEW_WORKFLOW_STATIC_MERGE_HOLD`이며, 다음 사실에 한정한다.

1. 고정 `main`에서 기존 Actions 2개 Blob을 온전히 확인.
2. 고정 #193 부모에서 두 기존 파일+24 신규 파일의 Git Blob 및 24개 YAML의 트리거·권한·액션 참조·Job 범위 검증.
3. S11 후보도 동일한 총 26개 YAML을 유지하며, 원본 파일 및 prior contracts에 대한 변경 없음.

이는 **workflow 실행 안전성/비밀의 간접 노출/공급망 취약점/권리/발행/비용/CI 성공**을 의미하지 않는다. 특히 PR 경로 무필터 3개와 `checkout@v4` 2회는 여전히 해결되지 않은 위험이다.

**S11 새 HEAD의 Windows/Docker 실행: NOT_RUN.** GitHub Actions 사용 한도 소진으로 워크플로 실행/재실행 금지, main 병합·배포·운영 DB·Canonical Authority·Learner Evidence 쓰기·권리 승격 모두 금지.
