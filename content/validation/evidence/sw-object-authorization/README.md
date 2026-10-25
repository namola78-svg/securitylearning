# SW TA07 로컬 검증 근거 — 2026-10-25 KST

[구조/스키마/합성 결과](validation.json) · [회귀 원시 로그](unittest.log) · [실제 합성 관찰](../../../drafts/sw-weakness/object-authorization/execution.receipt.json) · [고정 출처/ID](../../../drafts/sw-weakness/object-authorization/source-scope.json)

- CPython 3.12의 기존 six-dependency wheel hash lock 설치 성공. 기존 lock·원형 schema는 변경하지 않았다. 실제 패키지 버전은 validation.json에 있다.
- 신규 Draft202012 4문서: package/practice/flashcards/현황 V6 PASS. 기존 5패키지 package/practice 10문서와 V5 1문서, 총 기존 11문서 PASS. 외부 schema retrieval은 차단한다.
- 신규 30엔티티/119관계/30 UNKNOWN-HOLD 권리 레코드, 원형10 ID 재사용/새20 ID, 기존5패키지196 ID와 중복0. 교재에서 이미 존재하는 TA07의10 ID를 교재 전체의 신규10 자산으로 합산하지 않는다.
- unittest 22/22 PASS·skip0. 승인 승격6종 subTest는22개 테스트 안의 하위 사례이며 별도 테스트 수로 중복 합산하지 않는다. 정상 입력·기존 원형/ID·기대값/NOT_RUN·관계 단절/방향·카드 경로·locator·인가 누락·클라이언트 주장 신뢰·fail-open·거절 시 본문 접근·오래된 배정·허위 실제 재현·외부 schema를 확인한다.
- 고정44개 부모 로컬 파일의 Git blob/SHA-256 일치. 부모 전체 보존은 제출 시 원격 tree의 mode/type/SHA로 별도 비교한다.
- 합성 모델 정적10사례(G1~G4+추가6), 동일 주체/대상 직렬 철회2요청, 소유권 중첩 철회2요청, 인가 생략 대조군4사례를 실제 실행했다. 반복 실행을 서로 다른 사례로 합산하지 않는다.
- 원본 G1~G4/의사코드 실행 NOT_RUN을 보존한다. 새 모델은 독립 교육 모델이며 실제 취약점 재현이 아니다. 실제 인증·HTTP·운영 DB·동시 철회·캐시·TD07 업로드/내용 검사·SHACL/RDF·학습자 시험 NOT_RUN.
- 기존17모듈 통합71문서 검사·기존124개 회귀·전체573/650 콘텐츠 회귀·제품/브라우저는 이번 변경에서 NOT_RUN. 위 기존11문서 schema PASS와 구분한다.
- 공식 매핑·canonical ID·전문가·권리 확인·공개 HOLD. 권리 UNKNOWN·publishable=false.

저장소 루트에서 재현:

```bash
python -m pip install --disable-pip-version-check --only-binary=:all: --require-hashes -r content/validation/schema-engine-linux-cp312.lock
python content/drafts/sw-weakness/object-authorization/verify_lab.py
python scripts/sw_object_authorization_review.py
python -m unittest discover -s tests -p 'test_sw_object_authorization.py' -v
```

QA는 입력·기존 receipt를 읽고 표준 출력으로 현재 결과를 내보낸다. 기존 원형/권리/승인·canonical/학습 evidence를 쓰지 않는다. unittest는 임시 복사본에서 오류 변형을 검사한다. 별도 workflow는 contents:read·CPython3.12·5분·기존 action SHA/lock을 사용한다. 원격 job이 시작됐는지는 제출 HEAD에서 별도로 관찰하며 로컬 결과를 원격 PASS로 표시하지 않는다.
