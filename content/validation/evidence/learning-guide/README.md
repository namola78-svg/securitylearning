# 학습 안내 통합 검증 — 실제 로컬 결과

2026-10-25 KST. 고정 #82 HEAD `a8e7e68c7c7446b55c45fb7149e2406158b27cb0`에 #81 HEAD `bfe31a351ff889c28e7ba35f9c4ace7cbee2b2a4`의 변경14파일을 그대로 적용한 입력이다. 공통 검증기/정식 엔진/사람 인계 코드를 재사용했다.

| 검사 | 실제 결과 | 원시 기록 |
| --- | --- | --- |
| 안내 정상·변조·누락 회귀 | **35/35 PASS** | guide-regressions.txt |
| 전체 회귀, skip0 | **240/240 PASS** | full-regressions.txt |
| 공통 편집 정합성 | **17모듈/840자산 PASS**, 오류0 | editorial-result.json |
| 공유 사례, 별도 합산 | **1사례/11자산/1실습 PASS** | editorial-result.json |
| 안내 원형 | **1안내/92레코드**, 값·배열 해시/포인터·로컬 연결 PASS | editorial-result.json |
| 정식 Draft202012 엔진 | **69문서 PASS**, 기존67+안내2 | full-schema-result.json |
| 재생성한 검토 대장 | **9건 HOLD, 사람 판정0, PASS** | pending-review-result.json |
| 원고/ID 보존 | 고정 조합 원고197파일·#81의14개 blob 일치 | source-preservation.json |

기존204개+새35개 stdlib 회귀+새 정식 엔진 필수 권리 회귀1개=240개다. 정식 문서는 module17/practice17/snapshot29/공유4/안내2=69개다. 원형92개는 문서/문항/실습 수에 추가하지 않는다. 공식 기준 판·정의 개정·미승인 매핑은 기존 공통 검사로 함께 대조했다.

초기 전체236개 중 문서 수67을 고정한 두 assertion이69 확장 때문에 실패했다. `initial-document-count-failures.txt`에 보존하고 예상 수를69로 갱신했으며 안내 두 종류의 실제 포함과 권리 누락 거부도 검사했다. `intermediate-237-tests.txt`는 경로 별칭/임의 전문가 승인/기존 정정 대장 대체에 대한 마지막3개 회귀 추가 전 통과 기록이다. 최종 판단은240개 로그다.

원고의 선언된 모든 투영 알고리즘, 전체 HTML/PDF 원본 바이트 해시를 검증했다고 주장하지 않는다. captured 전체 값의 독립 해시와 명시된 목표 문자열 해시를 검사한다. 원형에 권리 필드가 없는 분류14행은 필수 UNKNOWN/HOLD wrapper 아래에 보존한다. 미취득 교차 단원 개념 힌트1개는 `guideUncapturedContextConceptsOnHold`로 따로 표시하며 기존 목표 차이9건과 합산하지 않는다.

기존 hash lock으로 설치한 CPython3.12/Linux x86_64 환경에서 전체 회귀/정식 엔진을 실행했다. 표준 라이브러리 Python으로 안내 회귀와 공통 검사/인계 검사를 실행했다. workflow는 PyYAML6.0.3 파싱 및 두 job 구성을 확인했다. 새35개 회귀는 기존 `test_*integrity.py` 단계에도 포함된다.

로컬 결과의 remoteCI=NOT_ASSESSED는 GitHub 실행을 판단하지 않았다는 뜻이다. 제출 후 원격 관찰은 PR 본문에 별도 기록한다. 실제 단계가 실행되지 않으면 NOT_RUN이다. 제품/브라우저/학습 예제·실제 인증/HTTP/운영 DB·외부 원본 신규 취득·전문가/권리 승인·공개는 수행하지 않았다. UNKNOWN/HOLD·publishable=false와 사람 판정0을 유지한다.
