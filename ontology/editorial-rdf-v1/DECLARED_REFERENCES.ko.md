# JOIN 선언 참조의 비권위적 RDF 메타데이터 후보

기준일: 2026-10-28 KST. 별도 Draft 후보이며 운영 공개 및 학습자 Evidence 변경은 HOLD다.

## 기준과 원본 대조

- PR #139 최신 HEAD: `0db097493472401737e1dbc0294d31f69611dd7e`.
- PR #138 HEAD: `1e2c8106fdc2864c5bc4f09778705cefd9fc20fa`.
- JOIN 원본 참조 snapshot: `7d5f522302b7dd0f3a9e172cd0cc76d70c11f373`의 `content/reused/handbook-v47/sql-join/reference-projection.json`.
- 같은 snapshot의 `source-values.json`에서 보존된 원래 값과 JSON Pointer를 대조한다. 두 파일의 SHA-256은 새 검사기 `PINS`에 고정되어 있다. 검증 입력 39개 기존 파일의 Git blob SHA가 #139 tree와 일치함을 별도 확인했다. 전체 저장소/제품 검증을 수행했다는 의미는 아니다.
- 원본은 편집 ID 22개, 선언 참조 33건이다. OBJECTIVE 6건, CONCEPT 18건, QUERY 9건이며, 전부 `PROPOSED`, `semanticApproval=false`, `canonicalRelationId=null`이다.

기존 #139는 SELECT·프로세스 확장을 수행하고 JOIN ID·방향·포인터를 별도 감사한다. 기존 JOIN QUERY 감사는 target의 query namespace를 검사한다. 이 후보는 원본 질문의 `queryReferences` 코드(예: `J01`)를 원본 `queryCases.code`에서 찾아 **해당 원본의 보존된 ID**와 일치하는지도 검사한다. 이는 코드와 ID의 구조적 대조이며 개념 의미 동일성이나 공식 매핑의 승인이 아니다. `declared-reference-audit.json`에 33건의 원본 방향, 두 포인터, 원래 코드/ID 값과 RDF 자원 식별자를 남긴다.

## 모델과 의미 경계

기존 namespace `urn:securitylearning:editorial-rdf:v1:`와 분리하여 `urn:securitylearning:declared-reference-rdf:v1:`를 사용한다(이하 `d:`). 새 graph 이름은 `d:graph:0db097493472401737e1dbc0294d31f69611dd7e`다. 기존 #138·#139 named graph 및 원본 파일은 변경하지 않는다.

| 구분 | 기존 편집 관계 | 새 선언 참조 메타데이터 |
| --- | --- | --- |
| 자원 유형 | 기존 `editorial-rdf:v1:Assertion` | `d:DeclaredReference` |
| 관계 표현 | 원본 predicate의 source→target triple 및 assertion 출처 | 참조 자원에서 `d:source`, `d:target`, `d:declarationType`을 보존 |
| 의미 | 원본 편집 관계 어휘와 방향 계약을 따르는 PROPOSED 관계 | 원본에 이 참조가 선언됐다는 비권위적 기록 |
| 세 유형 | 기존 어휘를 유지 | `DECLARED_OBJECTIVE_REFERENCE`, `DECLARED_CONCEPT_REFERENCE`, `DECLARED_QUERY_REFERENCE`를 정확한 문자열로 보존 |
| 자동 승격 | 기존 승인 절차 유지 | `usesConcept`, `targetsObjective`, canonical relation, `sameAs`, 공식 매핑을 생성하지 않음 |

새 참조는 `rdf:Statement`를 사용하지 않으며 `rdf:predicate`도 만들지 않는다. `d:declarationType`의 문자열을 RDF predicate로 실행하지 않는다. 새로운 domain/range·subProperty·추이·동일성 추론을 추가하지 않고 SHACL 엔진의 inference는 `none`이다. 원본 편집 ID는 그대로 URI로 사용하되 새 graph 안에서는 `d:EndpointDescription`이라는 **메타데이터 설명**만 추가한다. `editorial-rdf:v1:Entity`, SKOS Concept 또는 신규 canonical 개념으로 계산하지 않는다. 기존 graph와 합친 union은 이 후보의 검증·운영 계약에 포함되지 않는다.

