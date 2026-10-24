# PR71·PR72 콘텐츠 통합 후보 검토

2026-10-25 / 전문가·권리·정식 온톨로지/매핑·운영 공개 HOLD

PR71의 C12/C13 원고 보완과 동시 제출된 PR72의 C14/C15 원고를 함께 읽을 수 있도록 별도 통합 후보를 구성했다. **C14/C15 원고를 새로 집필하거나 중복 계산하지 않았다.** PR72의 원고·메타데이터·snapshot·reconciliation·원래 검토/증거 17파일을 Git blob SHA와 바이트가 같게 재사용했다. PR71/72 원본 브랜치는 수정하지 않는다. 부모는 PR71 HEAD 09d5803be3425f20bcf869e67e4ab6f95b116c19이며 PR72 원천은 bd24aeca9e41fc80b4c7fc9fd63941803c698872다. 단일 부모의 새 브랜치로 복사한 후보이며 main/선행 PR 병합이 아니다.

[파일 인계 대장](evidence/pr71-pr72-content-integration.json)에 고정 부모·원천 HEAD/tree·17파일 Git blob/SHA-256·현재 색인/README 조정·공유 사례 연결 범위를 기록했다. PR72 모듈의 parentPr=68 등 기존 provenance는 원래 집필 기준으로 유지하고 현재 통합 기준은 이 대장과 색인에서 구분한다.

## 현재 콘텐츠

| 후보 | 문항 | 카드 | 모듈 실습 | 목표 | 선택 원본 | 자산 HOLD 기록 |
| --- | --- | --- | --- | --- | --- | --- |
| C12 셸 스크립트 — PR71 유지 | 10 | 6 | 2 | 4 | 42 | 57 |
| C13 OSI — PR71 유지 | 10 | 6 | 2 | 4 | 41 | 50 |
| C14 보안 설계 — PR72 재사용 | 11 | 7 | 2 | 4 | 43 | 52 |
| C15 입력값 검증 — PR72 재사용 | 11 | 7 | 2 | 4 | 48 | 61 |

17모듈 합계는 164문항·98카드·34실습·70목표·819개 자산 HOLD 기록이다. 공유 열람 사례 1실습·11자산은 별도다. PR72 대비 수치 차이는 PR71의 C12/C13 보완이 함께 있기 때문이다. 이 통합에서 새로 집필한 문항·실습은 0개이고 새 runtime 실행도 0회다. 최신 추가 반영 검토 대상 C02/C03, 보존 표현 검토, version 13 별도 개념 분류 컬렉션의 검토는 남아 있다. 교재·공식 범위·7트랙 완성을 주장하지 않는다.

통합 교재 version 13, modified_at=2026-10-24T22:30:57.904711Z, contentRevision=1.13-card-practice-concepts-draft 전체를 읽고 PR72 선택 원본과 대조했다. 원천 사실·독자 설명·가상 데이터·편집 제안·미승인 매핑을 구분했다. 공식 출제기준 문구·기출문제 본문은 복제하지 않았다. 원래 모듈의 conceptBinding·programme·officialSourceRecords·mappingReferences·권리·권위 경계와 38개 PROPOSED/UNRESOLVED 연결은 유지한다. 공식 PDF 재판독·판 사이 동등성·평가 깊이를 승인하지 않았다.

## 공유 사례의 현재 연결

C14는 정상 입력 뒤의 대상별 인가와 순차 철회 관찰의 한계를, C15는 입력 learner_id와 별도 신뢰 주체의 구분을 다룬다. PR72의 문항·카드·본문·기존 실습은 그대로다. 공유 사례의 연결 현황만 C10/C11/C14/C15 반영, C02/C03 미반영으로 갱신했다.

공유 실습 파일은 C14/C15 목표 참조의 moduleAdditionSynchronized 두 값만 true로 바꿨다. 문제·과제·기대값·10점 루브릭·정답·원형 caseStudy·36개 엔티티·코드·스키마·fixture·실행기·receipt는 유지한다. 메타데이터의 초기 source version 12는 그대로 두고 version 13에서도 선택 엔티티와 사례 값이 동일함을 별도로 기록했다. 자산 11개·UNKNOWN/HOLD·편집 제안 관계 5개(PROPOSED, canonicalRelationId=null)·canonical 유입 0개도 유지한다. 검토 문서의 draft-1 기록은 남기고 현재 연결 절을 덧붙였다.

기존 요청 18회·제약 거절 6건의 receipt 해시와 그 코드·스키마·fixture·실행기 해시, T06의 learner_id=s1/별도 주체 s2, T17의 두 요청 사이 철회·권한/본문 호출 수를 재대조했다. 이를 새 실행/새 통과 수로 더하지 않는다. 실제 인증·세션·HTTP·동시 철회 원자성·운영 DB·직접 저장소 URL·캐시·출력 인코딩·성능은 미검증이다. OWASP의 기본 거절·요청별 인가·구조화 필드·전체 값 정규식 검사 관련 본문만 참고했고 자체 CR1~CR6·오류 코드·SQL이 OWASP 표준 구현이라는 주장은 하지 않는다.

## 현재 검사와 과거 증거

[현재 통합 입력 검사](CONTENT_SYNC_INTEGRATION_INTEGRITY.json)는 고정 PR69 검증기 7ef25b3f1413d6b8187e26ba1bb886b80b227e6f를 임시 경로에서 그대로 실행한 결과다. **전체 FAIL: 17모듈·819자산에서 C02/C03 기존 음수 포인터 오류 12개**를 보고했다. C14/C15 오류는 0개이며 기존 목표 차이 경고 9건은 HOLD다. 정식 JSON Schema 엔진은 NOT_RUN(기존 subset+교차 파일 검사). 공유 사례 metadata와 별도 개념 분류 컬렉션은 모듈 스키마 밖이므로 별도 원형/변경 범위·참조·해시·HOLD 점검으로 다뤘다.

[PR72 원래 기록](SECURITY_SOURCE_SYNC_REVIEW.md)과 c14-c15-sync 증거 두 파일은 원래 PR68 기반·2모듈 검사 결과 그대로다. PR71의 SHELL_OSI_SOURCE_SYNC 기록도 당시 입력/실행 범위다. 이 과거 기록을 현재 통합 전체 통과로 바꾸지 않았다. [독립 PR70](https://github.com/namola78-svg/securitylearning/pull/70)의 포인터 정정·검증기·workflow는 가져오지 않았고 오류를 예외 처리하지 않았다.

새 후보의 보존·원본 값/해시·엄격한 포인터·파일/앵커·배점·색인·공유 연결 QA는 별도로 수행한다. 제품·브라우저·DB·학습 예제·운영 경로는 재실행하지 않는다. 원격 CI는 제출 HEAD의 run/job/steps를 별도 관찰하며 로컬 결과와 구분한다.

rights UNKNOWN, publishable=false. 전문가·저작권/허가 확인·정식 온톨로지/매핑·운영 공개 HOLD. 앱/API·운영 DB·학습 evidence·canonical·배포·기존 브랜치·workflow·runner/결제 설정 변경 없음.
