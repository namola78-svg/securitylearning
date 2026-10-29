# 격리 편집 RDF Projection / SHACL V1

상태: **검토 후보 · canonical·전문가·공식 매핑·권리·운영 공개 HOLD**.

PR #137의 `7d5f522302b7dd0f3a9e172cd0cc76d70c11f373`에서 원형 파일을 수정하지 않고 추가한 독립 검증 프로파일이다. PostgreSQL·canonical DTO·제품 응답·학습자 Evidence에 연결하지 않는다. 구조 검증 성공은 의미·권리·공식 범위 승인이나 과정 완성을 뜻하지 않는다.

[프로파일 계약](contract.json) · [고정 입력](inputs.json) · [실행 가능한 shapes](shapes.ttl) · [검증기](../../scripts/editorial_rdf.py) · [회귀](../../tests/test_editorial_rdf.py) · [실행 근거](validation.json)

2026-10-28 KST 최종 로컬 판정: **PASS_SCOPED**. RDFLib 7.1.4·pySHACL 0.30.1로 14,246 triples 파싱·SHACL PASS, 신규 47회귀 PASS(양성2/부정45), 별도 기존 JSON 71문서·232회귀 PASS, 각 종료 코드 0. 원래 1,262파일의 byte·mode를 보존했다. [실행 근거 묶음](execution-evidence.zip)에는 전체 N-Quads, 35개 RDF 입력별 report, 47회귀 로그, 기존 JSON 실행 기록, 버전·입력 해시·종료 코드가 있다. [회귀 로그](regressions.txt) · [SHACL report](shacl-report.ttl). 원격 CI는 제출 후 관찰과 구분하며, 로컬 PASS를 원격 PASS로 읽지 않는다.

## 검토한 기존 계약과 범위

