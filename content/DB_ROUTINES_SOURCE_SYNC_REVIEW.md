# C08 저장 프로시저·C16 스칼라 DB 함수 원고 추가 반영

2026-10-25 Asia/Seoul / PR64 위의 별도 Draft / 전문가·권리·정식 온톨로지·공개 HOLD

## 재사용과 추가

main·진행 중 Draft PR·현재 통합 원고를 대조했다. PR57의 C08/C16 후속 개정이며 신규 모듈로 중복 집계하지 않는다. 기존 12문항·8카드·2실습·6목표 및 질문·정답·해설·실습·목표 연결·루브릭을 보존했다. 이전 lesson/answers/review 전체는 앞부분에 남겼으며 이전 시점·문항 수·배점은 해당 집필 단계의 기록이다.

| 후보 | 이번 추가 | 현재 문항/카드/실습/목표 | 편집 총점 |
| --- | --- | --- | --- |
| C08 | 4문항·2카드·1실습·1목표·6설명 블록 | 10 / 6 / 2 / 4 | 38 |
| C16 | 4문항·2카드·1실습·1목표·7설명/SQL 블록 | 10 / 6 / 2 / 4 | 38 |

추가 단답의 2점 루브릭은 독자 편집 제안, 새 실습의 10점 루브릭은 원고 재사용이다. 자동 채점·합격선·학습 evidence 쓰기는 없다. C08은 대입과 증가, 처리 행 수와 값 변화, NULL·0행·트랜잭션·권한을 다룬다. C16은 스칼라 반환과 NULL 처리·불변성·실행 권한을 분리해 읽는다.

## 출처 보존

통합 원고 `SecurityLearning-Integrated-Handbook-24-Lessons-20261024.html`, 파일 ID `libfile_338e64b2139c8191918a1ccc58525ba9`, 조회 version_id `10`, modified_at `2026-10-24T21:54:23.162703Z`, 전체 3111행을 읽었다. embedded editorial-learning-bundle에서 선택 엔티티 및 공유 SQL·참고 기록을 고정했다. 각 모듈 48개, 총 96개 기록이며 고유 엔티티는 87개다. 전체 HTML 바이트 해시나 교재 전체 복제를 주장하지 않는다.

기존 `source.snapshot.json`과 `example.sql`은 바이트 그대로 보존한다. 초기 메타데이터의 snapshot 내부 JSON 포인터·해시가 새 원고로 바뀌지 않도록 현재 선택 원고는 `source.snapshot.v10.json`에 별도 저장했다. 새 참조는 snapshot 내부 포인터와 원래 교재 엔티티 포인터를 구분한다. source.reconciliation.json에는 이전 7개 파일의 blob SHA·보존/추가 범위가 있다.

기존 문항의 질문·답·해설 및 목표 텍스트는 현재 조회 원고와 일치함을 확인했다. 저장소에 덧붙인 루브릭·경계 설명까지 출처의 동일 문구로 취급하지 않는다. 값·해시 일치는 의미 정확성·권리·전문가 승인이 아니다.

PostgreSQL 18 공식 문서의 CREATE PROCEDURE/FUNCTION, CALL, User-Defined Procedures, ROLLBACK, PL/pgSQL GET DIAGNOSTICS/ROW_COUNT와 트랜잭션 관리, UPDATE Outputs, 함수 변동성, COALESCE의 관련 본문을 다시 읽었다. 원천 사실은 해당 버전의 한정된 기술 설명이며 자격 출제범위 승인 근거가 아니다. 가상 상품·재고·대입값·NULL 대체 선택·관찰 계획은 독자 교육 적용이다. 공식 전체 문구·표·기출 및 제3자 예제 코드를 복제하지 않았다. 재사용·독창성 진술은 이용 허가를 대신하지 않으며 권리는 UNKNOWN/HOLD다.

## 공유 SQL과 관찰 계획

C08에 한 번 저장하고 C16이 참조한다.

- [비교 SQL](drafts/info-process-engineer/c08/routine-comparison-lab.sql): 원고 C16의 추가 SQL 블록과 정확히 같은 텍스트다. 새 독립 연습 DB·미존재 스키마를 전제로 하며 앱 migration·자동 실행에 연결하지 않았다.
- [관찰 계획](drafts/info-process-engineer/c08/observation-plan.json): RP1–RP3의 정상 호출 순서, 별도 fresh setup의 RP4/RP5, 함수 A–E 다섯 행, 환경·권한과 롤백 정리의 총 12개 항목이다. 모두 NOT_RUN/observation=null/resultEvidence=null이다.
- [검증 범위](drafts/info-process-engineer/c08/verification.scope.json): 수행한 문서 구조·출처 대조와 수행하지 않은 SQL/DB 검증을 구분한다. 실행 성공 수는 0이며 대체 엔진·산술 실행을 SQL 근거로 사용하지 않았다.

