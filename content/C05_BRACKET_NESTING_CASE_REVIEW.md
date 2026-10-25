# C05 괄호 중첩 보충 사례 검토

2026-10-25 KST · #103 위의 별도 Draft · 전문가·권리·정식 온톨로지/매핑·공개 HOLD

[새 원고](drafts/info-process-engineer/c05/bracket-nesting-case.ko.md)는 가장 최근에 열린 괄호부터 닫아야 하는 중첩을 LIFO로 설명한다. 정상·종류 불일치·예기치 않은 닫는 괄호·닫힘 누락의 네 단계표15행, 빈 입력/허용 외 기호의 경계 사례2개, 빈 기록지, 자율 확인6개·해설·대표 오답을 작성했다. 15행은 기호13행과 입력 끝 검사2행으로, 집필한 기대 추적이며 새 실행 관찰이 아니다.

## 기반과 자료 확인

부모 #103 HEAD `64f909f440fe2659f18ad149f9bd56e058c648e5`, tree `1fbebff92f1d048288b16e0193855387843a4191`의 별도 Draft다. 필요한 로컬575파일을 고정 원격 Git blob과 대조해 전부 일치한 상태에서 시작했다.

현재 통합 교재 `SecurityLearning-Integrated-Handbook-24-Lessons-20261024.html` version40, modified_at `2026-10-25T06:39:28.943768Z`에서 ‘괄호’의 문자 검색 결과와 `structure-workflow-lab` 위치를 확인하고2976행의 관련 비교 원고를 읽었다. 검색에서 보인 괄호 언급은 SQL COUNT 설명이며, 구조 보충은 용량2·상태/반환·None·위치 거절 등을 다룬다. 이 좁은 확인을 전체 원고의 의미 중복 검사나 전체 컬렉션 동기화라고 주장하지 않는다. 기존60단계·6풀이를 복사하거나 실행 결과를 재사용하지 않았다.

NIST [DADS stack](https://xlinux.nist.gov/dads/HTML/stack.html)의 Definition·top/pop 관련 설명을 2026-10-25 확인했다. LIFO·top·조회와 제거를 구분하는 기술 사실만 참고한다. 괄호 검토 절차·기호/위치 표·오류 이름·중단 정책·질문·해설은 독자 설명이다. NIST의 괄호 알고리즘 예제나 공식 기출문항을 확인·복제했다고 쓰지 않는다.

## 계약과 학습 범위

허용 입력은 여섯 괄호 기호와 빈 문자열이다. 다른 기호·공백은 INVALID_TOKEN이며, 첫 오류에서 중단한다. 여는 항목과 입력 위치를 push하고, 닫는 기호가 top과 짝인 경우에만 pop한다. 빈 스택의 닫는 기호는 UNEXPECTED_CLOSE, 종류 불일치는 TYPE_MISMATCH로 상태를 보존한다. 오류 없이 끝까지 읽은 뒤 스택이 빈 경우만 MATCHED이며, 남으면 UNCLOSED_OPEN이다.

top 읽기와 pop 제거, 스택의 빈 상태와 전체 검토의 성공, 실제 입력과 수정 제안을 구분한다. 기존 TeachingStack의 EMPTY 코드와 이번 괄호 절차의 결과 이름도 구분한다. 소스 코드의 문자열/주석/이스케이프/토큰화·HTML·오류 복구·구현·복잡도·성능을 다루지 않는다. 새 코드나 실제 예제 실행은 없다.

## 원고·권리·온톨로지 보존

기존 C05의4목표·8본문 정의·7문항·4카드·2실습·30점, 정답·루브릭·코드/trace/receipt·snapshot/reconciliation·출처를 보존한다. lesson에는 보충 링크만 뒤에 붙이고 module/practice 개정 표지만 draft-4로 맞춘다. LO1–LO3는 새 설명에 연결하며 LO4 취소/None은 기존 자료를 따른다. 자율 확인6개를 문항은행·실습·점수에 더하지 않는다.

`module.files.bracketNestingCase`, `module.bracketNestingCase`와 새 `BRACKET-NESTING-CASE` 자산으로 파일·목표·개념·자격·매핑을 연결한다. 새 객체는 편집 제안이며 source.snapshot의 새 엔티티나 canonical ID·runtime DTO·성취 관계가 아니다. 원고1개에 UNKNOWN/HOLD 권리 레코드1개를 추가해 전체845→846자산이다.

기존 C05 정의 draft-1·canonicalConceptId=null·정보처리기사·M05(2026 필기 PDF2쪽)의 PROPOSED/UNRESOLVED를 보존한다. 고정 PR31 commit `014315756832f43234e0d24351c703edc502cb4a`의 개념 `/conceptCandidates/4`를 승계한다. 2027–2029판 직접 연결이나 C04 M19의 하위 확장을 만들지 않는다. 공식 PDF를 새로 취득·판독하지 않았다.

색인 C05의 개정·관련3blob·자산 수와 전체 자산 수만 현재 원고에 맞추고 보충 이력1행을 덧붙인다. 다른16모듈 행과 기존 C04 보충·색인 이력, 과거 교재 capture/freshness 상태를 보존한다. 최신 교재 전체와 일치한다고 갱신하지 않는다.

## 검증과 판정 경계

검증기·schema/catalog·dependency lock·workflow 변경은 없다. 기존 테스트7파일의 현재 자산 기대값845→846 한 곳씩만 맞추고 신규 회귀 테스트는 집필하지 않는다. 기존573개와 필수5개·정식 Draft202012 엔진의 기존71문서를 현재 입력으로 실행한다. 완료 ID·종료 후 저장 로그·원시 결과는 [근거 안내](validation/evidence/c05-bracket-nesting-case/README.md)에 둔다.

정적 보존 대조는 기존 module 필드/권리 레코드·practice 본문·lesson 바이트 접두부·변경 밖 Git blob과 새 문서의 로컬 링크를 확인한다. 네 추적표는 계약에 따라 수작업으로 대조한다. 이 대조는 자동 실행·실제 학습자 답안·사람 전문가 검토가 아니다. 기존 부모의 회귀 결과를 현재 입력의 실행으로 전용하지 않는다.

현재 입력의 기존 회귀 **573/573 PASS, skip0**을 확인했다. 네 묶음144/143/143/143개가 각 exit0으로 완료됐고 소요는133.254/129.556/110.320/116.604초다. 선택·완료 ID와 개별 PASS 로그·종료 요약을 대조했다. 필수5개·정식71문서 PASS이며846자산을 검사한다. 입력 안정성은239콘텐츠/14검증 기준/212관측 파일에서 변경·누락·해시 불일치0이다. 새 문서의 로컬 링크9개와 기존 로컬563파일의 Git blob 보존도 확인했다.

기존17모듈·166문항·100카드·34실습·71목표·619정의·603정의 관계·748핵심 자산 역할·69출처 관계·93출처 행(로컬86/미캡처7)·202안내 원형과 별도 공유1실습/11자산은 유지한다. 목표 차이9건·C14/C15 과거 실행 표기2건·미캡처7행·사람 판정0·#98의 별도 출처 재사용 핀은 기존 상태를 보존한다.

전문가·권리·정식 온톨로지/공식 매핑·공개 HOLD, rights UNKNOWN, publishable=false. 새 예제/제품/브라우저·앱/API/운영 DB·canonical/학습 evidence 쓰기·승인·main/선행 Draft 병합·배포·CI 재실행·runner/결제/필수 검사 설정 변경은 없다. 제출 HEAD의 원격 run/job/runner/steps는 따로 확인하며 로컬 PASS와 구분한다.
