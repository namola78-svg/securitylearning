# C10·C11 원고 보완 검토

2026-10-25 / PR67 위의 별도 편집 Draft / 전문가·권리·정식 온톨로지/매핑·운영 공개 HOLD

기존 통합 교재의 version 12, modified_at=2026-10-24T22:17:36.436187Z, contentRevision=1.12-all-question-classification-draft를 전부 읽고 선택 원고를 재사용했다. 새 단원을 중복 제작하지 않고 기존 C10/C11을 draft-2로 보완했다. 전체 HTML의 바이트 동일성·원래 보지 못한 실행기/입력 파일의 동일성을 주장하지 않는다.

| 후보 | 문항 | 카드 | 모듈 실습 | 목표 | 선택 원본 엔티티 | 자산 HOLD 기록 |
| --- | --- | --- | --- | --- | --- | --- |
| C10 관계형 데이터 모델 | 15 | 9 | 3 | 5 | 65 | 78 |
| C11 데이터 모델링 | 11 | 7 | 2 | 6 | 49 | 57 |

이번 추가분은 10문항·6카드·2모듈 실습·2목표다. 별도 [공유 열람 사례](drafts/info-process-engineer/document-read-case/lesson.ko.md)는 실습 1개·자산 HOLD 기록 11개이며 위 수와 중복 합산하지 않는다. 공유 원본은 36개 엔티티와 caseStudy를 고정했다. C10/C11의 추가 문항·카드·본문을 반영했고 C02/C03/C14/C15의 모듈 추가 반영은 남아 있다.

## 보존과 추적

기존 lesson·answers·AUTHORING_REVIEW의 전체 접두부, 기존 문항·실습·배점·목표·본문 블록·자산 기록의 모든 필드를 보존했다. 기존 항목에는 현재 원고 참조만 추가했다. 초기 source.snapshot.json, 집합 예제, 모델링 SQL·표본·실행기·실행 receipt는 바이트를 유지했다. 현재 snapshot과 reconciliation은 별도 파일이며 로컬 JSON pointer·원래 교재 entity pointer·엔티티 해시를 함께 기록한다. 기존 예제 실행 결과를 이번 실행으로 재사용하지 않았다.

현재 17모듈 합계는 154문항·92카드·32실습·68목표·756개 자산 HOLD 기록이다. 공유 사례는 별도다. 원고 추가 반영 검토는 6모듈에 남아 있고 C02/C03의 보존 표현 검토 2개도 남아 있다. 17개 후보 파일의 존재가 최신 교재·7트랙·공식 출제범위 완성을 뜻하지 않는다.

## 이번 실행

- [C10 새 receipt](drafts/info-process-engineer/c10/relation-sql.receipt.json): Python 3.12.14의 집합 8개, SQLite 3.53.1 메모리 SELECT 12개, 총 20개 비교 PASS. 중복·DISTINCT·다중 매칭 JOIN·NULL 비교/필터 문맥을 구분한다. S7/S8은 원래 입력이 보이지 않아 명시적인 새 정의역 반례를 구성했다.
- [공유 사례 receipt](drafts/info-process-engineer/document-read-case/execution.receipt.json): 새로 재구성한 명시 입력으로 요청 18회·제약 거절 6건, 총 24개 비교 PASS. 입력·네 표의 상태·권한/본문 호출 수·실패 응답 모양·가상 sentinel의 실패 응답 미노출을 확인했다. 각 메모리 연결에서 외래 키를 켜고 확인했다.

공유 코드와 스키마 텍스트는 원고 그대로다. 테스트 입력·검증기는 공개된 교육 표·기대 결과에서 재구성했다. 출처의 이전 passed·해시를 현재 receipt에 재사용하지 않았다. 요청 사이 철회 관찰은 두 번째 요청 전의 테스트 설정 변경이다. 실제 인증·HTTP·PostgreSQL·동시 철회 원자성·운영 DB·저장소 직접 URL·캐시·출력 인코딩·성능은 검증하지 않았다.

## 근거·권리·승인 경계

수학적 관계와 SQL 의미는 Codd의 관계 정의, SQLite SELECT/표현식/외래 키, PostgreSQL 18의 SELECT·비교·테이블 표현식 관련 원천 사실을 한정해 연결했다. 공유 사례는 OWASP의 입력 문법/의미 구분·기본 거절·요청별 인가 원칙을 참고했다. 관련 원천과 위치는 각 메타데이터에 있고, 설명·가상 데이터·반례·문제·실습은 독자 교육 원고다. 기술 문서 확인은 공식 시험 출제범위 승인이 아니다. 공식 문구·기출문제 본문을 복제하지 않았다. 독창성 진술도 저작권 확인 완료를 뜻하지 않는다.

고정 온톨로지 revision-3(014315756832f43234e0d24351c703edc502cb4a)의 개념 정의·programme·공식 원천 기록·매핑 위치는 그대로다. C10의 M10/M20 및 C11의 M11/M21은 각각 2026 필기·2027–2029 필기 PDF 5쪽의 기존 후보를 참조하며 모두 PROPOSED/UNRESOLVED다. 이번에 공식 PDF를 새로 판독하거나 연결을 승인하지 않았다. 공유 사례의 다섯 EXAMPLE_TRACE 제안도 PROPOSED/HOLD, canonicalRelationId=null로 보존하고 canonical로 가져온 관계는 0개다.

rights=UNKNOWN, publishable=false. 전문가·저작권 확인·정식 온톨로지 및 공식 매핑 승인·운영 공개 HOLD. 앱/API/검색·자동 채점·학습 evidence·canonical·DB·배포 연결은 추가하지 않는다.
