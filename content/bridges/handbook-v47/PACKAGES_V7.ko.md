# 7개 과정 — 7패키지 탐색 추가판 V7

[기존 6패키지 안내 V6](PACKAGES_V6.ko.md)와 [기존 색인 V6](package-extension-v6.json)은 고정된 과거 상태로 보존한다. [새 색인 V7](package-extension-v7.json)은 그 여섯 패키지와 목표 경로를 그대로 두고 TD07 경로만 추가한다. 6 credential / 1 program, 정보처리기사 후보 17모듈, 전체 완성 과정 0을 유지한다. 패키지 보유 과정은 여전히 6개다.

| SW보안약점진단원 (`program`) | 읽기 | 문제·해설·카드·실습 | 실행 범위 |
| --- | --- | --- | --- |
| 첫 패키지 TA07 | [본문](../../drafts/sw-weakness/object-authorization/lesson.ko.md) | [기존 패키지](../../drafts/sw-weakness/object-authorization/learning-package.json) | 기존 객체 read 인가 합성 기록 보존 |
| 두 번째 패키지 TD07 | [본문](../../drafts/sw-weakness/upload-metadata/lesson.ko.md) | [문제](../../drafts/sw-weakness/upload-metadata/practice.ko.json) · [해설](../../drafts/sw-weakness/upload-metadata/answers.ko.md) · [카드](../../drafts/sw-weakness/upload-metadata/flashcards.ko.json) · [실습](../../drafts/sw-weakness/upload-metadata/lab.ko.md) | [새 메타데이터 합성 관찰](../../drafts/sw-weakness/upload-metadata/execution.receipt.json) |

TD07은 원고 1편·목표 2개·본문 3절·문항/답안/해설 2쌍·개념 3개·원본 워크시트를 재사용한다. 기존 편집 ID 8개를 보존하고 구성 ID 16개를 추가해 24개 편집 엔티티와 90개 PROPOSED 내부 관계를 연결한다. 새 독립 원고 0편·새 문항 0개·보충 본문 1절·카드 3개·확장 실습 1개다. 새 설명 wrapper 2개는 새 해설 원문 2개로 세지 않는다.

일곱 패키지 전체는 편집 엔티티 250개·내부 관계 816개·개념 항목 22개·목표 경로 26개다. 이는 canonical 개체 수나 공식 출제범위 진척률이 아니다. 기존 교재 적용 원고 14편과 패키지 7개는 겹치는 편집 집계이므로 21개 고유 원고로 합산하지 않는다. SW 두 패키지도 기존 TA07·TD07의 재구성이다.

P1 상한 허용·P2 초과 거절·P3 문자열 거절·P4 bool 거절을 새 교육용 메타데이터 함수에서 대조한다. 원형 AUTHOR_EXPECTATION_NOT_EXECUTED와 새 EXECUTED를 구별한다. 허용과 거절 모두 실제 파일 안전성·업로드 권한은 NOT_EVALUATED이며 실제 업로드/바이트 분석/인가/저장은 NOT_RUN이다. TA07 read 인가 PASS를 TD07 업로드 인가 증거로 옮기지 않는다.

[출처·원형 상태·ID 대장](../../drafts/sw-weakness/upload-metadata/source-scope.json) · [개념·관계 후보](../../drafts/sw-weakness/upload-metadata/ontology-candidates.ko.md) · [검증 근거](../../validation/evidence/sw-upload-metadata/README.ko.md)

공식 매핑·canonical 승인·전문가 검토·권리 승인·운영 공개 HOLD, 권리 UNKNOWN, publishable=false. 학습자 수행/점수 미관찰이며 구조·합성 PASS를 성취·수료 승인으로 바꾸지 않는다.
