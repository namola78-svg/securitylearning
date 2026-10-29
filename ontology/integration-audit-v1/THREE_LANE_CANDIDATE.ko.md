# SecurityLearning: 3개 Draft 흐름의 비공개 격리 통합 후보

기준일: 2026-10-29 KST  
판정: **FILE_BLOB_UNION_PASS / COMBINED_EXECUTION_NOT_RUN / CANONICAL_HOLD**

## 고정 입력 — 움직이는 PR 브랜치를 결합 권위로 취급하지 않음

| 범위 | PR | 통합 후보에 채택한 정확한 HEAD |
| --- | --- | --- |
| 8개 독립 패키지·C02/3 named graph 검사 | #149 (하위 #145·#141) | `424da468ee9d5543438a9ad4370e9398aca2aa29` |
| RDF 사전검사·비공개 HTML/브라우저·개발 의존성 보안 수정 | #154 (하위 #153·#148) | `7d5831ea9e8c5e5b2eee912b50c169e2e4dfba9c` |
| Editorial ID·출처·P1/P2 별칭 후보 감사 | #155 (하위 #152·#150) | `ba2573549b76eda91c0bf95f7609d18b29304a58` |

기본 소스는 #154의 트리이며 **기존 세 PR 어느 것도 병합·종료·공개하지 않았다**. 새 브랜치에만 읽기 전용 후보 파일을 구성했다. 다른 작업이 #149를 갱신해도 그 결과가 이 후보에 자동 편입되지 않는다. 이후 HEAD 변경은 새 차이를 다시 비교해야 한다.

## 파일 정합성 — GitHub의 전체 재귀 트리에서 확인

- GitHub API의 세 소스 트리와 결합 Git tree `e075c67ed18a94f00b31f86e6d17261799bfa881`를 Blob SHA 단위로 대조했다. 모든 응답 `truncated=false`.
- 생성된 결합 트리에는 **1,372개 파일 blob**. 기대한 1,372개 경로·blob과 실제 결합 트리 **불일치 0**.
- #149에서 #154와의 차이 중 **50개 파일** 적용: #154에는 없던 C02/3-graph/모듈 출처 감사 등 파일 47개 추가, 기존 공통 파일 3개 변경.
- #155에서 **#149 및 #154 양쪽에 없는 파일 10개** 추가. 동일 경로가 중복 제안된 것은 1회만 계산했고, #149·#155의 공통 blob 충돌 0건 확인.
- 기존 공통 파일의 차이는 정확히 5개였다. 출처별 선택은 다음과 같다.

| 경로 | 채택 출처 | 이유 |
| --- | --- | --- |
| `.github/workflows/editorial-rdf-combined.yml` | #149 | 3-graph semantic/SHACL/ID 검증 job 경로 보존 |
| `scripts/scheduling_navigation_integration.py` | #149 | C02·Windows 경로 정규화 및 고정 근거 유지 |
| `tests/test_scheduling_navigation_integration.py` | #149 | 실제 Windows path-equivalence 및 변조 회귀 보존 |
| `web/eslint.config.mjs` | #154 | 비공개 브라우저 검증기의 `document/window` 오류 19건 수정 보존 |
| `web/package-lock.json` | #154 | `fast-uri@3.1.9` / `undici@8.12.3` 수정, 다른 lock 범위 보존 |

파일 blob 결합은 **실제 통합 검증 통과가 아니다**. Git tree가 같다는 사실만으로 Python import, C02·RDF SHACL, 증거 판정, HTTP, Browser, 권리/승인을 확인했다고 표시하지 않는다.

## 새 후보에서만 실행할 기술검증

전체 checkout 및 고정 Python **3.12** 환경에서, 먼저 기존 해시 잠금 RDF dependency를 설치하고 C02 고정 버전 JSON Schema 도구를 추가한다. 이후 다음 **읽기 전용 검사**를 실행한다.

