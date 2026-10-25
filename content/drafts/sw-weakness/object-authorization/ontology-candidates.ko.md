# TA07 편집 관계 후보 검토표

[편집 그래프](learning-package.json) · [원형·ID·값 해시](source-scope.json) · [본문](lesson.ko.md)

모든 관계는 PROPOSED이며 canonicalRelationId=null·officialMapping=false다. 검토자/의미 판정=null이다. 패키지의 PROPOSED는 편집 연결 상태이며 원형의 NOT_REVIEWED를 승인으로 바꾸지 않는다. 관계의 존재·참조·방향 검사는 관계 의미의 전문가 판정과 다르다.

| 기존 편집 개념 | 정의(교재 v47 재사용) | 이번 연결 범위 | 구분할 경계 |
| --- | --- | --- | --- |
| 소프트웨어 보안 설계 / C14 | 자산·보안 요구·위험에 대응하는 구성과 데이터 흐름의 보호 방식을 결정하는 활동. | TA07-O1/O2/O3, 본문·기존 3문항/해설·실습의 맥락 | 보안 설계 전체와 이 작은 객체 인가 사례는 동등하지 않음. C14의 CAP 과거 실행을 TA07 실행으로 전용하지 않음 |
| 대상별 인가 / S-OBJECT-AUTHORIZATION | 신뢰된 주체가 특정 대상에 특정 행위를 할 수 있는지 현재 조건으로 판단하는 과정. | TA07-O1/O2, G1~G4, 철회·소유권 중첩 보충 문항·카드·실습 | 인증·요청 ID 형식·클라이언트 주장과 구분. 현재 소유자 OR 현재 검토자라는 가상 read 규칙 |
| 검증 근거의 범위 / S-EVIDENCE-SCOPE | 실행·관찰·계획의 상태와 적용 환경을 구분해 확인한 주장과 미검증 주장을 나누는 개념. | TA07-O3, 기존 Q3/해설, 보충 문항·카드·실습 | 코드 소견·원본 NOT_RUN·새 메모리 모델 관찰·실제 취약점 재현·동시성 보장을 분리 |

세 개념의 ID와 정의는 source-scope.json의 selectedValuePins로 원본 포인터·값 해시와 대조한다. 새 공식 개념이나 canonical ID를 만들지 않는다.

contains는 패키지 편집 구성, targetsObjective는 편집 학습목표 연결, usesConcept는 이 자료에서 개념을 쓰는 맥락, usesEvidence는 가상 사례 참조, hasExplanation은 문항/해설 연결이다. citesPrimarySource는 고정 내부 편집 원천의 인용이며 공식 시험 기준 인용을 뜻하지 않는다. 어느 관계도 sameAs·정식 상하위·선수·시험 동등성·성취를 주장하지 않는다.

목표별로 본문·문항·해설·카드·실습이 연결된다. G1~G4 엔티티는 원본 기대 사례를 가리키므로 SYNTHETIC_NOT_OBSERVED로 유지한다. 새 실행 receipt는 그 사례를 별도 모델에 적용한 관찰이며 원본 엔티티의 실행 상태를 소급 변경하지 않는다.

TD07은 별도 입력 계약과 실제 파일 안전성 판정의 차이를 설명하는 후속 원고다. TA07의 대상별 인가와 TD07의 입력 검증을 동등 개념으로 연결하거나 공식 선수 관계를 부여하지 않는다.

공식 매핑·전문가·권리 확인·운영 공개 HOLD, 권리 UNKNOWN·publishable=false. SHACL/RDF 및 운영 ontology 쓰기는 수행하지 않는다.
