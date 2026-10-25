# 로그 근거 분석 — 집필 QA 근거

신규 정보보안기사 패키지와 현황 V3의 별도 검토다. ISMS-P/V1·CPPG/V2와 기존17개 모듈의 입력·프로필은 고정 보존한다. 모두 PROPOSED 집필 자료이며 공식 출제/성취 계약이나 사고 판단·운영 DTO가 아니다.

- `review_package.py`, `package-review.json`: 신규3문서·38엔티티/117관계/38권리·7과정/3패키지114개 고유 ID·참조·시각5개/구간2개 산술 검토.
- `package-probes.json`: 임시 복사본의 관계·권리·유형·선언 수·UTC 기대값 오류 거부. 원본 변경0.
- `preserved-isms-review.json`, `preserved-cppg-review.json`: 기존 각3문서/관계 QA의 별도 실행.
- `gates.json`, `full-schema.json`: 기존 필수5개/정식71문서. 신규 과정 패키지를 기존71문서에 합산하지 않음.
- `preservation.json`: 부모 파일·기존 프로필 보존 대조.

실행 예: `python content/validation/evidence/security-log-analysis/review_package.py --root .`

시각 검사는 제공된 표기와 가상 오차의 산술이며 실제 장비 동기화·사건 선후·RFC 전체 파서·통제/학습자 실행 검사가 아니다. 전체573/650회귀·제품/브라우저·실제 공격/로그 수집/사고 대응은 이번 변경에서 NOT_RUN이다. 원격 run/job/runner/steps는 제출 HEAD의 PR 본문에 별도 기록한다.