예상상 RP1과 같은 값 재대입 RP2는 모두 p_rows=1이며 수량은 5다. 처리 행 수를 업무상 값 변화 개수와 동일시하지 않는다. 없는 대상 RP3는 0행으로 예상하며 자동 INSERT하지 않는다. RP4의 매칭 행 NULL은 행 제약 오류, 별도 RP5의 미매칭 NULL은 0행을 예상한다. 테이블 제약을 모든 입력의 선제 검사로 취급하지 않는다. 모두 조건을 명시한 예상이며 관측값이 아니다.

정상 SQL에는 RP2 직후 별도 SELECT가 없으므로 해당 시점 수량의 독립 관찰은 향후 별도 수동 단계로 명시했다. RP4/RP5를 정상 흐름에 끼워 넣지 않으며 오류 뒤 세션·트랜잭션 상태와 복구/정리를 별도로 기록해야 한다. 현재 그러한 실행·정리 관찰은 없다.

함수 예상표의 SQL NULL과 관찰 칸의 null을 구분한다. 후자는 아직 관찰하지 않았다는 표시다. 결과 다섯 행으로 본문 실행 횟수를 계산하지 않는다. STRICT, CALLED ON NULL INPUT/COALESCE, IMMUTABLE, SECURITY INVOKER는 각각 다른 질문으로 읽으며 제품 사용자의 대상별 인가를 자동 완료 처리하지 않는다.

원고의 EX2 executionStatus에는 `NEW_SYNTHETIC_TRACE_EXECUTED_SEE_STRUCTURE_RECEIPT`가 있으나 같은 원고의 본문·SQL은 NOT_RUN이다. 이 상속 표기를 snapshot에는 보존하되 SQL 실행 증거로 채택하지 않았다. 현재 모든 새 실습의 실행 상태도 NOT_RUN이다. 이전 자료구조 41개 실행과 이번 SQL을 합산하지 않는다.

## 실행 한계

현재 PATH에서 postgres·psql·initdb·docker 실행 도구를 찾지 못했다. 이는 설치 전체나 외부 서버의 존재를 조사했다는 뜻이 아니다. PostgreSQL 연결·파서·정의문·CALL·SELECT·오류·출력 매개변수·롤백·객체 제거·권한·트리거·재시도·동시성·성능은 실행하지 않았다. Python·SQLite 결과로 PostgreSQL 실행을 대신하지 않았다.

기존 원고·루브릭·출처·SQL 보존, 새 출처 JSON 값·두 종류 포인터·해시, 공유 SQL 텍스트 동일성, 관찰 대장 미기입, 문항·배점·파일 참조·HOLD는 구조적으로 점검한다. 이것은 SQL 문법 승인이나 DB 실행 통과가 아니다. GitHub CI는 PR의 해당 HEAD 관측 결과로 별도 기록한다.

## 자격·온톨로지 연결

programmeId `cred:info_process_engineer`, C08/C16의 정의·범위·mappingReferences·공식 출처 기록을 보존했다. 기준선은 PR31 revision-3 커밋 `014315756832f43234e0d24351c703edc502cb4a`다. 모듈 draft-3과 개념 정의 버전은 별개다.

| 후보 | 연결 후보 | 출제기준 판·물리 위치 | 상태 |
| --- | --- | --- | --- |
| C08 | M08 | 2026 필기 PDF 3쪽 | PROPOSED/UNRESOLVED |
| C08 | M30 | 2026 실기 PDF 20쪽 | PROPOSED/UNRESOLVED |
| C08 | M36 | 2027–2029 실기 PDF 19쪽 | PROPOSED/UNRESOLVED |
| C16 | M16 | 2026 필기 PDF 4쪽 | PROPOSED/UNRESOLVED |
| C16 | M26 | 2027–2029 필기 PDF 4쪽 | PROPOSED/UNRESOLVED |
| C16 | M32 | 2026 실기 PDF 20쪽 | PROPOSED/UNRESOLVED |
| C16 | M38 | 2027–2029 실기 PDF 19쪽 | PROPOSED/UNRESOLVED |

버전·PDF 위치는 고정 기록에서 승계했다. 이번에 공식 PDF를 재판독·재해시·매핑 승인하지 않았으며 2027–2029판을 2026판에 소급하지 않는다. 다른 자격 트랙과 제목만으로 연결하지 않는다.

17후보 색인의 현재 저장소 수는 136문항·82카드·28실습·64목표, 개별 자산 검토 기록 640개 HOLD다. 남은 반영 검토 10개와 C02/C03의 표현 차이 검토 2개(중복 가능)를 유지한다. 전체 교재·7개 트랙 완성을 주장하지 않는다.

전문가·저작권·정식 온톨로지/공식 매핑·운영 공개 HOLD, publishable=false. main 병합·배포·운영 DB·학습 evidence 변경은 없다.
