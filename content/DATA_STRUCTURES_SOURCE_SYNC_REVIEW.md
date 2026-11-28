# C04–C07 자료구조 원고 추가 반영과 실행 범위

2026-10-25 Asia/Seoul / PR63 위의 별도 Draft / 전문가·권리·정식 온톨로지·공개 HOLD

## 기존 원고와 중복 방지

main과 진행 중 Draft PR, 최신 통합 교재를 대조했다. PR56에서 만든 C04–C07의 후속 개정이며 새 모듈 네 개로 중복 집계하지 않는다. 기존 문항 13개·카드 8개·실습 4개·학습목표 12개와 본문·답안·개별 루브릭을 보존했다. 각 lesson/answers/review의 이전 전체 원문을 앞부분에 남겼으며, 그 안의 시점·문항 수·총점·미실행 설명은 이전 단계 기록이다. 현재 메타데이터와 추가 보완을 함께 읽는다.

| 후보 | 이번 추가 | 현재 문항/카드/실습/목표 | 편집 총점 |
| --- | --- | --- | --- |
| C04 자료구조 | 비교 설명·계약 표·역사 실행 기록 구분 | 4 / 2 / 1 / 3 | 14 |
| C05 스택 | 4문항·2카드·1실습·1목표·4설명/코드 블록 | 7 / 4 / 2 / 4 | 30 |
| C06 큐 | 4문항·2카드·1실습·1목표·4설명/코드 블록 | 7 / 4 / 2 / 4 | 30 |
| C07 리스트 | 4문항·2카드·1실습·1목표·4설명/코드 블록 | 7 / 4 / 2 / 4 | 30 |

합계 25문항·14카드·7실습·15목표다. 증가분은 12문항·6카드·3실습·3목표다. C04에는 문항·실습을 중복 추가하지 않았다. 새 단답의 2점 루브릭은 독자 편집 제안이고 새 실습의 10점 루브릭은 원고를 재사용했다. 자동 채점·합격선·학습 evidence 쓰기는 없다.

## 원고와 원천 사실

`SecurityLearning-Integrated-Handbook-24-Lessons-20261024.html`, 파일 ID `libfile_338e64b2139c8191918a1ccc58525ba9`, 조회 version_id `9`, modified_at `2026-10-24T21:36:00.294585Z`, 전체 3106행을 읽고 embedded editorial-learning-bundle에서 선택 엔티티 값을 고정했다. 선택 snapshot은 C04 19개·C05 28개·C06 28개·C07 29개, 총 104개 기록이며 공통 Python 참고 엔티티 1개를 제외한 고유 엔티티는 103개다. HTML 원본 바이트 해시나 전체 교재 복제라고 주장하지 않는다.

각 source.snapshot.json은 정확한 선택 JSON 값과 포인터·정렬 JSON SHA-256을, source.reconciliation.json은 이전 파일 blob SHA와 보존·추가 범위를 기록한다. 기존 질문·답·해설·목표의 문구는 조회 원고와 일치함을 확인했지만, 저장소의 추가 루브릭·경계 해설과 전체 문서의 동일성을 원고 해시로 주장하지 않는다. 엔티티 값의 일치는 의미 정확성·권리·전문가 승인과 별개다.

NIST DADS의 data structure/stack/queue/list 정의·주석, Python 3.12 문서의 list append/pop/remove, deque maxlen·append/popleft·insert, mutable/common sequence 위치 규칙을 관련 범위에서 다시 읽었다. 자료 조직·LIFO·FIFO·기본 API 동작은 한정된 기술 참고다. 용량 2, 신규 접수 FULL 거절, EMPTY/INDEX_ERROR 반환, 엄격한 위치 검사, 가상 A/B/C와 취소 기록은 독자 교육 계약·사례다. 표준 API 자체가 이 튜플을 돌려준다고 설명하지 않는다.

Python 문서의 표시 판본은 3.12.15, 현재 실행은 3.12.14다. 같은 패치 판본이라고 표시하지 않는다. 공식 기출·제3자 예제 코드를 복제하지 않았으며, 기존 AI 보조 집필 원고의 클래스·표·문제·해설을 재사용했다. 권리 UNKNOWN/HOLD와 이용 허가 미결정은 유지한다.

## 현재 실행과 이전 기록

C04에 공유 파일을 한 번 저장했다.

