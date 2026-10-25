# 파일 권한 판독 — 집필 QA 근거

신규 정보보안산업기사 패키지와 현황 V4의 별도 검토다. 기존 ISMS-P/V1·CPPG/V2·정보보안기사/V3의 입력·프로필은 보존한다. 모두 PROPOSED 집필 자료이며 운영 권한 판정·공식 출제/성취 계약이 아니다.

- `review_package.py`, `package-review.json`: 새3문서·38엔티티/122관계/38권리·7과정/4패키지152개 고유 ID·참조·6픽스처/12개 기본 비트 기대값과 본문/해설 표의 대조.
- `package-probes.json`: 임시 복사본의 관계·권리·과정 유형·문항 수·읽기 기대값 오류 거부. 원본 변경0.
- `preserved-isms-review.json`, `preserved-cppg-review.json`, `preserved-log-review.json`: 기존 각3문서/관계 QA의 별도 실행.
- `gates.json`, `full-schema.json`: 기존 필수5개/정식71문서. 새 과정 패키지는 기존71문서에 합산하지 않음.
- `preservation.json`: 부모 파일·기존 프로필 보존 대조.

실행 예: `python content/validation/evidence/file-access-basics/review_package.py --root .`

기본 비트 계산은 명시한 가상 입력에 대한 산술이며 실제 파일 열기/쓰기·사용자 전환·chmod/ACL 변경·OS 판정·파일시스템 적합성 시험이 아니다. 전체573/650회귀·제품/브라우저·운영/학습자 시험은 이번 변경에서 NOT_RUN이다. 원격 run/job/runner/steps는 제출 HEAD의 PR 본문에 별도 기록한다.
