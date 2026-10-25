# ISMS-P 과정 집필 패키지 — 검토 근거

새 단원은 `content/drafts/isms-p-auditor/control-evidence/`에 있다. 기존 정보처리기사17모듈 엔진과 별도의 PROPOSED 편집 포맷이며 runtime DTO·공식 출제범위·성취 계약이 아니다.

- `review_package.py`: 새 package/practice/7과정 현황의 정식3문서 구조·38엔티티/120관계·권리/참조·파일·7과정 소유 대조. 실행 예: `python content/validation/evidence/isms-p-control-evidence/review_package.py --root .`
- `package-review.json`: 위 읽기 전용 검토의 실제 결과와 입력 SHA.
- `package-probes.json`: 임시 복사본의 관계 단절·권리 승격·SW 과정 유형/선언 수 변경4종을 거부한 결과. 실제 통제나 학습자 시험이 아니다.
- `gates.json`, `full-schema.json`: 보존한 기존17모듈의 필수5개·정식71문서 결과. 새 단원을 이71개에 포함하지 않는다.
- `preservation.json`: 변경 밖 부모 Git blob·기존 원고/검사 코드/권리/온톨로지의 보존 대조.

새 단원은 집필한 가상 자료와 답안 예시다. 실제 심사·계정/운영 시험·면담·학습자 제출·권리·전문가·공식 매핑·공개 승인은 수행하지 않았다. 전체573/650회귀·제품/브라우저는 이번 변경에서 NOT_RUN이다. 원격 결과는 제출 HEAD의 PR 본문에서 별도 기록한다.
