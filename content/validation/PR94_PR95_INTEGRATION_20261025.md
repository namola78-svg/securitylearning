# PR #94 · #95 통합 후보 검증 — 2026-10-25

기술 출처 검증을 강화한 #94와 C01 현황 조사 사례를 추가한 #95를 별도 후보에 결합했다. 두 PR의 공통 부모는 `e899da9f3d4ca7cc9434772ef1164923334a42fd`이며 서로 ahead 1 / behind 1이다. 선행 브랜치나 main을 병합하거나 수정하지 않는다.

| 입력 | 고정 HEAD | 역할 |
| --- | --- | --- |
| [#94](https://github.com/namola78-svg/securitylearning/pull/94) | `7b096df3d19ee7e0842b830b59966fe5f968f594` | 단일 부모, 기술 출처 검사·26개 추가 회귀 포함 |
| [#95](https://github.com/namola78-svg/securitylearning/pull/95) | `24bf5e2d7be14d317759948fd9e5e964faf9b933` | C01 사례·메타데이터·색인·자산 기대 수 변경 재사용 |

## 결합과 보존

- #95 변경 17경로 중 README를 제외한 16경로는 고정 Git blob 그대로 재사용한다. 원고·편집 ID·정답·배점·권리·과거 영수증을 추가 수정하지 않는다.
- README는 유일한 공통 변경 경로다. #94의 기술 출처 안내 링크와 #95의 C01 사례 안내를 모두 보존한다. 최종 README는 #94 전체 바이트 접두부와 #95의 C01 추가 부분으로 구성한다.
- #94의 검사 코드·기술 출처 회귀·워크플로·의존성 lock·schema를 그대로 유지한다. #95의 기존 테스트 5파일 변경은 각각 자산 수 기대값 `843 → 844` 한 곳뿐임을 별도 대조했다. 새 검사 완화나 회귀 삭제는 없다.
- 저장소 고정 blob과 대조한 446파일만 로컬 검증에 사용했다. 앱 소스 전체 checkout·제품 build·제품 E2E를 수행했다고 주장하지 않는다. 원격 tree는 #94의 전체 tree를 기반으로 만들기 때문에 미선택 경로도 보존한다.

## 이번 실행

| 검사 | 결과 |
| --- | --- |
| 전체 기존 Python 회귀 | 444/444 PASS, skip0, 235.440초 |
| 통합 필수 검사 | 5/5 PASS |
| 정식 Draft 2020-12 엔진 | 71문서 PASS |
| 모듈·자산·정의 | 17모듈·844자산·619정의 |
| 기술 출처 | 93행 / 로컬 snapshot 86 / 미캡처 7건 HOLD·NOT_RUN |
| 공유·학습 안내 | 공유 1실습·11자산 / 안내 2개·202원형 |
| 검토 대장 | 목표 차이 9건·보안 선택 107건·사람 판단 0 |
| 입력 안정성 | 235콘텐츠 / 14검증 기준 / 210관측, 변경·누락·해시 불일치 0 |
| 제품·브라우저·실제 인증/HTTP·운영 DB·사례 실행 | NOT_RUN |

기존 hash lock과 일치하는 CPython 3.12용 6개 wheel을 별도 venv에 오프라인 설치했다. 이번 회귀·통합·정식 엔진 결과를 새로 실행했으며 #94의 444개나 #95의 418개 과거 PASS를 전용하지 않는다. 새 Markdown의 교육 정확성·효과·개별 사례 메타데이터 계약 승인을 schema PASS로 표시하지 않는다.

444회귀 실행 뒤 README 안내만 결합했으며, 최종 README 기준으로 통합 필수 검사 5개와 정식 엔진 71문서를 다시 실행해 PASS를 확인했다. 검사 코드·schema·모듈/실습·문항/정답 원고는 회귀 실행 후 바뀌지 않았다.

원시 결과는 [통합 검사](evidence/pr94-pr95-integration/combined.json), [정식 엔진](evidence/pr94-pr95-integration/full-schema.json), [전체 회귀 로그](evidence/pr94-pr95-integration/full-regressions.txt), [보존 대조](evidence/pr94-pr95-integration/preservation.json), [기존 회귀 기대값 대조](evidence/pr94-pr95-integration/test-expectations.json)에 둔다. 기존 증거는 덮어쓰지 않는다.

## 남은 경계

로컬 PASS는 원격 CI·제품 PASS가 아니다. 제출 HEAD의 원격 run/job/runner/steps는 PR 본문에서 따로 관찰한다. 이 문서 작성 시 원격 결과는 NOT_ASSESSED다.

미캡처 출처 7건, 목표 표현 차이 9건, 원천 실행 표기 검토 2건, 전문가·저작권/재이용·정식 온톨로지/매핑·운영 공개 HOLD를 유지한다. rights UNKNOWN·publishable=false·사람 판단 0이며, canonical/학습 evidence 쓰기·앱/API/운영 DB 연결·승인·공개/배포·main/선행 Draft 병합·runner/결제/필수 검사 설정 변경은 없다. 과거 보안 함수 38호출은 기존 기록 조회이며 이번 제품 실행이 아니다.
