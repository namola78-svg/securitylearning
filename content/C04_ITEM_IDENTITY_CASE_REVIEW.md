# C04 항목 식별·위치 추적 사례 검토

2026-10-25 KST · #102 위의 별도 Draft · 전문가·권리·정식 온톨로지/매핑·공개 HOLD

[새 원고](drafts/info-process-engineer/c04/item-identity-case.ko.md)는 값 K가 같은 두 접수표를 서로 다른 식별표로 구분하고, 리스트 앞쪽 삽입 후 이전 위치를 재사용하면 다른 항목을 제거할 수 있음을 설명한다. 스택4행·큐5행·리스트6행, 별도 분기1개, 자율 확인6개와 답안·대표 오답을 작성했다. 15행은 독자가 종이에 검토할 기대 추적이며 새 실행 관찰이 아니다.

## 기반과 중복 확인

고정 부모는 #102 `c160ba2f1987077337f0168286ece0ed147f02e3`, tree `8d70d69e089079f1b454ebc3c0af29376d42d340`이다. 필요한 로컬557파일을 원격 Git blob과 대조해 모두 일치한 상태에서 시작했다. main이나 기존 Draft는 변경하지 않는다.

현재 통합 교재 `SecurityLearning-Integrated-Handbook-24-Lessons-20261024.html`의 version38, modified_at `2026-10-25T06:14:40.610182Z`를 조회했다. 첫18행과 `structure-workflow-lab` 위치2971행부터3070행을 읽어 기존 용량2 비교·60단계 기록·6문항/풀이가 있음을 확인했다. 이 확인은 전체 HTML 바이트 취득/해시·전체 본문/컬렉션 동기화가 아니다. 기존 자료의 수치나 실행을 이번 작업으로 전용하지 않았다.

새 원고는 값의 일치와 항목의 식별, 위치 변화와 선택 의도에 집중한다. 교재의 전체20단계 작업표·6문항을 다시 복사하거나 신규 source snapshot 엔티티인 것처럼 포장하지 않는다. 저장소 C04의 기존 계약은 스택/리스트 용량 제한 없음·큐 용량2이고, 통합 교재의 별도 모델은 세 구조 모두 용량2이므로 서로 같은 모델로 표시하지 않는다.

NIST [DADS data structure](https://xlinux.nist.gov/dads/HTML/dataStructure.html)의 Definition/Note를 2026-10-25 재확인했다. 자료의 조직과 연관 연산이라는 한정된 참고다. 식별표·반환 형태·용량·위치 경계·성공/거절 정책은 독자 교육 계약이며 NIST 원문 규약이나 공식 기출 기준이 아니다. 원문 문장·표·예제는 복제하지 않았다.

## 보존과 연결

기존 C04 LO1–LO3·7본문 정의·4문항·2카드·1실습·14점, 출처 snapshot/reconciliation·기술 출처·코드/trace/실행기/receipt는 보존한다. lesson에는 보충 링크만 뒤에 덧붙인다. module revision과 practice.moduleRevision만 draft-4로 맞추며 기존 practice 내용·ID·정답·루브릭은 바꾸지 않는다.

`module.files.itemIdentityCase`와 `module.itemIdentityCase`로 LO1–LO3·conceptBinding·programme·mappingReferences를 연결한다. 새 메타데이터는 편집 제안이고 canonical ID·runtime DTO·검증된 성취 관계가 아니다. 신규 sourceEntityId나 기존 snapshot 선언을 만들지 않는다. 자율 확인6개는 문항은행·모듈 실습·배점에 합산하지 않는다.

기존 C04 정의 draft-1·canonicalConceptId=null, M04(2026 필기 PDF2–3쪽)·M19(2027–2029 필기 PDF7쪽)의 PROPOSED/UNRESOLVED를 유지한다. 고정 PR31 commit `014315756832f43234e0d24351c703edc502cb4a`의 개념 `/conceptCandidates/3`을 승계한다. M19를 C05–C07로 확장하지 않는다. 공식 PDF를 새로 취득·판독하지 않았다.

새 원고1파일에 `ITEM-IDENTITY-CASE` UNKNOWN/HOLD 자산1개를 추가한다. 전체 자산844→845이며 기존17모듈·619정의·603정의 관계·748핵심 자산 역할·69출처 관계·93출처 행(로컬86/미캡처7)·202안내 원형은 그대로다. 166문항·100카드·34실습·71목표와 별도 공유1실습/11자산을 보존한다. 색인 C04의 revision·관련3blob·자산 수와 전체 자산 수를 갱신한다. 기존 색인의 과거 출처 캡처·freshness 시점은 보존하며 현재 전체 교재와 일치한다고 갱신하지 않는다.

## 이번 검증의 의미

검증기·schema·ontology catalog·dependency lock·workflow 변경은 없다. 기존 테스트7파일의 현재 자산 수 기대값만 844→845 한 곳씩 맞춘다. 신규 회귀 테스트는 집필하지 않는다. 기존573개와 필수5개·정식 Draft202012 엔진의 기존71문서를 현재 입력으로 실행하고, 원시 결과와 완료 로그는 [근거 안내](validation/evidence/c04-item-identity-case/README.md)에 둔다.

정적 보존 대조는 기존 module 필드·권리 레코드 접두부·practice 본문·lesson 바이트 접두부와 변경 밖 파일의 Git blob을 확인한다. 자산·목표·파일 링크 검사는 새 원고의 연결을 확인하는 범위다. 사람에 의한 교육 정확성·효과·저작권·정식 매핑 승인이 아니다. 원고의 세 추적표와 분기는 계약에 따른 수작업 대조를 수행하며 실행 테스트 수에 합산하지 않는다.

현재 입력의 기존 회귀 **573/573 PASS, skip0**을 확인했다. 네 묶음144/143/143/143개가 각 exit0으로 완료됐고 소요는132.159/128.747/112.151/116.833초다. 선택·완료 ID와 개별 PASS 로그·종료 요약을 대조했다. 필수5개·정식71문서 PASS이며 새 자산을 포함한845개를 검사한다. 입력 안정성은237콘텐츠/14검증 기준/211관측 파일에서 변경·누락·해시 불일치0이다. 이전 #102의573개 결과를 현재 입력의 실행으로 재사용하지 않았다.

원천 목표 차이9건·C14/C15 과거 실행 표기2건·미캡처7행은 계속 HOLD다. #98의 별도 출처 재사용 검토 핀은 변경하거나 가져오지 않는다. 사람 판단0·rights UNKNOWN·publishable=false를 유지한다.

실제 접수·학습 예제/제품/브라우저 실행·앱/API/운영 DB·canonical/학습 evidence 쓰기·승인·main/선행 Draft 병합·배포·CI 재실행·runner/결제/필수 검사 설정 변경은 없다. 원격 상태는 새 HEAD의 run/job/runner/steps를 별도로 확인하며 로컬 검사를 원격 실행으로 표시하지 않는다.
