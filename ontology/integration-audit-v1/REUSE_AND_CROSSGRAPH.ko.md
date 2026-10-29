# Editorial ID 재사용 후보 분류 및 3개 RDF 그래프 교차 참조 감사

**상태:** 비공개·읽기 전용·비권위 기술 검증 후보. 기존 PR #150의 통과 결과를 수정·승격하지 않는다.

## 기반 입력과 경계

- PR #145 고정 HEAD: `5818411334ca541498dbd9f950df77df3c65cad7`
- PR #150의 기존 `scripts/audit_editorial_three_graph_candidate.py`에서 산출하는 tracked-content ID 인벤토리.
- PR #150에서 이전에 검증한 `combined-three-graphs.nq`와 `three-graph-validation.json` (원본 SHA-256 일치 및 named graph 3개 존재 확인).
- 기존 graph: 편집 RDF (#141), 비권위 JOIN 선언 참조 (#141), C02 RDF (#145). 이전 graph별 SHACL PASS를 다시 전체 저장소 의미 승인으로 간주하지 않는다.
- 개발 범위에 Web3, DID, 토큰, 블록체인, 결제 기능 추가 없음.

## 새 검사

1. `content`의 Git 추적 JSON에 있는 **직접 `entities[]`** Editorial ID 재사용 후보를, 실제 JSON Pointer·ID·kind·sourceAssetId/sourceEntityId·locator·정규화 엔티티 페이로드 SHA-256으로 재확인한다.
2. 유형: `DUPLICATE_DECLARATION_IN_ONE_CONTAINER`, `KIND_CONFLICT_ACROSS_CONTAINERS`, `IDENTICAL_ENTITY_PAYLOAD_REUSE`, `ALIGNED_SOURCE_LOCATORS_REVIEW_REQUIRED`, `UNRESOLVED_REUSE_REVIEW_REQUIRED`. **일치한 페이로드도 권위 있는 동일성/승인이 아니다.** 다른 문서의 단순 출현도 충돌로 자동 확정하지 않는다.
3. 세 named graph의 고정 범위, default graph 0, C02↔기존 편집 Entity ID 충돌, `owl:sameAs` 및 허위 선언 승격을 검사한다.
4. `usesConcept`, `targetsObjective`, `hasExplanation`에 한해 각 RDF 그래프의 source/target 엔티티 존재를 검사하고, 기존 선언 참조 33건의 참조 양 끝이 비권위 메타데이터 안에서 기술되어 있는지 확인한다.
5. 선언 메타데이터와 편집 관계를 연결하지 않으며, C02에 대한 승인되지 않은 선언 cross-link를 거부한다. 타입·참조 비약으로 새 원본 관계를 생성하지 않는다.

## Windows PowerShell 로컬 재현

필수: Python 3.12 / rdflib 7.1.4 및 기존 #150 검증에 사용했던 격리 체크아웃·원본 N-Quads. 원격 GitHub Actions 미실행을 로컬 PASS와 혼동하지 않는다.

작업 브랜치의 새 별도 checkout에서 다음을 실행한다. 아래 경로는 2026-10-29의 기존 성공 실행 증거를 가리키며, 사용자의 실제 폴더와 다르면 해당 경로만 수정한다. `--out`은 기존에 존재하지 않는 폴더여야 한다.

```powershell
$source = 'D:\SecurityLearning-Auto\runs\extended-ontology-audit-20261029-144246-066'
$verified = 'D:\SecurityLearning-Auto\runs\verify-pr150-audit-20261029-151826-801'
$python = "$source\audit-venv-py312\Scripts\python.exe"
$checkout = 'D:\SecurityLearning-Auto\checkout-reuse-crossgraph'
$report = Get-ChildItem -LiteralPath $verified -Filter 'three-graph-validation.json' -File -Recurse | Select-Object -First 1
$nquads = Join-Path $report.DirectoryName 'combined-three-graphs.nq'

Push-Location $checkout
& $python -m unittest discover -s tests -p 'test_editorial_reuse_crossgraph.py' -v
Pop-Location

& $python "$checkout\scripts\audit_editorial_reuse_crossgraph.py" `
  --pr145-root "$source\isolated-pr145-lf" `
  --three-graph-nq $nquads `
  --three-graph-report $report.FullName `
  --out 'D:\SecurityLearning-Auto\runs\reuse-crossgraph-audit-new'
```

## 증거 파일과 판정

- `editorial-id-reuse-classification.json`: 후보 ID별 유형, 출현 위치·출처 SHA 및 원본 식별자.
- `cross-graph-reference-audit.json`: graph별 의미 참조 endpoint 검사와 33건 선언 참조의 비권위 경계.
- `summary.json`: `PASS_SCOPED_NOT_CANONICAL` 또는 실패시 표준 출력 `HOLD`.

**유의:** 이 신규 PR의 실제 Windows 소스 체크아웃에 대한 실행 증거는 최초 작성 시 `NOT_RUN`이다. 합성 단위 테스트 통과와 실제 3-graph 입력 검증을 분리한다. 권리·라이선스 UNKNOWN, Canonical Authority HOLD, 운영 공개 HOLD를 유지한다. 외부 전문가 승인 절차를 비공개 개발의 필수 조건으로 추가하지 않으며 실재하지 않는 승인을 만들지 않는다.
