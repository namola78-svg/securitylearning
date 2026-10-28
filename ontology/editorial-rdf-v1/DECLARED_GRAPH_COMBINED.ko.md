# 편집 RDF와 JOIN 선언 참조의 결합 조회 후보

상태: **격리된 개발 검증 후보 · 운영 공개 HOLD**  
기준일: 2026-10-28 KST

## 목적과 입력

이 후보는 PR #139의 편집 RDF 그래프와 PR #140의 JOIN 선언 참조 그래프를 하나의 RDF Dataset에 담아도 두 그래프의 의미 경계가 유지되는지 검증한다. PR #138~#140의 기존 결과는 각 PR의 별도 증거로 재사용하며, 아래 결합 Dataset·SPARQL 결과·부정 회귀는 새 검증 결과로 따로 기록한다.

| 기존 후보 | 재사용하는 기록 | 기재된 결과 |
| --- | --- | --- |
| #138 | `pr138-baseline-replay.json`, `e2b1d1…` export | 14,246 triple, 945 assertion, SHACL PASS, 기존 회귀 47/47 PASS |
| #139 | `expanded-validation.json`, `9c50b7…` export | 17,761 triple, 1,176 assertion, SHACL·round-trip PASS, 확장 회귀 7/7 PASS |
| #140 | `declared-validation.json`, `declared-reference-audit.json`, `987036…` export | 806 triple, 22 endpoint description, 33 선언 참조, 원본 대조·SHACL·round-trip PASS, 회귀 36/36 PASS |

이전 결과를 이번 결합 검증의 PASS로 재분류하지 않는다. #140의 원격 Actions run은 `runner_id=0`, `steps=[]`이므로 checkout·검사는 **NOT_RUN**이다. PR #141의 두 관찰 run #40676326191 (job #122775570814)과 최신 #40676418144 (job #122775883737)는 completed/failure로 표시됐지만 둘 다 `runner_id=0`, `steps=[]`로 종료되어 checkout·설치·결합 검사·회귀는 **NOT_RUN / VALIDATION_HOLD**다. 로컬 PASS와 원격 미실행은 별도 상태다.

## Dataset과 조회 계약

- 편집 그래프는 PR #139의 `urn:securitylearning:editorial-rdf:v1:supplemental:graph:1e2c8106fdc2864c5bc4f09778705cefd9fc20fa`를 유지한다.
- 선언 그래프는 PR #140의 `urn:securitylearning:declared-reference-rdf:v1:graph:0db097493472401737e1dbc0294d31f69611dd7e`를 유지한다.
- default graph는 비어 있어야 하며 named graph는 위 두 개만 허용한다. N-Quads 재파싱 후에도 두 그래프를 각각 비교한다.
- 편집 assertion은 `GRAPH <편집 그래프>` 안에서, 선언 참조와 provenance는 `GRAPH <선언 그래프>` 안에서만 조회한다. 기본 그래프 union이나 implicit graph 접근을 사용하지 않는다.
- 33개 조회 행 각각의 source, target, `DECLARED_*` 유형, 원본 경로·행 포인터·원래 JSON Pointer, snapshot 경로·포인터, 원래 값, source head, 파일/행 해시, 상태, 승인 플래그와 권위 상태를 고정 원본 JSON 및 PR #140 source-bound 기대값과 대조한다.
- OBJECTIVE 6건, CONCEPT 18건, QUERY 9건을 그대로 보존한다. JOIN query code에서 ID로의 구조적 해석은 #140 검사기에서 수행하며 의미적 동일성 승인으로 취급하지 않는다.
- 결합 검증은 기존 그래프를 수정하지 않는다. 정확히 재생성한 각 그래프와 대조하고, 새 편집 predicate, `owl:sameAs`, `rdf:predicate`, 미등록 그래프, default graph 주입을 거부한다.

## 의미·권리·운영 게이트

선언 참조는 비권위 메타데이터다. 이를 `usesConcept`, `targetsObjective`, canonical 관계, `owl:sameAs` 또는 공식 매핑으로 자동 변환하지 않는다. 외부 전문가 승인은 비공개 개발 검증의 선행조건이 아니다. 전문가 의미 검토, 공식 출처·공식 매핑 확인, 권리 확인, Canonical Authority, 운영 공개 판단은 각각 독립 게이트로 유지한다.

현재 상태는 `semanticEquivalenceApproved=false`, `canonicalAuthority=HOLD`, `officialSourceVerification=HOLD`, `officialMappings=HOLD`, `rightsStatus=UNKNOWN`, `publicationDecision=HOLD`, `publishable=false`, `canonicalWrites=0`, `learnerEvidenceWrites=0`이다. 이 검증기는 DB·서비스·학습자 Evidence를 쓰지 않는다.

## 재현

```bash
python scripts/editorial_rdf_combined.py --output /tmp/securitylearning-rdf-combined
SECURITYLEARNING_COMBINED_TEST_EVIDENCE=/tmp/securitylearning-rdf-combined-negative.json \
  python -m unittest discover -s tests -p test_editorial_rdf_combined.py -v
```

이번 별도 로컬 결과는 `combined-validation.json`, 33행 SPARQL 결과는 `combined-declaration-query.json`, 회귀 증거는 `combined-negative-results.json`에 기록했다. 결합 조회는 RDFLib 7.1.4 / pySHACL 0.30.1에서 PASS_SCOPED, named graph 2개, default graph 0 triple, N-Quads SHA-256 `e88fcaae99627834343231f69d5f74afa49e6ccf0b2aa61872d34d30502aef67`이다. 신규 회귀 9/9 PASS에는 정상 2개와 부정 7개가 있다. 부정 회귀의 PASS는 변형 데이터가 예상된 경계 위반으로 거부됐다는 뜻이다. 로컬 실행 결과와 원격 CI 결과는 하나로 합치지 않는다. PR #141의 최신 원격 job도 runner 미배정으로 `NOT_RUN / VALIDATION_HOLD`다.
