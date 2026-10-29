# PR #137 범위 확장 — SELECT·프로세스 기초

상태: **분리된 검토 후보 · 전문가·의미 동일성·공식 매핑·권리·운영 공개 HOLD**.

**SEC-10 개발 정책 적용(2026-10-28):** 위 HOLD는 현재 후보의 승인·권리·공개 상태 기록이며, 외부 전문가 검토나 승인을 비공개 콘텐츠 집필·온톨로지 후보 확장·독립 교차검토·RDF/SHACL 검증·자동 회귀검사의 필수 선행조건으로 요구한다는 뜻이 아니다. 해당 작업은 전문가 승인 대기 없이 비공개 후보 범위에서 진행할 수 있으며, 실제 수행 주체·도구·대상 버전·결과·미결 사항을 구분하여 기록한다.

`expertApproval=HOLD`(미부여), `semanticEquivalenceApproved=false`, `officialMappingApproval=HOLD`, `rightsApproval=HOLD`, `rightsStatus=UNKNOWN`, `canonicalApproval=HOLD`, `publicationDecision=HOLD`, `publishable=false`, `canonicalWrites=0`, `learnerEvidenceWrites=0`는 그대로 유지한다. 공식 출처 검증·권리/라이선스 확인·의미 검증·Canonical Authority 승인·운영 반영/콘텐츠 공개는 독립된 조건이다. 비공개 개발 허용이나 기술 검사 PASS는 실제 사람 승인, `SOURCE_VERIFIED`/`EXPERT_APPROVED`/`PUBLISHABLE` 상태 전이, 권리 허가, canonical 승격/쓰기 또는 운영 공개 승인이 아니다. 기존 승인 증거 요건과 검증기를 완화하지 않는다.

이 확장은 PR #138의 고정 원본을 수정하지 않고 같은 RDF 생성기와 SHACL Core/SPARQL shapes를 재사용한다. PR #138 원 그래프와 확장 그래프를 각각 검증하고 결과 파일도 분리한다. PostgreSQL·canonical DTO·제품 응답·학습자 Evidence에 연결하지 않는다.

## 범위 대조

PR #137 색인의 384는 그 색인의 전체 탐색 범위다. PR #138은 기존 7개 패키지 250개와 스케줄링 38개를 RDF primary로 설명하고, 문맥 대상 참조 전용 노드 3개와 기존 문맥 참조 4건을 더했다. 따라서 PR #138의 291개 설명·945개 assertion은 의도된 부분집합이다.

| PR #137 항목 | PR #137 수 | PR #138에서의 상태 | 이 확장의 처리 |
| --- | ---: | --- | --- |
| SELECT 보충 | 37 ID · 111 관계 · 4 목표 경로 | 전체 그래프 미포함 | 전체 보충 그래프를 포함하고 SHACL 검증 |
| 프로세스 기초 보충 | 38 ID · 120 관계 · 4 목표 경로 | 전체 그래프 미포함. C-INSTANCE 1개는 문맥 참조 전용 설명으로만 존재 | 원래 38개 엔티티·120관계를 포함. C-INSTANCE는 기존 ID를 유지하고 참조 전용 설명을 원본 provenance의 primary 설명으로 교체 |
| JOIN 재사용 | 보존 ID 22 · 선언 참조 33 · 이 중 objective-only 참조 2 | 전체 JOIN 그래프 미포함 | 22개 원본 ID와 33개 방향 있는 선언 참조를 별도 감사. `DECLARED_*`를 편집 관계 어휘로 추측 매핑하지 않아 RDF edge는 추가하지 않음 |
| TA07 보고서 워크북 | 기존 ID 참조 22 · 새 그래프 엔티티 0 | 신규 워크북 그래프 없음 | 22개 ID 모두 기존 그래프에서 해석되는지 검사. 새 entity·RDF 관계는 추가하지 않음 |

확장 그래프의 합계는 363개 primary 엔티티, 참조 전용 2개, 총 365개 설명, 내부 관계 1,172개, 문맥 참조 4개, 총 1,176개 reified assertion이다. PR #138의 288 primary/3 reference-only/291 설명/941 내부 관계/4 문맥 참조는 별도 결과로 보존한다.

## ID·관계·출처 검사

- SELECT와 프로세스 기초 원본의 75개 entity 레코드와 231개 relation 레코드를 JSON pointer provenance·값 SHA-256으로 연결한다. 원래 편집 ID와 source path를 그대로 쓴다. ID에서 노드 kind를 유추하지 않는다.
- 두 보충 단원의 relation 방향을 유지하고 relation별 domain/range를 원본 kind와 PR #138 contract로 검사한 뒤 같은 SHACL shapes를 실행한다. 문항에서 나가는 `usesConcept`, `targetsObjective`, `hasExplanation`을 저장하고 조회 편의 역관계를 만들지 않는다.
- 프로세스 C-INSTANCE ID `editorial:concept:37531393-db48-5e28-aa9e-90e9e7fdc8b0`는 PR #138에서 이미 참조 전용이었다. 확장 그래프 안에서만 해당 참조 전용 설명을 제거하고 보충 단원의 전체 primary source description을 추가한다. 기준 그래프 자체는 바뀌지 않는다.
- JOIN의 33개 값은 `DECLARED_OBJECTIVE_REFERENCE`, `DECLARED_CONCEPT_REFERENCE`, `DECLARED_QUERY_REFERENCE`로 유지한다. 실제 JSON Pointer의 방향과 ID를 검증하지만 기존 predicate로 승격하지 않는다. 공식 매핑·의미 동일성 승인이 없고 해당 용어는 PR #138의 관계 계약에 없다.
- 워크북 22개 참조는 새 graph object를 만들지 않고 기존 ID 존재만 검사한다. 워크북의 예시·기록은 학습자 Evidence나 새로운 문항으로 해석하지 않는다.
- 원래 `osReadingSequence`는 기존 그래프에서 불투명 JSON 메타데이터로 유지한다. `prerequisiteOf`, `broader`, `sameAs`, canonical `related`는 만들지 않는다.

## 실행

```bash
python scripts/editorial_rdf.py --output /tmp/securitylearning-pr138-baseline
python -m unittest discover -s tests -p test_editorial_rdf.py -v
python scripts/editorial_rdf_supplemental.py --output /tmp/securitylearning-rdf-expanded
python -m unittest discover -s tests -p test_editorial_rdf_supplemental.py -v
```

확장 입력 SHA-256·Git blob SHA·mode는 `supplemental-inputs.json`에 고정한다. PR #138 기준 그래프의 이번 환경 재실행 기록은 `pr138-baseline-replay.json`, 확장 그래프 실행 기록은 `expanded-validation.json`으로 분리한다. 기준 그래프의 기존 47회귀 PASS는 PR #138 제출 기록이며, 별도 확장 회귀 7개는 이 확장의 테스트 결과다. 모든 기술 검사 성공도 전문가 검토, 권리 확인, 공식 매핑, canonical 적격성 또는 운영 공개를 뜻하지 않는다.
