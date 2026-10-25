# 7개 과정 콘텐츠 현황과 다음 집필

2026-10-25 KST · 전체 완성 과정0 · 전문가/권리/공식 매핑/공개 HOLD

7개 과정은 내부 고정 ID의6개 credential과1개 program으로 구분한다. 자격 유형·판·출제기준을 섞지 않는다. 이 표의 ‘0’은 고정 부모에서 확인한17개 후보 모듈의 과정별 소유 수이며, 해당 주제의 원고나 화면이 전혀 없다는 뜻이 아니다.

| 과정 | 내부 유형 | 부모의 후보 모듈 | 신규 과정 집필 패키지 | UI 합성 개념 | 다음 집필/확인 |
| --- | --- | --- | --- | --- | --- |
| ISMS-P 인증심사원 | credential | 0 | 1 | 2 | 통제 근거 검토 초안1개. 다음: 위험·통제·개선 연결 |
| CPPG 개인정보관리사 | credential | 0 | 0 | 1 | 개인정보 처리 목적·항목·보유기간의 구분. 현행 공식 자료 확인 후 집필 |
| 정보보안기사 | credential | 0 | 0 | 2 | 네트워크·인증/인가·로그 분석. 자체 출제기준과 판을 먼저 확인 |
| 정보보안산업기사 | credential | 0 | 0 | 1 | 계정·파일 권한·네트워크 기본 관찰. 기사와 별도 수준/기준으로 집필 |
| SW보안약점진단원 | program | 0 | 0 | 1 | 입력 검증·보안약점·진단 근거. 교육/평가 과정의 공고별 범위 확인 |
| 정보처리기사 | credential | 17 | 0 | 1 | 기존17모듈과 보충 원고를 검토. 별도 Draft의 실행/출처 검토 통합은 미수행 |
| 정보처리산업기사 | credential | 0 | 0 | 1 | 테이블·키·SQL·운영체제 기초. 정보처리기사 원고를 공식 동등성으로 복제하지 않음 |

기존17모듈은 모두 정보처리기사 대상이다. 기존24단원 통합 교재·웹 합성 개념에는 보안 공통 설명이 있지만, 공식 과정별 범위가 검토되지 않은 원고를 여러 과정의 완성 단원으로 중복 계산하지 않는다. UI의 progress·lessons·studied 수치는 합성 데모이며 현재 교재 진척률로 사용하지 않는다.

이번 ISMS-P 패키지는 [본문](drafts/isms-p-auditor/control-evidence/lesson.ko.md)·[6문제/1실습](drafts/isms-p-auditor/control-evidence/practice.ko.json)·[해설](drafts/isms-p-auditor/control-evidence/answers.ko.md)·[목표/개념 관계](drafts/isms-p-auditor/control-evidence/learning-package.json)를 갖춘 독자 초안이다. 기존17모듈/166문항/34실습/848자산 합계와 따로 세며, 기존71문서 엔진의18번째 모듈로 표시하지 않는다.

기존 공식 후보 카탈로그에 다른 자격의 출제항목을 임의로 추가하지 않는다. 새 관계는 편집용 PROPOSED이고 canonical ID·공식 매핑·의미 동일성·교차 과정 점수 합산을 승인하지 않는다. 새 패키지의 별도 구조/관계 검토와 기존 필수5개/71문서 결과는 [검토 기록](ISMSP_CONTROL_EVIDENCE_REVIEW_20261025.md)에서 구분한다.

고정 근거: 부모 `f36f64f99151b34502949b391716547633c48fd4`의 `SEVEN_CREDENTIAL_ONTOLOGY.md`, `web/lib/data.ts`, `content/CANDIDATE_MODULE_INDEX.json`과 각 module.programme. 기계 판독 값·범위·원천 blob은 [현황 JSON](SEVEN_PROGRAMME_CONTENT_STATUS_20261025.json)에 있다. 전체7과정의 공식 출제기준·법령·권리 상태를 새로 검증한 표는 아니다.