- [SKOS_PROJECTION_SPEC](../../SKOS_PROJECTION_SPEC.md): 편집 export를 별도 named graph로 격리하고, projection을 권위 원본으로 취급하지 않는다.
- [RELATION_TYPE_CONTRACT](../../RELATION_TYPE_CONTRACT.md): 방향·유형을 보존하고, 편집 어휘를 canonical 관계로 등록하거나 전용하지 않는다.
- [INTEGRATION_CONTRACT_V1](../INTEGRATION_CONTRACT_V1.md): 운영 DTO와 승인·권리 상태는 서버가 소유한다. 이번 export는 해당 DTO 구현이 아니다.
- [SHACL_VALIDATION_PLAN](../../SHACL_VALIDATION_PLAN.md): 기존 계획은 보존하며 그중 아래에 명시한 편집 부분집합만 실제 구현한다. 전체 계획을 구현했다고 주장하지 않는다.
- [PR #137 의미 경계](../../content/integrations/scheduling-navigation-20261027/semantic-review.ko.md): 원래 문맥 후보의 source/target·kind·JSON Pointer·값 해시를 확인한다.

| 포함 범위 | 원래 편집 엔티티 | 원래 관계 |
| --- | ---: | ---: |
| 독립 패키지 7개 | 250 | 816 |
| CPU 스케줄링 보충 | 38 | 125 |
| 합계 | 288 | 941 |
| 기존 스케줄링 문맥 참조 | 기존 대상 1개 재사용 + 참조 전용 대상 3개 | 4 |

따라서 RDF에는 **291개 학습 엔티티 설명, 945개 편집 관계와 같은 수의 provenance assertion**이 있다. assertion·scheme·export 메타데이터 자원은 신규 학습 엔티티가 아니다. PR #137의 전체 탐색 범위 384 ID와 이번 부분집합 291 설명을 같은 수로 보고하지 않는다. SELECT·프로세스·JOIN 전체 그래프와 나머지 모듈은 export하지 않는다. 그중 문맥 대상의 원본 값만 고정 입력에서 읽는다.

## ID·RDF 매핑

namespace는 `urn:securitylearning:editorial-rdf:v1:`이며 canonical namespace가 아니다. N-Quads에는 source HEAD가 포함된 **단일 named graph**만 허용하고 default graph는 비운다. `--data` 검증도 다른 graph의 triple을 무시하거나 자동 union하지 않고 실패시킨다.

| 원본 kind | RDF 유형 |
| --- | --- |
| concept | `e:Entity`, `e:Concept`, `skos:Concept` |
| objective | `e:Entity`, `e:Objective` |
| question | `e:Entity`, `e:Question` |
| explanation | `e:Entity`, `e:Explanation` |
| lesson / block / practice / flashcard | 각각 별도 `e:` 유형 + `e:Entity` |
| scenario-evidence / reference | 각각 `e:ScenarioEvidence` / `e:Reference` + `e:Entity` |

원래 `editorial:…` ID 문자열 자체를 IRI와 `e:id` 값에 그대로 쓴다. `seven-track`·`seven-domain` ID도 보존하고 **접두사에서 노드 종류를 추론하지 않는다**. `kind`와 RDF 유형은 별도로 일치시킨다. 한국어 표시 메타데이터에 `skos:prefLabel @ko`를 사용한다. `skos:Concept`만으로 canonical 승인이 발생하지 않는다.

각 자원에 원본 파일 경로·JSON Pointer·정규화 JSON 값의 SHA-256을 기록한다. 파일 전체의 byte SHA-256·Git blob SHA·mode는 입력 manifest에 별도로 있다. 원래 내부 관계에는 relation ID가 없으므로 원본 `path#pointer`의 SHA-256으로 **export assertion ID**를 만든다. 원래 학습 ID나 canonicalRelationId를 새로 만들지 않는다. 관계를 `rdf:Statement`로 재화하고 원래 방향의 `e:` triple과 1:1 대응시킨다.

본문·문제·정답·정의 원문, learner ID·성취·Evidence는 export하지 않는다. 이것은 metadata-only 편집 부분 프로파일이며, 정의·valid-time·권리 증명 등이 필요한 완전한 canonical SKOS exporter를 대체하지 않는다. 참조 전용 설명은 원본 포인터를 가리키며, 해당 원본의 검토가 승인됐다는 뜻이 아니다.

## 방향·관계 계약

| 편집 술어 | domain → range |
| --- | --- |
| contains | lesson → lesson을 제외한 편집 노드 |
| targetsObjective | block/question/flashcard/practice → objective; TA07·TD07에서만 explanation도 허용 |
| usesConcept | block/question/flashcard/practice → concept; TA07·TD07에서만 objective/explanation도 허용 |
| usesEvidence | block/question/practice → scenario-evidence; TA07·TD07에서는 question/practice만 허용 |
| hasExplanation | question → explanation |
| citesPrimarySource | 일반 패키지 block → reference; TA07·TD07 lesson → reference |
| citesTechnicalSource | block → reference |
| hasProgrammeContextSource | lesson → reference |
| relatedEditorialContext | 원래 고정된 4쌍의 concept → concept/objective |

기존 패키지마다 어휘의 적용 범위가 다르므로 sourcePath에 따른 추가 domain 제약을 적용한다. 기존 JSON 검증기는 수정하거나 약화하지 않는다. 이 표는 편집 export 후보의 검사 계약이며 canonical relation registry 변경이 아니다.

개념에서 문항을 찾을 때 들어오는 `usesConcept`를 질의하고 문항의 나가는 `targetsObjective`·`hasExplanation`을 따른다. 역관계를 저장하지 않는다. 문항은 개념·목표·해설을 가져야 하며 해설은 한 문항으로 연결되어야 한다. primary concept/objective의 필수 연결 누락도 검사한다. 문맥 대상의 참조 전용 설명에는 원래 패키지 전체 연결을 요구하지 않지만, 임의 primary 노드가 참조 전용으로 위장하는 것은 거부한다.

프로세스→스케줄링 읽기 순서는 원래 JSON을 `e:readingOrderJson` 메타데이터로만 보존한다. `prerequisiteOf`·계층·동일성 관계로 바꾸지 않는다. `owl:sameAs`, `owl:equivalentClass`, `skos:exactMatch`, `skos:related`, `skos:broader` 등 허용하지 않은 술어와 canonical 승인 주장은 이 프로파일에서 거부한다. 이는 해당 표준 어휘가 보편적으로 잘못됐다는 뜻이 아니라 **이번 미승인 편집 export에서는 사용할 권한·근거가 없다는 제약**이다. concept→concept 문맥 참조는 유형만으로 역전을 잡을 수 없으므로 원래 4쌍의 source/target도 shapes에 고정한다.

## 검사 계층과 실패 처리

1. JSON 중복 키·중복 엔티티 ID 발생·중복 관계를 RDF 변환 전에 거부한다. 고정 manifest·20개 입력 byte/mode를 확인한다. JSON Schema 엔진이나 기존 JSON 검증 결과를 호출하지 않는다.
2. 원래 ID와 관계로 결정적인 N-Quads를 만들고 두 번 재생성하여 byte 일치를 확인한다. 실제 RDFLib 파싱과 graph isomorphism으로 round trip을 검사한다.
3. Turtle shapes를 RDF 파싱하고 pySHACL의 meta-SHACL 및 SHACL Core/SPARQL을 실행한다. 추론은 `none`, OWL import·SHACL-JS는 비활성이다. domain/range 선언으로 잘못된 유형을 추론해 통과시키지 않는다.
4. source duplicate 발생은 preflight가, 서로 다른 RDF 자원의 같은 `e:id`는 SHACL이 검사한다. RDF는 triple의 집합이므로 동일 IRI의 완전히 같은 중복 triple은 파싱 후 SHACL만으로 복구할 수 없다.
5. 실패는 exit 1, 해당 단계 FAIL, 후속 단계 NOT_RUN으로 기록한다. 적합할 때만 exit 0 / PASS_SCOPED다. 결과에는 엔진·의존성 버전, 실행 명령, 입력·검사기·shapes 해시, 위반 위치·값, 종료 코드가 있다.

`--data`는 지정한 로컬 N-Quads의 구조를 검사한다. 임의 RDF의 sourcePath·해시 주장이 원본 사실과 일치한다는 별도 인증은 아니다. source fidelity는 pinned JSON→export 경로에서 확인한다. 어느 경로도 운영 적격성이나 전문가 승인을 발급하지 않는다.

## 재현

CPython 3.12의 새 가상환경에서 실행한다. 기존 JSON Schema 가상환경과 분리해도 된다. `requirements.lock`은 전체 전이 의존성과 universal wheel 해시를 고정한다.

```bash
python -m venv .venv-rdf
.venv-rdf/bin/python -m pip install --only-binary=:all: --require-hashes -r ontology/editorial-rdf-v1/requirements.lock
.venv-rdf/bin/python scripts/editorial_rdf.py --output /tmp/securitylearning-rdf-new-run
.venv-rdf/bin/python -m unittest discover -s tests -p test_editorial_rdf.py -v
```

Windows에서는 `.venv-rdf\Scripts\python.exe`를 쓰고, `--output`에 저장소 밖의 **새로운** 경로를 지정한다. 실행 기록을 덮어쓰지 않는다. 데이터 검사 예:

```bash
.venv-rdf/bin/python scripts/editorial_rdf.py --data /tmp/securitylearning-rdf-new-run/projection.nq --output /tmp/securitylearning-rdf-recheck
```

부정 입력과 SHACL report를 보존하려면 `SECURITYLEARNING_RDF_TEST_EVIDENCE`에 새 디렉터리를 지정한다. `valid-synthetic.nq`는 별도로 손 구성한 작은 **합성 검사 fixture**이며 실학습 원고·공식 문항이 아니다. 테스트 중 malformed RDF의 실제 CLI 종료 1과 후속 SHACL NOT_RUN도 확인한다.

[별도 CI](../../.github/workflows/editorial-rdf.yml)는 contents:read·고정 action SHA·10분 제한으로 동작한다. 기존 JSON CI와 병렬인 독립 job이며 수동 재실행이나 runner·결제·필수 검사 설정 변경을 요구하지 않는다. 원격 실제 실행 여부는 로컬 PASS와 구분한다.

[초기 원격 관찰](remote-observation.json): 최초 제출 HEAD의 새 workflow는 YAML 명령 표현 오류로 job 생성 없이 실패했다. pip 명령을 literal block으로 수정하고 PyYAML 6.0.3 파싱·권한·action SHA 검사를 통과했다. 기존 6개 run/9개 job도 runner_id=0·steps=[]이므로 실제 검사는 NOT_RUN이다. 후속 HEAD의 실행 여부는 PR 본문의 최신 관찰을 확인한다. 이 CI 설정 수정은 RDF 입력·shapes·검사기 및 실제 로컬 실행 근거를 변경하지 않는다.

## 미구현·승인 경계

전체 SHACL 계획의 credential/version·권리 attestation 만료·canonical 선수 순환·계층 순환·공식 매핑·운영 DTO·learner Evidence 검증은 **NOT_RUN / 본 프로파일 범위 밖**이다. 이 그래프는 canonical 선수·계층 관계 자체를 허용하지 않으므로 해당 순환 검증을 완료했다고 보고하지 않는다. 전체 저장소·제품·브라우저·HTTP·운영 DB도 별도 실제 근거 없이는 NOT_RUN이다.

canonical 승인·전문가 승인·의미 동일성 승인·공식 매핑·권리 승인·운영 공개는 HOLD, `publishable=false`, canonical/learner Evidence 쓰기 0을 유지한다. DB 쓰기·배포·병합을 수행하지 않는다.

표준 근거: [RDF 1.1 Concepts](https://www.w3.org/TR/rdf11-concepts/) · [SHACL Recommendation](https://www.w3.org/TR/shacl/). 표준 구조 적합성과 학습 의미의 타당성은 서로 다른 판정이다.
