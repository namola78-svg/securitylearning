# 정보처리산업기사 테이블·키 — 현재 검증 근거

이 폴더는 PR #113의 고정 HEAD 위에 추가한 V5 집필 QA다. 기존 V1–V4와 당시 실행 기록은 보존하며 현재 실행 결과는 새 파일에 기록한다.

- `package-review.json`: Draft202012 새3문서, 44엔티티/142관계/44권리, 24답안 기준·4맥락 연결, 출처 포인터/해시, 기존17모듈68파일 읽기 해시, 7과정/5패키지196고유 엔티티, 로컬 링크·본문/답안 대조.
- `package-probes.json`: 임시 복사본에서 관계 단절·권리 승격·과정 유형·문항 수·SQL 기대값·외부 개념 타깃 변조를 거부하는 검사. 원본은 수정하지 않는다.
- `preserved-isms-review.json`, `preserved-cppg-review.json`, `preserved-log-review.json`, `preserved-file-review.json`: 기존 네 패키지의 고정 프로필을 새 변경 위에서 재실행한 결과. 과거 receipt 자체는 바꾸지 않는다.
- `gates.json`, `full-schema.json`, `combined-gates.json`: 기존 필수5개 PASS, 정식71문서 PASS. 새3문서는 별도이며 기존71에 합산하지 않는다. 통합 실행의 입력 안정성은 콘텐츠290파일·검증기14파일·관측214파일을 비교했고 변경/누락/해시 불일치0이다.
- `preservation.json`: 고정 부모 tree의 파일 보존 및 로컬 복원본 대조. 전체 원격 tree 보존 여부는 PR의 최종 tree와 함께 확인한다.
- 새 패키지 `execution.receipt.json`: SQLite3.53.1 / Python3.12.14의 독립 메모리 INSERT8개, 허용2/거절6, 전체 자료 상태 비교. 과거 교재 실행 기록을 재사용하지 않는다.

실행: `python content/validation/evidence/tables-keys-basics/review_package.py --root .`

schema는 PROPOSED 편집 프로필이며 runtime DTO·공식 출제/성취 계약이 아니다. 제품/브라우저·PostgreSQL·운영 DB·실제 장비/계정/인가·동시성·학습자 시험은 NOT_RUN이다. 원격 CI는 제출 HEAD에서 관찰한 실제 실행 여부와 서비스 결론을 분리해 PR에 기록한다.

관계 PROPOSED·전문가/공식 매핑/권리 확인/공개 HOLD·rightsStatus=UNKNOWN·publishable=false.

현재 실제 결과: 신규3문서/44엔티티/142관계/44권리/30로컬 링크 PASS, 네 보존 프로필 PASS, 메모리8사례 PASS, 오류 변형6종 모두 FAIL/exit1로 거부했다. 기존 전체573/650회귀는 이번에 NOT_RUN이며 필수5개와 새6변형으로 그 수를 대체하지 않는다.
