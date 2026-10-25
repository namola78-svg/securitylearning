# CPPG 목적·항목·보유기간 — 검토 근거

신규 `content/drafts/cppg/purpose-retention/` 패키지와 현황 V2의 별도 QA다. 기존 ISMS-P/V1 입력과 프로필은 보존한다. 두 포맷 모두 PROPOSED 편집 자료이며 runtime DTO·법률 적용·공식 출제범위/성취 계약이 아니다.

- `review_package.py`, `package-review.json`: 새3문서·38엔티티/106관계·권리·참조·7과정/2패키지 소유·법령 판/참고 시험일 대조.
- `package-probes.json`: 임시 복사본의 관계·권리·유형·선언 수·법령 판 오류 거부 결과.
- `preserved-isms-review.json`: 원래 ISMS-P/V1 프로필의 별도 실행 결과.
- `gates.json`, `full-schema.json`: 보존한17모듈의 기존 필수5개/정식71문서 결과. CPPG/ISMS-P 새 단원을 이71개에 넣지 않는다.
- `preservation.json`: 기존 부모 파일/권리/프로필 보존 대조.

실행 예: `python content/validation/evidence/cppg-purpose-retention/review_package.py --root .`

전체573/650회귀·제품/브라우저·실제 개인정보 수집/보유/파기·학습자 시험은 이번 변경에서 NOT_RUN이다. 법적 적용·공식 매핑·권리·사람 전문가·공개는 HOLD다. 원격 run/job/runner/steps는 제출 HEAD의 PR 본문에서 별도 기록한다.
