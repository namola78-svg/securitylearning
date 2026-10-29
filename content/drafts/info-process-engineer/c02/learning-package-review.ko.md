# C02 독립 편집 패키지 후보 검토

2026-10-28 KST · `cred:info_process_engineer` · 편집 탐색 후보 · 의미/공식 매핑/권리/canonical/운영 공개 HOLD

## 범위와 보존

기준 입력은 PR #110 HEAD `4265c5da4e536553b02feec81618cec5e65c513a`의 기존 C02 `module.json`, `lesson.ko.md`, `practice.ko.json`, `answers.ko.md` 및 기존 `learning-guide.json`·`learning-guide.source.json`이다. 패키지와 C02용 JSON Schema는 새 파일이다. 기존 모듈·본문·문항·정답·해설·실습·원고 ID·rights record는 변경하지 않는다.

`packageId`는 패키지 경계 ID다. 목표·Concept·본문 블록·문항·실습은 원래의 `sourceEntityId`를 그대로 사용한다. 해설 자산은 모듈의 기존 로컬 자산 ID(`Q1-EXPLANATION`…`Q11-EXPLANATION`, `EX1-EXPLANATION`, `EX2-EXPLANATION`)를 유지하고, 대응하는 질문/실습 원본 ID를 별도 provenance로 기록한다. Concept `C02`는 온톨로지 초안의 후보 ID이며 canonical Concept ID가 아니다. 패키지에는 기존 학습 안내에서 C02 후보와 직접 연결된 두 Concept ID만 담고, 다른 세 편집 Concept은 범위 밖 참조로 원래 provenance에 보존한다.

기존 17개 후보 모듈을 새 원고 17개로 세지 않는다. 이 패키지는 기존 C02 자산을 연결하는 편집 단위 1개이며, 과정 완성 수는 0으로 유지한다. 패키지 내부 수량(53개 노드/95개 관계)은 원고 신규 작성 수나 저장소 전체 자산 수가 아니다.

## 확인한 연결 경로

| 경로 | 기존 근거와 처리 |
| --- | --- |
| Concept → LO | 기존 안내의 4개 `objectiveRoutes`와 primary/supporting Concept ID를 사용한다. 저장된 역방향 관계를 새로 쓰지 않고 각 본문 블록의 `usesConcept`·`targetsObjective`를 공통 매개로 탐색한다. |
| LO → 본문 | LO1/B1·B2·B5·B6, LO2/B2·B5·B6·B8, LO3/B3·B4·B6·B11, LO4/B7–B14의 기존 안내 경로를 보존한다. B1–B6은 전체 파일/legacy locator라는 정밀도 한계를 노드에 표시한다. |
| LO → 문항 | 문항의 기존 `objectiveIds`를 그대로 보존한다. 모든 Q1–Q11은 기존 `conceptCandidateRef: C02`와 연결된다. Q6은 기존 LO 참조를 보존하지만 학습 안내의 `scopeBoundaryQuestionIds`에 남겨 목표 정렬 승인으로 취급하지 않는다. |
| 문항 → 해설 | Q1–Q10은 `answers.ko.md`의 기존 앵커와 기존 로컬 해설 ID를 연결한다. Q11의 `answerRef`는 `answers.ko.md#q11`이나 해당 파일에 앵커가 없다. practice의 기존 `modelAnswer`·`rationale`가 있으므로 패키지 후보는 Q11 해설 자산 ID를 유지하면서 실제 JSON pointer `/questions/10`을 사용한다. 원래의 깨진 locator도 provenance에 그대로 기록한다. |
| LO → 실습 → 해설 | EX1/EX2의 기존 목표·C02 후보 연결을 사용하고 `answers.ko.md#ex1`, `#ex2` 앵커를 확인한다. 실습 해설을 별도 문항 해설 관계로 오기하지 않는다. |
| 복습 카드 | 기존 카드 7개의 ID·locator를 유지한다. 기존 안내에는 카드별 LO 연결이 없어 LO/Concept 관계를 새로 추정하지 않으며 고립 편집 자산으로 표시한다. |

모든 저장 관계는 `PROPOSED`, `canonicalRelationId=null`, `officialMapping=false`다. 탐색 경로는 관계 방향을 뒤집어 저장하거나 목표 달성·역량·학습자 evidence로 해석하지 않는다.

## Provenance·권리·승인 경계

`module.json`의 `conceptBinding`, M02/M17/M28/M34 `mappingReferences`, `officialSourceRecords`, `technicalSources`, `authorityBoundary` 값을 원본 그대로 `sourceProvenance`에 고정했다. 공식 출제기준 연결은 `PROPOSED/UNRESOLVED`; 후보 ID나 locator를 승인으로 승격하지 않았다. 원고에 상속된 Q-net 원문 기록은 새 검증 결과로 재사용하지 않는다. 이 작업에서 공식 PDF를 재취득·재해시·본문 재검증하지 않았다.

53개 패키지 노드는 모두 별도 권리 레코드 `UNKNOWN/HOLD`, 권리자·허가 근거·허용 행위는 미확정이다. `officialMappings=[]`, canonical 쓰기 0, learner-evidence 쓰기 0, runtime 실행 0, `publishable=false`다. 원본의 권리·검증 메타데이터를 변경하거나 새 권리를 부여하지 않았다.

## Projection·검증

관계 술어는 기존 과정 패키지 어휘(`usesConcept`, `targetsObjective`, `hasExplanation`)에 한정했다. RDF 파싱/투영과 실행 가능한 C02 SHACL shape를 입력에서 확인하지 못했으므로 RDF/SHACL 실행은 `NOT_RUN`이다. JSON Schema 파일은 Draft 2020-12 dialect를 선언하며 C02별 programme ID와 원래 로컬 해설 ID를 지원한다. 현재 실행 환경에는 `jsonschema` 엔진이 없어 JSON Schema 엔진 검증은 `NOT_RUN`; 별도 Python 검사기는 필수 필드·유형·방향·참조·중복·provenance·권리 상태 계약을 직접 확인했다.

로컬 재현:

```bash
python3 scripts/validate_c02_learning_package.py
python3 -m unittest discover -s tests -p 'test_c02_learning_package.py' -v
```

현재 별도 검증 결과와 8개 회귀는 `validation.json`에 기록했다. 위 PASS는 편집 패키지 구조의 범위이며 의미 동일성, 공식 출제기준 승인, 전문가 검토, 권리 허가, 학습 성취 또는 운영 적격성을 뜻하지 않는다.