```powershell
python scripts/editorial_rdf_source_preflight.py
python scripts/check_eight_package_c02.py
python scripts/repository_editorial_id_audit.py
python scripts/reconcile_module_source_refs.py
python scripts/three_graph_cross_semantic.py
python scripts/three_graph_cross_shacl.py
python -m unittest discover -s tests -p "test_three_graph_isolation.py" -v
python -m unittest discover -s tests -p "test_three_graph_cross_shacl.py" -v
python -m unittest discover -s tests -p "test_reconcile_module_source_refs.py" -v
python -m unittest discover -s tests -p "test_editorial_reuse_crossgraph.py" -v
python -m unittest discover -s tests -p "test_p1p2_semantic_boundary.py" -v
```

모든 단계는 하나라도 실패하면 HOLD. 과거 개별 PR의 합성/로컬 검증을 새 복합 HEAD의 PASS로 대체하지 않는다.

`scripts/audit_editorial_three_graph_candidate.py`는 **원본 #141·#145 두 개의 정확한 별도 checkout 및 N-Quads/SHACL 고정 evidence 경로**를 요구하므로 단일 결합 checkout만으로 자동 성공이라고 판정하지 않는다. `scripts/audit_editorial_reuse_crossgraph.py`는 이전 3-graph evidence의 실제 SHA 일치를 요구한다. `scripts/audit_p1p2_semantic_boundary.py`는 외부 dossier를 요구한다. 이 자료를 확보하지 않고 감사 결과를 추측하거나 만들지 않는다.

## 정책·출판 경계

- 추가된 그래프는 *편집 RDF / JOIN 선언 참조 RDF / C02 RDF* 세 개의 named graph로 격리한다. 기본 그래프/원하지 않은 cross-graph semantic edge/선언 참조를 학습 의미 관계로 승격하지 않는다.
- P1/P2 종류 별칭·재사용 후보는 **가설/HOLD**이며 source-local ID가 canonical identifier로 승격된 것이 아니다.
- 외부 전문가 승인 대기는 비공개 개발 선행 조건이 아니다. 단, 원본/공식 출처·권리/라이선스·의미 검증·Canonical Authority 승인·공개 정책은 **독립 게이트**로 유지한다.
- `rightsStatus=UNKNOWN`; `publicationDecision=HOLD`; `publishable=false`; `canonicalWrites=0`; `learnerEvidenceWrites=0`.
- **아직 미실행:** 이 결합 브랜치에 대한 Python 실제 RDF/SHACL, Windows ID/출처 감사, Node 웹 브라우저/HTTP, GitHub Actions 원격 검증. 기존 PR #148/#153/#154 로컬 성공은 개별 기준 커밋의 증거다.
- 프로덕션 DB 변경, Vercel 배포, 기본 브랜치 병합, 권리/공식 승인 조작, 실제 학습 Evidence 쓰기 없음.


## 상위 #149의 후속 해시 정합성 수정 선별 반영

#149의 고정 입력 트리를 구성한 뒤 상위 #149 HEAD `61ca37d4795ab4a4c89a60dc8fcff83fa5e5eeac`에서 `scripts/reconcile_module_source_refs.py`의 `digest()` 호출에 **`allow_nan=False`를 추가하는 정확히 1줄 변경**이 발생했다. 원본 Git blob `b688ccad196f502be0676eba1aa30e1ca2c37f21`을 이 후보에도 내용 동일하게 적용했다.

- 후보 최초 결합 트리 `e075c67ed18a94f00b31f86e6d17261799bfa881`의 **1,372개 blob / 불일치 0** 증거는 *선별 변경 이전의 정확한 snapshot*에 대한 것이다. 지금 Git HEAD는 감사 문서 추가 + 위 단일 파일 변경으로 후속 커밋을 가지며, 초기 Git 트리 SHA를 현재 HEAD의 tree SHA라고 표시해서는 안 된다.
- 이 추가 변경은 비표준 JSON NaN·Infinity를 canonical JSON digest 입력으로 허용하지 않는 fail-closed 수정이다. 그 밖의 후속 #149 커밋이 자동 동기화된 것은 아니다.
- 이 변경 자체 및 결합된 전체 Python/SHACL/ID 감사의 실행은 여전히 `NOT_RUN`; 외부 출처·권리·canonical·운영 출판은 `HOLD`.