참조 자원 ID는 `reference-projection.json#/projectedReferences/{index}`의 SHA-256으로 만든 export occurrence ID다. 원본에 없는 편집 관계 ID나 canonical 관계 ID를 발급한 것이 아니다. JSON 배열 순서가 바뀌면 occurrence ID가 바뀌므로 기존 의미적 stable ID로 재사용하면 안 된다.

| 필드 | 보존 내용 |
| --- | --- |
| `d:source`, `d:target` | 원본의 편집 ID와 방향 |
| `d:declarationType` | 원본 DECLARED 유형 문자열 |
| `d:rowPointer` | `reference-projection.json`의 `/projectedReferences/{index}` |
| `d:originalPointer` | 원래 문서 기준 `/sqlJoinLab/questions/...` JSON Pointer |
| `d:snapshotPath`, `d:snapshotPointer` | `source-values.json`에서 실제 조회 가능한 `/records/{index}/value/...` |
| `d:originalValue` | 원래 참조 값; QUERY는 `J01` 같은 코드, 나머지는 편집 ID |
| `d:sourcePath`, `d:sourceHead`, `d:sourceFileSha256`, `d:sourceValueSha256`, `d:snapshotFileSha256` | 파일·snapshot·원본 참조 행의 provenance |
| `d:projectionState`, `d:semanticApproval`, `d:authority` | `PROPOSED`, `false`, `NON_AUTHORITATIVE` |
| `d:canonicalRelationIdIsNull` | `true`; RDF에 JSON null이 없어 사용하는 명시적 null 표시. canonicalRelationId 속성 자체는 허용하지 않음 |

endpoint 설명 22개도 원본 ID, 종류, 원래 위치, snapshot 위치, 원본 값 해시와 snapshot 파일 해시를 보존한다. 원고 본문은 새 graph에 복제하지 않는다.

## SHACL 검증 계약

`declared-shapes.ttl`은 세 유형, 방향·endpoint 종류, cardinality, 상태와 중복을 검사하는 공통 SHACL template다. **이 template 단독으로 전체 provenance 검증이 완료되지는 않는다.**

검사기는 고정 SHA-256을 통과한 원본에서 33개 참조와 22개 endpoint의 기대값을 만들고, 각 expected URI를 `sh:targetNode`로 지정한 closed binding shapes를 컴파일한다. 모든 속성은 `minCount=1`, `maxCount=1`, 원본에 바인딩된 `sh:hasValue`를 가진다. 이 때문에 타입을 지우거나 자원 전체를 삭제해도 검사를 피하지 못한다. 검증 대상 RDF의 주장·해시로 기대값을 재구성하지 않으므로 자기 일관적인 provenance 변조도 거부한다.

전역 subject 허용 목록과 별도 SPARQL guard는 예상 밖 자원 및 알려지지 않은 predicate만 사용하는 우회 자원을 거부한다. 참조 source/type/target 조합의 중복은 SHACL SPARQL로 검사한다. JSON 배열의 중복은 RDF set으로 합쳐지기 **전에** 원본 preflight에서도 검사한다. 원본 ID·종류·코드·포인터·대상 누락과 33건의 완전성을 대조한다.

단일 named graph와 빈 default graph 계약은 Dataset 단계에서 검사한다. SHACL은 허용된 graph에 대해 실행한다. Dataset scope 검사와 원본 byte pin 검사를 SHACL 실행으로 집계하지 않는다. 엔진 옵션은 `meta_shacl=true`, `inference=none`, `advanced=false`, `js=false`, `do_owl_imports=false`다. SHACL PASS는 의미·전문가·권리·공식 매핑·공개 승인 PASS가 아니다. 검사기·pin·shape 자체를 동시에 임의 수정하는 공격에 대한 서명/독립 공급망 검증은 범위 밖이며 변경 시 별도 코드 리뷰가 필요하다.

## 재현과 실행 증거

기존 `requirements.lock`의 RDFLib 7.1.4 / pySHACL 0.30.1을 그대로 사용한다. 저장소 밖의 새 디렉터리에 결과를 쓴다.

