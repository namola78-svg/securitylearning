# SJQ04 COUNT 참조 범위 후속 검토

PR #125 고정 HEAD `c8fcd3ff4f49a6caca9be20e24c2b153cd5b2ddf` 기반의 **추가 전용 편집 검토**다. 기존 질문·답·해설·채점 기준·개념·목표·ID·원형 포인터를 수정하지 않는다. A/B 모두 PROPOSED·미적용이며 어느 안도 전문가가 채택했다는 기록이 아니다.

- [질문·정의·목표·판단 근거](handoff.ko.md)
- [두 후보와 전문가 판단 항목](review-candidates.json)
- [원형 값 보존 스냅샷](selected-originals.json)
- [13개 고정 입력](inputs.json)
- [독립 Draft 2020-12 검토 프로필](review.schema.json)
- [확인한 외부 기술 정의](external-source-checks.json)
- [현재 검증 요약](validation-summary.json) · [독립 검사 결과](validation.json)
- [새 회귀 50개](new-regressions.log) · [기존 R09 회귀 13개](preserved-r09-regressions.log) · [필수 5게이트](combined-gates.json)

## 현재 검사와 재현

```bash
python scripts/sjq04_count_scope_review.py
python -m unittest discover -s tests -p 'test_sjq04_count_scope_review.py' -v
```

기존 `content/validation/schema-engine-linux-cp312.lock`의 6개 고정 의존성을 사용한다. 외부 schema retrieval은 차단한다. schema 엔진 미확보는 PASS로 바꾸지 않는다. 검토 JSON 프로필은 canonical 온톨로지·runtime DTO schema와 별개다.

이번 추가 트리에서 새 회귀 **50/50**, 기존 R09 회귀 **13/13**, 독립 프로필 **2문서**, 기존 통합 편집 필수 **5게이트·정식 71문서**가 통과했다. 전체 Python 회귀 묶음은 중간에 중단했으므로 완료 PASS로 주장하지 않는다. 이 수를 전체 저장소·제품·원격 CI 검사 수로 합산하지 않는다.

기존 22개 ID/33개 선언 질문 참조를 보존하고 SJQ04의 3개 개념·1개 목표·1개 조회를 대조한다. 질문/정의/답·채점 변조, 존재하지 않는 대상·잘못된 종류, 원래 참조 누락, 가짜 승인·공식 매핑·권리·공개 승격, 원본 수정 적용, 의미 계층 추론을 거부한다. 질문은 정답 승인·오답으로 판정하지 않는다.

표시 자료의 현재 메모리 SQLite 재구성 SELECT 6개와 추가 합성 진단 시나리오 5개를 구별한다. 과거 실행 영수증을 현재 결과로 복사하지 않는다. 원본 표 준비 후 query_only와 읽기 전용 authorizer로 실행하며 운영/영속 DB를 사용하지 않는다.

## 원형과 의존성 보존

원본 [JOIN 재사용](../../reused/handbook-v47/sql-join/README.ko.md)과 [개념 경계 검토](../industrial-three-reading-concepts-20261025/README.ko.md)의 파일·핀을 변경하지 않는다. R09의 DISTINCTION_REQUIRED와 SJQ04→S-DB-ROWCOUNT 포인터를 보존한다. 별도 #129 통합 후보는 기존 R09를 재사용하며 이번 A/B 채택의 증거가 아니다. 원본 #125와 #129 refs를 변경하지 않는다.

원래 sourceUnitId 차이 6건, 원본 fixture 바이트 미확보, 표시 SQL과 원문 선언 SHA 일치 0/6을 유지한다. sourceUnitId/reviewContentBlockIds/definitionEvidenceIds까지 포함한 저장소 전체 참조 폐쇄는 검증하지 않았다. 실서비스·브라우저·운영 DB·PostgreSQL·RDF/SHACL·학습자 성취는 이번 검사 범위가 아니다.

**후보 PROPOSED · semanticEquivalenceApproved=false · canonicalRelationId=null · reviewer/decision=null · officialMappings=[] · 전문가/공식 매핑/권리 승인/공개 HOLD · rightsStatus=UNKNOWN · publishable=false.** 새 전용 개념·목표의 `proposal:*` 키는 임시 검토 키다. 원본 conceptIds/목표/배점에 적용하거나 정규 개념 수·학습 문항 수로 합산하지 않는다. canonical/학습 evidence 쓰기0.
