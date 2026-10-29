# C02 표준 검증 후보

2026-10-28 · PR #142의 C02 편집 패키지를 대상으로 한 독립 입력 프로파일입니다. 기존 PR #138의 RDF/SHACL 편집 모델·어휘·기본 shape를 대조해 C02 전용 관계 계약과 원본 식별자 표현을 보강했습니다. C02 한 패키지만 읽으며 DB, 운영 projection, canonical 저장소, 학습자 기록은 사용하지 않습니다.

## 계약 대조와 보존

C02는 `Concept`, `Objective`, `Block`, `Question`, `Explanation`, `Practice`를 사용하며 저장 관계는 `usesConcept`, `targetsObjective`, `hasExplanation`입니다. 53개 엔티티와 95개 PROPOSED 관계에서 기존 source/target 방향을 유지합니다. concept/목표 역방향 경로는 생성하지 않습니다.

#138의 일반 모델에서 C02 전용으로 보완한 부분:

- 13개 explanation 가운데 Q1–Q11은 기존 질문→해설 관계를 유지합니다. `EX1-EXPLANATION`, `EX2-EXPLANATION`은 실습 해설이므로 질문의 `hasExplanation` 대상이라고 거짓 연결하지 않습니다.
- Q1–Q11/EX1/EX2 해설 ID는 `Q1-EXPLANATION` 등 로컬 원본 문자열입니다. 이 값은 절대 IRI가 아니므로 RDF 노드는 `urn:securitylearning:editorial-id:<원본 ID>`로 투영하고 `e:id` literal에는 원본 ID를 그대로 둡니다. 이 가역 투영 식별자는 canonical ID가 아닙니다.
- 나머지 `editorial:` 안정 ID는 RDF IRI를 그대로 유지합니다. 관계 assertion은 패키지 경로와 JSON Pointer로부터 별도 export 기록으로 만듭니다.
- Shapes에는 C02의 source domain/range, 허용 관계, ID 보존, provenance, 중복, Q→Concept/Objective/Explanation 경로, 권리·승인·공개 보류를 적용했습니다. 의미 동일성·공식 매핑·전문가 승인·권리 허가 상태는 바꾸지 않습니다.

## provenance 해시 정정

PR #142의 `learning-package.json`은 `lesson.ko.md`와 `answers.ko.md` SHA-256을 고정 원고 바이트와 다르게 기록했습니다. PR #110의 고정 HEAD `4265c5d…`에서 취득한 원본 바이트를 SHA-256으로 계산해 이 후보의 **패키지 provenance 필드만** 정정했습니다. 수치가 바뀐 원고, 기존 ID, 문항/해설 내용, 권리 레코드, 기존 `validation.json`은 수정하지 않았습니다. 기존 기록은 당시 실행 결과로 그대로 남고 새 엔진 결과는 `execution/20261028/validation.json`에 분리했습니다.

## 실행 결과

- Draft 2020-12 schema engine: `jsonschema 4.25.1`; schema와 53/95 패키지 PASS.
- RDFLib `7.1.4`: 53 entity/95 relation/95 reified assertion N-Quads 파싱과 단일 named graph 검증 PASS.
- pySHACL `0.30.1`: 기존 모델 기반 784-triple C02 shape에 대한 SHACL Core/SPARQL 검증 PASS, 위반 0.
- 기존 C02 회귀 8/8 PASS, 새 부정·양성 회귀 14/14 PASS. 새 회귀에는 중복 ID/관계, dangling reference, 반대 방향, unsupported predicate, 권리/공식 매핑 승격, provenance hash 불일치, legacy ID 매핑이 있습니다.
- 현재 scoped 결과는 형식·구조·출처 바이트 정합성에 한정됩니다. 공식 근거 확인, 의미 동일성, 외부 전문가 승인, 권리 허가와 공개 적격성은 판정하지 않습니다.

재현 명령:

```bash
python3 scripts/validate_c02_learning_package.py
python3 scripts/validate_c02_standards.py --output /tmp/c02-standards-run
python3 -m unittest discover -s tests -p 'test_c02_learning_package.py' -v
python3 -m unittest discover -s tests -p 'test_c02_standards.py' -v
```

출력은 새 디렉터리에 기록하며 repository source를 덮어쓰지 않습니다. 실행 환경/각 입력 해시/실행 종료 코드와 N-Quads·SHACL 보고서는 실행 기록에 있습니다. 운영 반영·병합·공개는 하지 않습니다.

## 제출 후 원격 관찰

2026-10-28 KST PR #143의 새 workflow와 기존 workflow를 확인했습니다. 네 workflow의 8개 job은 서비스 상태가 FAILURE였지만 모두 `runner_id=0`, `steps=[]`로 반환되어 checkout·설치·검증 실행은 `NOT_RUN`입니다. 실행 시작이 막힌 원인은 이 관찰만으로 확정하지 않습니다. 로컬 PASS를 원격 PASS로 간주하지 않으며 상세는 `execution/20261028/remote-observation.json`에 기록했습니다.
