# C02 8패키지 격리 통합 후보

기준: PR #137 `7d5f522302b7dd0f3a9e172cd0cc76d70c11f373`, PR #143 `abb455f4e9b95110908097c18de51c941eb8d1df`.

기존 색인과 7개 패키지를 수정하지 않고 C02 독립 패키지를 추가한 읽기 전용 통합 색인이다. 기존 7패키지/250엔티티/816관계/26경로는 보존하며 C02 53엔티티/95관계를 별도 계산한다. 신규 C02 목표 경로는 추정 생성하지 않는다.

검증: `python scripts/check_eight_package_c02.py`. 이 신규 통합 검사 결과는 실행 전이므로 NOT_RUN이다. PR #143의 과거 국소 PASS를 이 통합 후보에 대한 재실행 성공으로 전용하지 않는다.

공식 매핑, 권리, 의미 동일성, canonical 승인, 병합 및 운영 공개는 HOLD다. `main` 및 기존 PR 브랜치를 변경하지 않는다.

## 통합 실패 차단 게이트

`python scripts/check_eight_package_c02.py`는 8패키지의 엔티티·관계·권위 경계를 검사한 뒤 `validate_c02_navigation_overlay.py`의 `check(ROOT)`를 필수 실행합니다. C02 Concept 역조회, 학습목표 경로, 질문 해설, locator, 원본 Git blob pin 검사 중 하나라도 실패하면 전체 검사도 실패합니다. 별도 오버레이 검증을 생략한 통합 통과는 인정하지 않습니다.

이 문서는 구현 계약을 설명하며 실행 성공 증거가 아닙니다. Python 실행, JSON Schema, RDF/SHACL 및 원격 CI 결과는 별도로 기록하고, 미실행 시 `NOT_RUN`/병합 `HOLD`를 유지합니다.
