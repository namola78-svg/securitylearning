# C02 비파괴 탐색 통합 후보

이 Draft는 PR #137의 색인을 수정하지 않고 PR #143의 고정된 C02 패키지에서 조회용 탐색 경로를 생성한 후보입니다. `index.json`의 C02 내용은 PR #143 HEAD `abb455f4e9b95110908097c18de51c941eb8d1df`에 고정됩니다. 기존 7개 독립 패키지와 26개 목표 경로는 보존되며, 별도 C02 목표 경로 4개를 추가 제안합니다.

**중요:** 이 브랜치는 PR #137 기반이며 PR #143 파일을 포함하지 않습니다. 따라서 실사용 탐색 소비자 또는 검증자가 PR #143의 해당 파일을 함께 준비해야 합니다. 이 오버레이 자체를 런타임에 곧바로 사용하거나 완료된 병합이라고 간주하지 않습니다. C02 로컬 해설 ID는 원본 그대로 보존하며 RDF 표준 검증의 가역 IRI 투영 정책만 참고합니다.

`python scripts/validate_c02_navigation_overlay.py --root <두 입력이 모두 준비된 checkout>`으로 후보를 다시 계산할 수 있습니다. 실제 결합 실행은 별도 검증 증거로 남겨야 합니다. `scoped-validation.json`은 GitHub에서 조회한 두 원본 JSON만 대조한 결과이며 로컬 Python 실행, 전체 저장소 충돌 검사, 결합 RDF/SHACL, 모든 출처 해시 및 GitHub Actions 실행을 증명하지 않습니다.

원본 관계 `usesConcept` 및 `targetsObjective`는 학습 자산에서 개념·목표로 향합니다. Concept → 학습 자산 탐색은 들어오는 관계 조회이고 역방향 저장 관계가 아닙니다. `hasExplanation`은 질문에만 적용합니다. 실습 해설을 질문 해설로 재연결하지 않습니다.

모든 값은 PROPOSED 편집 후보입니다. 공식 출처·권리·의미 검증 및 Canonical Authority 승인, 운영 공개는 HOLD입니다. 비공개 개발에 외부 전문가 승인을 필수로 요구하지 않으며 받은 적 없는 승인을 표시하지 않습니다. 운영 DB/Canonical Authority/learner evidence 변경 0건, 기존 PR/main 병합 0건.
