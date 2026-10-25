# 7개 과정 읽기 안내 V6 — 여섯 패키지와 TA07 재사용

교재 v47의14개 과정 적용 원고와6개 독립 편집 패키지를 찾는 색인이다. 두 수를 더해20개 고유 원고로 표시하지 않는다. SW TA07은 교재와 패키지에서 같은 원고·목표·문항·개념 ID를 재사용한다. 이 후속의 신규 원고/문항 집필은0이다.

| 과정 | 유형 | 기존 교재 원고 | 독립 패키지 | 기존 후보 모듈 |
| --- | --- | --- | --- | --- |
| ISMS-P 인증심사원 | credential | [2편](courses/isms-p.ko.md) | [1개](../../drafts/isms-p-auditor/control-evidence/lesson.ko.md) | 0 |
| CPPG 개인정보관리사 | credential | [2편](courses/cppg.ko.md) | [1개](../../drafts/cppg/purpose-retention/lesson.ko.md) | 0 |
| 정보보안기사 | credential | [2편](courses/security-engineer.ko.md) | [1개](../../drafts/info-sec-engineer/log-evidence/lesson.ko.md) | 0 |
| 정보보안산업기사 | credential | [2편](courses/security-industrial.ko.md) | [1개](../../drafts/info-sec-industrial-engineer/file-access/lesson.ko.md) | 0 |
| SW보안약점진단원 | program | [2편](courses/sw-weakness.ko.md) | [1개](../../drafts/sw-weakness/object-authorization/lesson.ko.md) | 0 |
| 정보처리기사 | credential | [2편](courses/information-engineer.ko.md) | 0 | 17 |
| 정보처리산업기사 | credential | [2편](courses/information-industrial.ko.md) | [1개](../../drafts/info-process-industrial-engineer/tables-keys/lesson.ko.md) | 0 |

전체 완성 과정0. 정보처리기사 기존17후보 모듈은 독립 패키지 수와 별도다. 내부6 credential/1 program 분류와 ID를 보존한다. UI 진척률이나 공식 출제범위 충족률로 바꾸지 않는다.

## SW TA07 읽는 순서

1. [기존 TA07/TD07](courses/sw-weakness.ko.md)에서 원본 기대값·NOT_RUN·기존 ID를 읽는다.
2. [독립 TA07 본문](../../drafts/sw-weakness/object-authorization/lesson.ko.md)에서 인증/객체 인가·철회 전후·소유권 중첩의 보충 설명을 읽는다.
3. [문항/실습](../../drafts/sw-weakness/object-authorization/practice.ko.json)과 [해설](../../drafts/sw-weakness/object-authorization/answers.ko.md), [카드](../../drafts/sw-weakness/object-authorization/flashcards.ko.json)를 연결한다.
4. [기존 합성 관찰](../../drafts/sw-weakness/object-authorization/execution.receipt.json)과 [실습 한계](../../drafts/sw-weakness/object-authorization/lab.ko.md)를 확인한다. 이 후속 색인은 교육 코드를 재실행하지 않는다.
5. [세 개념 재사용 검토 안내](../../reviews/six-package-navigation-20261025/HANDOFF_V6.ko.md)에서 정의·지원 자료·판/상태 차이를 읽는다. 순서는 편집 안내이며 공식 선수 관계가 아니다.

G1/G2 허용·G3/G4 거절. G4는 현재 소유권과 배정이 모두 없다는 전제다. 소유권이 남으면 검토자 배정 철회 후에도 가상 OR 규칙상 허용된다. 원본 NOT_RUN·코드 소견·메모리 합성 관찰·실제 취약점 재현은 서로 다른 근거다. 실제 서비스·동시 철회/캐시는 NOT_RUN이다.

TD07은 메타데이터 계약과 실제 파일 안전성의 구분을 다루는 후속 원고다. 이 색인에서 두 번째 SW 패키지·실행 완료·TA07과의 의미 동등성으로 추가하지 않는다.

[현황 V6](../../SEVEN_PROGRAMME_CONTENT_STATUS_20261025_V6.md) · [기존 V5 탐색](PACKAGES_V5.ko.md) · [기존29건 검토표](../../reviews/four-package-ontology-20261025/handoff.ko.md) · [기존4건 맥락 검토표](../../reviews/five-package-extension-20261025/HANDOFF_V5.ko.md) · [후속 검증](../../reviews/six-package-navigation-20261025/README.ko.md)

관계 PROPOSED·canonical ID/관계 ID=null·officialMappings=[]·전문가/권리 확인/공식 매핑/공개 HOLD·권리 UNKNOWN·publishable=false.