- [예제 구현](drafts/info-process-engineer/c04/structure_examples.py): 원고의 세 클래스 본문을 보존한 포장이다.
- [추적 기대값](drafts/info-process-engineer/c04/trace-cases.json): 원고의 12/13/12행을 구조화했다. 기대값 자체는 관측 결과가 아니다.
- [실행기](drafts/info-process-engineer/c04/verify_structure_examples.py): 각 연산의 반환값과 남은 상태를 원고의 기대값과 대조한다.
- [이번 실행 결과](drafts/info-process-engineer/c04/execution.receipt.json): Python 3.12.14에서 단계 37개·기본 API 대조 4개, 총 41개 PASS. 코드·추적 파일·실행기의 실제 SHA-256을 포함한다.

기본 API 대조는 bounded deque의 반대편 항목 폐기, 큰 위치의 기본 list 삽입, 음수 인덱스, 첫 중복값 삭제다. 스택의 저장된 None, 큐 접수 실패 후 재접수, 리스트의 잘못된 위치·길이 경계·True 인덱스를 새 추적에서 확인한다. 세 실습이 참조하는 하나의 실행이며 41개를 모듈마다 반복 합산하지 않는다.

원고 C04의 executionRecord 및 `executedInThisRevision=true`, EX2의 `NEW_SYNTHETIC_TRACE_EXECUTED_SEE_STRUCTURE_RECEIPT`는 source snapshot에 그대로 남겼다. 현재 실행의 근거로 재사용하지 않는다. 이전 원고의 codeSha256/traceSha256은 지금 포장 파일의 바이트 해시가 아니다. 현재 receipt와 역사 기록을 구분한다.

기존 EX1 네 개는 실행하지 않았다. 실제 편집기 문서 역연산·redo·분기 이력, 동시 생산자의 용량 보장, 분산 순서·전달 보장, 중첩 객체 복사·메모리 배치·성능·서비스 통합·운영 DB는 검증하지 않았다. 이번 실행은 이전 요구/모델의 검증 계획 여섯 개를 실행한 것으로 계산하지 않는다.

## 온톨로지와 출제기준 연결

programmeId `cred:info_process_engineer`, C04–C07의 정의·포함/제외 범위와 mappingReferences를 이전 값 그대로 유지했다. 기준선은 PR31 revision-3, 커밋 `014315756832f43234e0d24351c703edc502cb4a`다. 모듈 draft-3과 개념 정의의 개정 번호는 별개다.

| 후보 | 연결 후보 | 출제기준 판·물리 위치 | 상태 |
| --- | --- | --- | --- |
| C04 | M04 | 2026 필기 PDF 2–3쪽 | PROPOSED/UNRESOLVED |
| C04 | M19 | 2027–2029 필기 PDF 7쪽 | PROPOSED/UNRESOLVED |
| C05 | M05 | 2026 필기 PDF 2쪽 | PROPOSED/UNRESOLVED |
| C06 | M06 | 2026 필기 PDF 2쪽 | PROPOSED/UNRESOLVED |
| C07 | M07 | 2026 필기 PDF 3쪽 | PROPOSED/UNRESOLVED |

버전·PDF 위치는 고정 기록에서 승계했으며 이번에 공식 PDF를 새로 판독·재해시하지 않았다. 공식 문장·표·기출문제를 복제하지 않았고 미승인 연결을 확정 출제범위로 표시하지 않는다. 다른 자격 트랙과 제목만으로 연결하지 않는다.

## 검증과 남은 검토

기존 13문항·4실습·목표·카드·루브릭, 본문·답안·검토 기록의 원문 보존, 출처 값·포인터·해시, 추가 문제의 답/배점과 공유 실행 파일을 구조적으로 점검한다. GitHub CI는 PR에서 해당 HEAD의 실제 관측 결과로 별도 기록한다. 로컬 41개 실행은 CI 통과·전문가 심사·권리 확인을 대신하지 않는다.

17후보 색인의 현재 수는 128문항·78카드·26실습·62목표, 개별 자산 검토 기록 581개 HOLD다. 최신 조회에서 version 9의 여섯 단원 통합 사례가 새로 확인되어, 반영 검토 12개와 C02/C03 표현 차이 검토 2개(중복 가능)를 표시한다. 이번 PR은 C04–C07만 보완하며 통합 사례를 다른 모듈에 자동 반영하지 않는다.

전문가·저작권·정식 온톨로지/공식 매핑·운영 공개 HOLD, publishable=false. main 병합·배포·운영 DB·학습 evidence 변경은 없다. 콘텐츠 전체나 7개 트랙 전체의 완성을 선언하지 않는다.