```bash
python scripts/editorial_rdf.py --output /tmp/declared-pr138-replay
python scripts/editorial_rdf_supplemental.py --output /tmp/declared-pr139-replay
python -m unittest discover -s tests -p test_editorial_rdf.py -v
python -m unittest discover -s tests -p test_editorial_rdf_supplemental.py -v
python scripts/editorial_rdf_declared.py --output /tmp/declared-metadata
SECURITYLEARNING_DECLARED_TEST_EVIDENCE=/tmp/declared-negative.json \
  python -m unittest discover -s tests -p test_editorial_rdf_declared.py -v
```

새 출력의 `declared.nq`, `bound-shapes.ttl`, `shacl-report.ttl`, `reference-audit.json`, `validation.json`은 별도 검토에 사용할 수 있다. `bound-shapes.ttl`에는 공통 template과 원본 바인딩이 모두 포함된다. RDF parser와 직렬화된 binding shapes를 다시 읽어 SHACL을 재실행한다. 생성된 graph와 shapes는 CI artifact로 보존하며 원고·기존 graph를 덮어쓰지 않는다.

새 로컬 결과와 기존 기준 재실행은 `declared-validation.json`, `declared-baseline-replays.json`, `declared-negative-results.json`, `declared-regressions.txt`에 분리한다. 원격 CI는 실제 runner와 steps가 수행됐는지 확인한 뒤 별도로 보고한다. CI runner 설정·결제·필수 검사나 배포 설정을 변경하지 않는다.

### 이번 로컬 실행 결과

| 검사 범위 | 결과 |
| --- | --- |
| #138 원 그래프 재실행 | 14,246 triples / 291 설명 / 945 assertion, RDF parser·SHACL PASS, export SHA-256 기존 값과 동일 |
| #139 SELECT·프로세스 재실행 | 17,761 triples / 365 설명 / 1,176 assertion, RDF parser·SHACL·round-trip PASS, export SHA-256 기존 값과 동일 |
| 기존 회귀 | #138 47/47, #139 보충 7/7 PASS |
| 새 선언 graph | 806 triples / 22 endpoint 설명 / 33 선언 참조, RDF parser·SHACL·직렬화 shapes 재검증·N-Quads round-trip PASS |
| 신규 회귀 | 36/36 PASS: 정상 2개, 부정 34개. SHACL 정상 1개/부정 29개, 원본 코드 대조 정상 1개, Dataset scope 부정 2개, 원본 preflight 부정 2개, source byte pin 부정 1개 |
| 원본 대조 | OBJECTIVE 6 / CONCEPT 18 / QUERY 9, 33건 전부 일치; 편집/canonical assertion 추가 0 |

SHACL 부정 변이는 유형 오류·방향 반전·동일 종류의 다른 대상·다른 실제 QUERY 대상·ID 위조·target/endpoint/참조 전체/type 누락·원본/행/snapshot 포인터·파일/행 해시·source head/경로·원래 query 코드 변조·대상과 해시의 동시 위조·중복 자원·다중 target·승인/공개/Evidence 쓰기 승격·canonical ID/기존 편집 predicate/RDF Statement 삽입·알려지지 않은 predicate만 사용하는 자원을 포함한다. 34개 부정 회귀 모두 **예상된 거부를 관찰하여 통과**한 것이다. 잘못된 그래프가 conform했다는 뜻이 아니다.

기존 export SHA-256은 #138 `e2b1d1bbaf74b66b4176a10ee3ec0ec8eff4173836708dd2829aa7a848257e24`, #139 `9c50b73c65cad44e220146fa94196b240fed90c40abc67a0c11e5bdb0ee1eba4`다. 새 선언 graph의 export SHA-256은 `9870368dc7f0515d99749e92592e925068c78680c5051390f192068889f15187`다. 명령·엔진 버전·실행 시각·종료 코드와 validator hash는 각 JSON 기록을 따른다.

운영 공개, canonical/expert 승인, 의미 동일성, 공식 매핑 및 권리 확인은 계속 HOLD다. `rightsStatus=UNKNOWN`, `publishable=false`, `canonicalWrites=0`, `learnerEvidenceWrites=0`을 유지한다. 이 후보는 merge·배포·DB 변경·학습자 Evidence 변경을 수행하지 않는다.
