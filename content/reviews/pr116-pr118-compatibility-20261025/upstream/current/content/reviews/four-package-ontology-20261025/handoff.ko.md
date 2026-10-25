# 네 패키지 의미 연결 검토표 — 양쪽 정의와 근거

2026-10-25 Asia/Seoul · 29개 AI 편집 후보 · 사람 검토/판정 없음

기존 편집 ID와 465개 관계는 그대로 유지한다. 아래 비교는 canonical 동일성, 공식 출제기준 매핑 또는 필수 선수의 승인이 아니다.

범위 중첩8 · 관련성13 · 구별 유지6 · 단원 내부 선수 가설2. 기존 정의를 공유할 수 있는지는 포함/제외 범위와 각 과정의 실제 문맥을 함께 검토해야 한다.

## review:four-package:001

- 분류: `OVERLAPPING_SCOPE`
- 상태: PROPOSED · 검토자 null · 판정 null · 공개 HOLD
- 근거: 자료와 주장·대상·환경의 대응을 제한한다는 핵심이 겹친다.
- 구별할 범위: ISMS-P는 대상/기간/목록 완전성과 통제 효과 주장에 집중하고 기존 개념은 실행·관찰·계획 상태를 포함한다.
- 사람에게 필요한 판단: 통제 검토의 하위 범위로 둘지, 공통 근거 범위 개념을 별도 상위로 둘지 검토한다.
- 방향: `COMPARISON_ONLY` · 제안 predicate: `null`

### 주어: 통제 근거의 주장 범위

- ID: `editorial:concept:fa365448-ecfa-5093-b00f-e435e6ef0d6b`; 검토 키: `editorial:concept:fa365448-ecfa-5093-b00f-e435e6ef0d6b`
- 원형: [고정 파일](https://github.com/namola78-svg/securitylearning/blob/19a140b211de943bdfab4ef1480d1c32d433a50b/content/drafts/isms-p-auditor/control-evidence/learning-package.json) · `/concepts/0`
- 정의 버전: `draft-1`
- 편집 과정 소속: `cred:isms_p_auditor`
- 정의: 자료가 가리키는 대상·환경·기간과 검토하려는 주장을 맞추어 확인 범위를 한정하는 편집 개념.
- 개별 정의 판의 승인이 아닌 package revision이며 canonicalId=null이다.
- 본문·문제·카드·실습 참조: block/B1, block/B2, question/Q1, question/Q2, question/Q4, question/Q6, flashcard/FC1, flashcard/FC2, practice/EX1
- 문맥 참고(개별 정의 전체의 직접 출처 승인이 아님): NIST SP800-53A Rev.5(2022) · January2022 Rev.5 PDF; not a complete comparison with Release5.2.0 · §2.4.1–2.4.2, printed11/PDFphysical22; KISA ISMS-P 인증심사원 자격검정 안내 · Page read2026-10-25; no exam-year attachment snapshot · ISMS-P 인증심사원 자격검정 안내 heading

### 목적어: 검증 근거의 범위

- ID: `editorial:concept:6ce5ba0e-9cbe-513f-a4ae-2ad40e13f4e2`; 검토 키: `handbook:editorial:concept:6ce5ba0e-9cbe-513f-a4ae-2ad40e13f4e2`
- 원형: [고정 파일](https://github.com/namola78-svg/securitylearning/blob/19a140b211de943bdfab4ef1480d1c32d433a50b/content/bridges/handbook-v47/source-values.json) · `/contentOntologyDraft/concepts/34`
- 정의 버전: `개별 버전 없음`
- 편집 과정 소속: `cred:isms_p_auditor`, `cred:cppg`, `cred:info_sec_engineer`, `cred:info_sec_industrial_engineer`, `cred:info_process_industrial_engineer`, `prog:sw_weakness_diagnostician`
- 정의: 실행·관찰·계획의 상태와 적용 환경을 구분해 확인한 주장과 미검증 주장을 나누는 개념.
- 범위 주석: 현재 교재의 설명·자체 교육 계약에서 추출한 개념 초안이다. 정식 용어·출제기준과의 동등성을 뜻하지 않는다.
- 편집 독자/후보 배정이며 공식 과정 소유권 또는 canonical 매핑이 아니다.
- 출처 판: 교재 version47 · 1.47-seven-track-domain-content-draft

## review:four-package:002

- 분류: `OVERLAPPING_SCOPE`
- 상태: PROPOSED · 검토자 null · 판정 null · 공개 HOLD
- 근거: 계획의 존재와 실행 결과를 구분한다.
- 구별할 범위: 검토·면담·시험 방법의 구분은 범용 실행 근거 범위와 완전히 같지 않다.
- 사람에게 필요한 판단: 평가 방법 자체와 실행 상태를 두 개념으로 나눌 필요가 있는가?
- 방향: `COMPARISON_ONLY` · 제안 predicate: `null`

### 주어: 평가 방법과 실행 여부 구분

- ID: `editorial:concept:be068ea6-6e4a-5a8c-bece-26cd167a58c5`; 검토 키: `editorial:concept:be068ea6-6e4a-5a8c-bece-26cd167a58c5`
- 원형: [고정 파일](https://github.com/namola78-svg/securitylearning/blob/19a140b211de943bdfab4ef1480d1c32d433a50b/content/drafts/isms-p-auditor/control-evidence/learning-package.json) · `/concepts/1`
- 정의 버전: `draft-1`
- 편집 과정 소속: `cred:isms_p_auditor`
- 정의: 자료 검토·설명 확인·조건을 정한 동작 비교 계획을 구분하고 계획의 존재를 실행 결과로 바꾸지 않는 편집 개념.
- 개별 정의 판의 승인이 아닌 package revision이며 canonicalId=null이다.
- 본문·문제·카드·실습 참조: block/B3, question/Q3, question/Q4, question/Q5, flashcard/FC4, practice/EX1
- 문맥 참고(개별 정의 전체의 직접 출처 승인이 아님): NIST SP800-53A Rev.5(2022) · January2022 Rev.5 PDF; not a complete comparison with Release5.2.0 · §2.4.1–2.4.2, printed11/PDFphysical22; KISA ISMS-P 인증심사원 자격검정 안내 · Page read2026-10-25; no exam-year attachment snapshot · ISMS-P 인증심사원 자격검정 안내 heading

### 목적어: 검증 근거의 범위

- ID: `editorial:concept:6ce5ba0e-9cbe-513f-a4ae-2ad40e13f4e2`; 검토 키: `handbook:editorial:concept:6ce5ba0e-9cbe-513f-a4ae-2ad40e13f4e2`
- 원형: [고정 파일](https://github.com/namola78-svg/securitylearning/blob/19a140b211de943bdfab4ef1480d1c32d433a50b/content/bridges/handbook-v47/source-values.json) · `/contentOntologyDraft/concepts/34`
- 정의 버전: `개별 버전 없음`
- 편집 과정 소속: `cred:isms_p_auditor`, `cred:cppg`, `cred:info_sec_engineer`, `cred:info_sec_industrial_engineer`, `cred:info_process_industrial_engineer`, `prog:sw_weakness_diagnostician`
- 정의: 실행·관찰·계획의 상태와 적용 환경을 구분해 확인한 주장과 미검증 주장을 나누는 개념.
- 범위 주석: 현재 교재의 설명·자체 교육 계약에서 추출한 개념 초안이다. 정식 용어·출제기준과의 동등성을 뜻하지 않는다.
- 편집 독자/후보 배정이며 공식 과정 소유권 또는 canonical 매핑이 아니다.
- 출처 판: 교재 version47 · 1.47-seven-track-domain-content-draft

## review:four-package:003

- 분류: `RELATED`
- 상태: PROPOSED · 검토자 null · 판정 null · 공개 HOLD
- 근거: 권한 조정·회수와 확인 근거를 잇는 사례를 공유한다.
- 구별할 범위: 개선 조치는 권한 검토보다 넓고 접근 권한 검토는 현재 업무상 필요성의 판단도 포함한다.
- 사람에게 필요한 판단: 권한 회수 사례의 관련성만 연결하고 일반 개선 조치와 구별할 수 있는가?
- 방향: `COMPARISON_ONLY` · 제안 predicate: `related`

### 주어: 개선 조치의 재확인 연결

- ID: `editorial:concept:6b9d31ad-a6f7-5bf9-9510-856e1ffbbe1f`; 검토 키: `editorial:concept:6b9d31ad-a6f7-5bf9-9510-856e1ffbbe1f`
- 원형: [고정 파일](https://github.com/namola78-svg/securitylearning/blob/19a140b211de943bdfab4ef1480d1c32d433a50b/content/drafts/isms-p-auditor/control-evidence/learning-package.json) · `/concepts/2`
- 정의 버전: `draft-1`
- 편집 과정 소속: `cred:isms_p_auditor`
- 정의: 조치 요청·처리 기록·변경 대상·후속 확인을 연결하여 완료 주장의 근거와 미확인을 구분하는 편집 개념.
- 개별 정의 판의 승인이 아닌 package revision이며 canonicalId=null이다.
- 본문·문제·카드·실습 참조: block/B4, question/Q2, question/Q3, question/Q6, flashcard/FC3, practice/EX1
- 문맥 참고(개별 정의 전체의 직접 출처 승인이 아님): NIST SP800-53A Rev.5(2022) · January2022 Rev.5 PDF; not a complete comparison with Release5.2.0 · §2.4.1–2.4.2, printed11/PDFphysical22; KISA ISMS-P 인증심사원 자격검정 안내 · Page read2026-10-25; no exam-year attachment snapshot · ISMS-P 인증심사원 자격검정 안내 heading

### 목적어: 접근 권한 검토

- ID: `editorial:concept:47cfcd3f-6f26-57cc-a085-cb3e7c3ecadf`; 검토 키: `handbook:editorial:concept:47cfcd3f-6f26-57cc-a085-cb3e7c3ecadf`
- 원형: [고정 파일](https://github.com/namola78-svg/securitylearning/blob/19a140b211de943bdfab4ef1480d1c32d433a50b/content/bridges/handbook-v47/source-values.json) · `/contentOntologyDraft/concepts/19`
- 정의 버전: `개별 버전 없음`
- 편집 과정 소속: `cred:isms_p_auditor`, `cred:info_sec_engineer`, `cred:info_process_industrial_engineer`
- 정의: 현재 업무를 기준으로 부여된 권한의 필요성을 확인하고 조정·회수 근거를 남기는 활동.
- 범위 주석: 기존 원고의 범위와 검토 한계를 유지한다.
- 편집 독자/후보 배정이며 공식 과정 소유권 또는 canonical 매핑이 아니다.
- 출처 판: 교재 version47 · 1.47-seven-track-domain-content-draft

## review:four-package:004

- 분류: `RELATED`
- 상태: PROPOSED · 검토자 null · 판정 null · 공개 HOLD
- 근거: 통제 활동·효과 확인 근거의 연결에 후속 확인이 기여한다.
- 구별할 범위: 위험/통제 목적의 구분과 개선 티켓의 재확인은 다른 행위다.
- 사람에게 필요한 판단: 통제 목적 정의에 개선 조치 추적까지 포함시키지 않고 관련성만 표현할 수 있는가?
- 방향: `COMPARISON_ONLY` · 제안 predicate: `related`

### 주어: 개선 조치의 재확인 연결

- ID: `editorial:concept:6b9d31ad-a6f7-5bf9-9510-856e1ffbbe1f`; 검토 키: `editorial:concept:6b9d31ad-a6f7-5bf9-9510-856e1ffbbe1f`
- 원형: [고정 파일](https://github.com/namola78-svg/securitylearning/blob/19a140b211de943bdfab4ef1480d1c32d433a50b/content/drafts/isms-p-auditor/control-evidence/learning-package.json) · `/concepts/2`
- 정의 버전: `draft-1`
- 편집 과정 소속: `cred:isms_p_auditor`
- 정의: 조치 요청·처리 기록·변경 대상·후속 확인을 연결하여 완료 주장의 근거와 미확인을 구분하는 편집 개념.
- 개별 정의 판의 승인이 아닌 package revision이며 canonicalId=null이다.
- 본문·문제·카드·실습 참조: block/B4, question/Q2, question/Q3, question/Q6, flashcard/FC3, practice/EX1
- 문맥 참고(개별 정의 전체의 직접 출처 승인이 아님): NIST SP800-53A Rev.5(2022) · January2022 Rev.5 PDF; not a complete comparison with Release5.2.0 · §2.4.1–2.4.2, printed11/PDFphysical22; KISA ISMS-P 인증심사원 자격검정 안내 · Page read2026-10-25; no exam-year attachment snapshot · ISMS-P 인증심사원 자격검정 안내 heading

### 목적어: 보안 통제의 목적

- ID: `editorial:concept:a14a9170-0a1d-509e-90e2-2bfa46503822`; 검토 키: `handbook:editorial:concept:a14a9170-0a1d-509e-90e2-2bfa46503822`
- 원형: [고정 파일](https://github.com/namola78-svg/securitylearning/blob/19a140b211de943bdfab4ef1480d1c32d433a50b/content/bridges/handbook-v47/source-values.json) · `/contentOntologyDraft/concepts/22`
- 정의 버전: `개별 버전 없음`
- 편집 과정 소속: `cred:isms_p_auditor`, `cred:cppg`, `cred:info_sec_industrial_engineer`
- 정의: 위험·보호 대상·통제 활동·효과 확인 근거의 관계를 구분하는 학습 주제.
- 범위 주석: 기존 원고의 범위와 검토 한계를 유지한다.
- 편집 독자/후보 배정이며 공식 과정 소유권 또는 canonical 매핑이 아니다.
- 출처 판: 교재 version47 · 1.47-seven-track-domain-content-draft

## review:four-package:005

- 분류: `KEEP_DISTINCT`
- 상태: PROPOSED · 검토자 null · 판정 null · 공개 HOLD
- 근거: 둘 다 필요한 범위를 줄이는 판단을 다루지만 판단 대상이 다르다.
- 구별할 범위: 개인정보 항목의 수집 필요성과 기술적 접근 권한 제한은 동일하지 않다.
- 사람에게 필요한 판단: 최소 수집과 최소 권한의 용어 유사성만으로 합쳐지지 않는가?
- 방향: `COMPARISON_ONLY` · 제안 predicate: `null`

### 주어: 목적별 항목 필요성

- ID: `editorial:concept:11e461b2-099b-5027-bee3-d76d7b6fa906`; 검토 키: `editorial:concept:11e461b2-099b-5027-bee3-d76d7b6fa906`
- 원형: [고정 파일](https://github.com/namola78-svg/securitylearning/blob/19a140b211de943bdfab4ef1480d1c32d433a50b/content/drafts/cppg/purpose-retention/learning-package.json) · `/concepts/0`
- 정의 버전: `draft-1`
- 편집 과정 소속: `cred:cppg`
- 정의: 구체적인 처리 업무와 항목의 사용·대체 가능성을 연결해 필요성을 설명하는 편집 개념.
- 개별 정의 판의 승인이 아닌 package revision이며 canonicalId=null이다.
- 본문·문제·카드·실습 참조: block/B1, question/Q1, question/Q2, question/Q3, flashcard/FC2, practice/EX1
- 문맥 참고(개별 정의 전체의 직접 출처 승인이 아님): 개인정보 보호법 관련 조문 · 법률제21445호(2026-03-10), 시행2026-09-11; observed2026-10-25 · 제15조·제16조·제21조 관련 부분; CPPG 제48회 시행 공고 · Notice2026-06-22, exam2026-08-23; not the next sitting blueprint · 자격명·시험 당일 효력 법령 안내

### 목적어: 최소 권한 원칙

- ID: `editorial:concept:c75ad5e2-d4f2-56c9-aafd-87013c89ad97`; 검토 키: `handbook:editorial:concept:c75ad5e2-d4f2-56c9-aafd-87013c89ad97`
- 원형: [고정 파일](https://github.com/namola78-svg/securitylearning/blob/19a140b211de943bdfab4ef1480d1c32d433a50b/content/bridges/handbook-v47/source-values.json) · `/contentOntologyDraft/concepts/17`
- 정의 버전: `개별 버전 없음`
- 편집 과정 소속: `cred:cppg`, `cred:info_process_industrial_engineer`
- 정의: 업무 수행에 필요한 대상·행위의 접근 범위로 권한을 제한하는 원칙.
- 범위 주석: 원칙 사이의 정식 관계·의미·학습 시간·전문 검토·권리 검토는 남아 있다.
- 편집 독자/후보 배정이며 공식 과정 소유권 또는 canonical 매핑이 아니다.
- 출처 판: 교재 version47 · 1.47-seven-track-domain-content-draft

## review:four-package:006

- 분류: `KEEP_DISTINCT`
- 상태: PROPOSED · 검토자 null · 판정 null · 공개 HOLD
- 근거: 처리 가능성 판단이라는 표현이 비슷하다.
- 구별할 범위: 법적 수집/이용 근거와 주체·대상·행위별 기술적 인가는 서로 대체할 수 없다.
- 사람에게 필요한 판단: 법령 판·적용 조건과 기술적 인가 조건을 별도 기록하는가?
- 방향: `COMPARISON_ONLY` · 제안 predicate: `null`

### 주어: 필요성과 처리 근거 구분

- ID: `editorial:concept:f14facd5-d73c-53df-bbba-48bae3a669f8`; 검토 키: `editorial:concept:f14facd5-d73c-53df-bbba-48bae3a669f8`
- 원형: [고정 파일](https://github.com/namola78-svg/securitylearning/blob/19a140b211de943bdfab4ef1480d1c32d433a50b/content/drafts/cppg/purpose-retention/learning-package.json) · `/concepts/1`
- 정의 버전: `draft-1`
- 편집 과정 소속: `cred:cppg`
- 정의: 업무상 필요·화면의 필수/선택 표시와 적용할 수집/이용 근거를 별도로 확인하는 편집 개념.
- 개별 정의 판의 승인이 아닌 package revision이며 canonicalId=null이다.
- 본문·문제·카드·실습 참조: block/B2, question/Q2, question/Q3, flashcard/FC1, practice/EX1
- 문맥 참고(개별 정의 전체의 직접 출처 승인이 아님): 개인정보 보호법 관련 조문 · 법률제21445호(2026-03-10), 시행2026-09-11; observed2026-10-25 · 제15조·제16조·제21조 관련 부분; CPPG 제48회 시행 공고 · Notice2026-06-22, exam2026-08-23; not the next sitting blueprint · 자격명·시험 당일 효력 법령 안내

### 목적어: 대상별 인가

- ID: `editorial:concept:896e3d6a-e30f-5e5c-80e3-8b9bd952b710`; 검토 키: `handbook:editorial:concept:896e3d6a-e30f-5e5c-80e3-8b9bd952b710`
- 원형: [고정 파일](https://github.com/namola78-svg/securitylearning/blob/19a140b211de943bdfab4ef1480d1c32d433a50b/content/bridges/handbook-v47/source-values.json) · `/contentOntologyDraft/concepts/26`
- 정의 버전: `개별 버전 없음`
- 편집 과정 소속: `cred:cppg`, `cred:info_sec_industrial_engineer`, `cred:info_process_engineer`, `prog:sw_weakness_diagnostician`
- 정의: 신뢰된 주체가 특정 대상에 특정 행위를 할 수 있는지 현재 조건으로 판단하는 과정.
- 범위 주석: 현재 교재의 설명·자체 교육 계약에서 추출한 개념 초안이다. 정식 용어·출제기준과의 동등성을 뜻하지 않는다.
- 편집 독자/후보 배정이며 공식 과정 소유권 또는 canonical 매핑이 아니다.
- 출처 판: 교재 version47 · 1.47-seven-track-domain-content-draft

## review:four-package:007

- 분류: `RELATED`
- 상태: PROPOSED · 검토자 null · 판정 null · 공개 HOLD
- 근거: DB 삭제 기록을 전체 내보내기·백업본 상태로 확대하지 않는 범위 판단이 연결된다.
- 구별할 범위: 보유기간·보존 의무·저장 위치별 조치는 범용 근거 범위보다 독자적인 조건이 많다.
- 사람에게 필요한 판단: 기간/보존의 독자 정의를 유지하면서 근거 범위 읽기를 공유할 수 있는가?
- 방향: `COMPARISON_ONLY` · 제안 predicate: `related`

### 주어: 기간·보존·처리 범위

- ID: `editorial:concept:cadfb533-118f-5e7c-9df9-e300d8d89457`; 검토 키: `editorial:concept:cadfb533-118f-5e7c-9df9-e300d8d89457`
- 원형: [고정 파일](https://github.com/namola78-svg/securitylearning/blob/19a140b211de943bdfab4ef1480d1c32d433a50b/content/drafts/cppg/purpose-retention/learning-package.json) · `/concepts/2`
- 정의 버전: `draft-1`
- 편집 과정 소속: `cred:cppg`
- 정의: 목적 종료·기간의 조건·법령 보존 사유와 저장 위치별 조치 범위를 구분하는 편집 개념.
- 개별 정의 판의 승인이 아닌 package revision이며 canonicalId=null이다.
- 본문·문제·카드·실습 참조: block/B3, block/B4, question/Q4, question/Q5, question/Q6, flashcard/FC3, flashcard/FC4, practice/EX1
- 문맥 참고(개별 정의 전체의 직접 출처 승인이 아님): 개인정보 보호법 관련 조문 · 법률제21445호(2026-03-10), 시행2026-09-11; observed2026-10-25 · 제15조·제16조·제21조 관련 부분; CPPG 제48회 시행 공고 · Notice2026-06-22, exam2026-08-23; not the next sitting blueprint · 자격명·시험 당일 효력 법령 안내

### 목적어: 검증 근거의 범위

- ID: `editorial:concept:6ce5ba0e-9cbe-513f-a4ae-2ad40e13f4e2`; 검토 키: `handbook:editorial:concept:6ce5ba0e-9cbe-513f-a4ae-2ad40e13f4e2`
- 원형: [고정 파일](https://github.com/namola78-svg/securitylearning/blob/19a140b211de943bdfab4ef1480d1c32d433a50b/content/bridges/handbook-v47/source-values.json) · `/contentOntologyDraft/concepts/34`
- 정의 버전: `개별 버전 없음`
- 편집 과정 소속: `cred:isms_p_auditor`, `cred:cppg`, `cred:info_sec_engineer`, `cred:info_sec_industrial_engineer`, `cred:info_process_industrial_engineer`, `prog:sw_weakness_diagnostician`
- 정의: 실행·관찰·계획의 상태와 적용 환경을 구분해 확인한 주장과 미검증 주장을 나누는 개념.
- 범위 주석: 현재 교재의 설명·자체 교육 계약에서 추출한 개념 초안이다. 정식 용어·출제기준과의 동등성을 뜻하지 않는다.
- 편집 독자/후보 배정이며 공식 과정 소유권 또는 canonical 매핑이 아니다.
- 출처 판: 교재 version47 · 1.47-seven-track-domain-content-draft

## review:four-package:008

- 분류: `OVERLAPPING_SCOPE`
- 상태: PROPOSED · 검토자 null · 판정 null · 공개 HOLD
- 근거: 처리 단계의 관찰을 더 큰 완료 주장으로 확대하지 않는다.
- 구별할 범위: 로그 생성 주체와 필드 계약이 핵심이며 실행 상태/환경 범위 전반과 동일하지 않다.
- 사람에게 필요한 판단: 로그 결과 의미를 별도 하위 개념으로 두는 것이 적절한가?
- 방향: `COMPARISON_ONLY` · 제안 predicate: `null`

### 주어: 로그 결과의 관찰 단계

- ID: `editorial:concept:3179f225-5239-54fe-90d7-42c3ea1a0a64`; 검토 키: `editorial:concept:3179f225-5239-54fe-90d7-42c3ea1a0a64`
- 원형: [고정 파일](https://github.com/namola78-svg/securitylearning/blob/19a140b211de943bdfab4ef1480d1c32d433a50b/content/drafts/info-sec-engineer/log-evidence/learning-package.json) · `/concepts/0`
- 정의 버전: `draft-1`
- 편집 과정 소속: `cred:info_sec_engineer`
- 정의: 로그 생성 주체의 필드 계약으로 결과 코드가 뒷받침하는 처리 단계를 한정하는 편집 개념.
- 개별 정의 판의 승인이 아닌 package revision이며 canonicalId=null이다.
- 본문·문제·카드·실습 참조: block/B1, question/Q1, question/Q5, question/Q6, flashcard/FC1, practice/EX1
- 문맥 참고(개별 정의 전체의 직접 출처 승인이 아님): NIST SP 800-61r3 · April2025 final · 인쇄25–26쪽, DE.AE-02·03·04·08; RFC 3339 · July2002 · §4.2·5.6

### 목적어: 검증 근거의 범위

- ID: `editorial:concept:6ce5ba0e-9cbe-513f-a4ae-2ad40e13f4e2`; 검토 키: `handbook:editorial:concept:6ce5ba0e-9cbe-513f-a4ae-2ad40e13f4e2`
- 원형: [고정 파일](https://github.com/namola78-svg/securitylearning/blob/19a140b211de943bdfab4ef1480d1c32d433a50b/content/bridges/handbook-v47/source-values.json) · `/contentOntologyDraft/concepts/34`
- 정의 버전: `개별 버전 없음`
- 편집 과정 소속: `cred:isms_p_auditor`, `cred:cppg`, `cred:info_sec_engineer`, `cred:info_sec_industrial_engineer`, `cred:info_process_industrial_engineer`, `prog:sw_weakness_diagnostician`
- 정의: 실행·관찰·계획의 상태와 적용 환경을 구분해 확인한 주장과 미검증 주장을 나누는 개념.
- 범위 주석: 현재 교재의 설명·자체 교육 계약에서 추출한 개념 초안이다. 정식 용어·출제기준과의 동등성을 뜻하지 않는다.
- 편집 독자/후보 배정이며 공식 과정 소유권 또는 canonical 매핑이 아니다.
- 출처 판: 교재 version47 · 1.47-seven-track-domain-content-draft

## review:four-package:009

- 분류: `RELATED`
- 상태: PROPOSED · 검토자 null · 판정 null · 공개 HOLD
- 근거: 시각 정보의 품질이 확인 가능한 주장 범위를 제한한다.
- 구별할 범위: 오프셋 표기·시계 오차·전송 지연은 별도 기술 내용이다.
- 사람에게 필요한 판단: 시간 품질을 근거 범위와 관련시키되 별도 정의로 유지하는가?
- 방향: `COMPARISON_ONLY` · 제안 predicate: `related`

### 주어: 시간 표기와 시계 품질

- ID: `editorial:concept:442dee9e-c745-52fe-95f7-7b4c07d72887`; 검토 키: `editorial:concept:442dee9e-c745-52fe-95f7-7b4c07d72887`
- 원형: [고정 파일](https://github.com/namola78-svg/securitylearning/blob/19a140b211de943bdfab4ef1480d1c32d433a50b/content/drafts/info-sec-engineer/log-evidence/learning-package.json) · `/concepts/1`
- 정의 버전: `draft-1`
- 편집 과정 소속: `cred:info_sec_engineer`
- 정의: 시간대 변환과 시계 오차·전송 지연·사건 순서의 불확실성을 구분하는 편집 개념.
- 개별 정의 판의 승인이 아닌 package revision이며 canonicalId=null이다.
- 본문·문제·카드·실습 참조: block/B2, question/Q2, question/Q6, flashcard/FC2, practice/EX1
- 문맥 참고(개별 정의 전체의 직접 출처 승인이 아님): NIST SP 800-61r3 · April2025 final · 인쇄25–26쪽, DE.AE-02·03·04·08; RFC 3339 · July2002 · §4.2·5.6

### 목적어: 검증 근거의 범위

- ID: `editorial:concept:6ce5ba0e-9cbe-513f-a4ae-2ad40e13f4e2`; 검토 키: `handbook:editorial:concept:6ce5ba0e-9cbe-513f-a4ae-2ad40e13f4e2`
- 원형: [고정 파일](https://github.com/namola78-svg/securitylearning/blob/19a140b211de943bdfab4ef1480d1c32d433a50b/content/bridges/handbook-v47/source-values.json) · `/contentOntologyDraft/concepts/34`
- 정의 버전: `개별 버전 없음`
- 편집 과정 소속: `cred:isms_p_auditor`, `cred:cppg`, `cred:info_sec_engineer`, `cred:info_sec_industrial_engineer`, `cred:info_process_industrial_engineer`, `prog:sw_weakness_diagnostician`
- 정의: 실행·관찰·계획의 상태와 적용 환경을 구분해 확인한 주장과 미검증 주장을 나누는 개념.
- 범위 주석: 현재 교재의 설명·자체 교육 계약에서 추출한 개념 초안이다. 정식 용어·출제기준과의 동등성을 뜻하지 않는다.
- 편집 독자/후보 배정이며 공식 과정 소유권 또는 canonical 매핑이 아니다.
- 출처 판: 교재 version47 · 1.47-seven-track-domain-content-draft

## review:four-package:010

- 분류: `KEEP_DISTINCT`
- 상태: PROPOSED · 검토자 null · 판정 null · 공개 HOLD
- 근거: 계정·사람 연결을 검토할 때 식별/인증의 구분을 참고할 수 있다.
- 구별할 범위: 요청/세션/사람의 상관과 수집 공백은 인증 수단 통제 확인 자체와 다르다.
- 사람에게 필요한 판단: 인증 성공 로그를 사람 동일성의 승인으로 바꾸지 않는가?
- 방향: `COMPARISON_ONLY` · 제안 predicate: `null`

### 주어: 연결 근거와 수집 범위

- ID: `editorial:concept:42bf4f7f-0de9-5c9f-8806-966acae289a4`; 검토 키: `editorial:concept:42bf4f7f-0de9-5c9f-8806-966acae289a4`
- 원형: [고정 파일](https://github.com/namola78-svg/securitylearning/blob/19a140b211de943bdfab4ef1480d1c32d433a50b/content/drafts/info-sec-engineer/log-evidence/learning-package.json) · `/concepts/2`
- 정의 버전: `draft-1`
- 편집 과정 소속: `cred:info_sec_engineer`
- 정의: 요청·계정·사람의 연결, 수집 공백과 영향·사고 기준의 미확인을 나누는 편집 개념.
- 개별 정의 판의 승인이 아닌 package revision이며 canonicalId=null이다.
- 본문·문제·카드·실습 참조: block/B3, block/B4, question/Q1, question/Q3, question/Q4, question/Q5, question/Q6, flashcard/FC3, flashcard/FC4, practice/EX1
- 문맥 참고(개별 정의 전체의 직접 출처 승인이 아님): NIST SP 800-61r3 · April2025 final · 인쇄25–26쪽, DE.AE-02·03·04·08; RFC 3339 · July2002 · §4.2·5.6

### 목적어: 식별과 인증의 구분

- ID: `editorial:concept:ecc3373c-50ab-5e67-aeec-9c6a44fc0cd6`; 검토 키: `handbook:editorial:concept:ecc3373c-50ab-5e67-aeec-9c6a44fc0cd6`
- 원형: [고정 파일](https://github.com/namola78-svg/securitylearning/blob/19a140b211de943bdfab4ef1480d1c32d433a50b/content/bridges/handbook-v47/source-values.json) · `/contentOntologyDraft/concepts/21`
- 정의 버전: `개별 버전 없음`
- 편집 과정 소속: `cred:info_sec_industrial_engineer`
- 정의: 계정을 가리키는 식별과 인증수단 통제를 확인하는 인증을 나누어 이해하는 학습 주제.
- 범위 주석: 기존 원고의 범위와 검토 한계를 유지한다.
- 편집 독자/후보 배정이며 공식 과정 소유권 또는 canonical 매핑이 아니다.
- 출처 판: 교재 version47 · 1.47-seven-track-domain-content-draft

## review:four-package:011

- 분류: `OVERLAPPING_SCOPE`
- 상태: PROPOSED · 검토자 null · 판정 null · 공개 HOLD
- 근거: 수집 범위·공백과 영향/사고 미확인을 남기는 부분이 겹친다.
- 구별할 범위: 상관 키 계약과 사람 연결은 이 패키지의 별도 내용이다.
- 사람에게 필요한 판단: 수집 범위와 상관 자체를 나눠 공통 개념과 특수 개념의 경계를 정할 필요가 있는가?
- 방향: `COMPARISON_ONLY` · 제안 predicate: `null`

### 주어: 연결 근거와 수집 범위

- ID: `editorial:concept:42bf4f7f-0de9-5c9f-8806-966acae289a4`; 검토 키: `editorial:concept:42bf4f7f-0de9-5c9f-8806-966acae289a4`
- 원형: [고정 파일](https://github.com/namola78-svg/securitylearning/blob/19a140b211de943bdfab4ef1480d1c32d433a50b/content/drafts/info-sec-engineer/log-evidence/learning-package.json) · `/concepts/2`
- 정의 버전: `draft-1`
- 편집 과정 소속: `cred:info_sec_engineer`
- 정의: 요청·계정·사람의 연결, 수집 공백과 영향·사고 기준의 미확인을 나누는 편집 개념.
- 개별 정의 판의 승인이 아닌 package revision이며 canonicalId=null이다.
- 본문·문제·카드·실습 참조: block/B3, block/B4, question/Q1, question/Q3, question/Q4, question/Q5, question/Q6, flashcard/FC3, flashcard/FC4, practice/EX1
- 문맥 참고(개별 정의 전체의 직접 출처 승인이 아님): NIST SP 800-61r3 · April2025 final · 인쇄25–26쪽, DE.AE-02·03·04·08; RFC 3339 · July2002 · §4.2·5.6

### 목적어: 검증 근거의 범위

- ID: `editorial:concept:6ce5ba0e-9cbe-513f-a4ae-2ad40e13f4e2`; 검토 키: `handbook:editorial:concept:6ce5ba0e-9cbe-513f-a4ae-2ad40e13f4e2`
- 원형: [고정 파일](https://github.com/namola78-svg/securitylearning/blob/19a140b211de943bdfab4ef1480d1c32d433a50b/content/bridges/handbook-v47/source-values.json) · `/contentOntologyDraft/concepts/34`
- 정의 버전: `개별 버전 없음`
- 편집 과정 소속: `cred:isms_p_auditor`, `cred:cppg`, `cred:info_sec_engineer`, `cred:info_sec_industrial_engineer`, `cred:info_process_industrial_engineer`, `prog:sw_weakness_diagnostician`
- 정의: 실행·관찰·계획의 상태와 적용 환경을 구분해 확인한 주장과 미검증 주장을 나누는 개념.
- 범위 주석: 현재 교재의 설명·자체 교육 계약에서 추출한 개념 초안이다. 정식 용어·출제기준과의 동등성을 뜻하지 않는다.
- 편집 독자/후보 배정이며 공식 과정 소유권 또는 canonical 매핑이 아니다.
- 출처 판: 교재 version47 · 1.47-seven-track-domain-content-draft

## review:four-package:012

- 분류: `RELATED`
- 상태: PROPOSED · 검토자 null · 판정 null · 공개 HOLD
- 근거: 주체·대상·행위에 대한 제한된 권한 판독이 접근 판단과 관련된다.
- 구별할 범위: 기본9비트 모델은 ACL/특권/추가 정책 등을 제외하고 범용 인가 전체를 뜻하지 않는다.
- 사람에게 필요한 판단: 특정 메커니즘 모델로 기록하고 범용 인가와 구별하는가?
- 방향: `COMPARISON_ONLY` · 제안 predicate: `related`

### 주어: 기본 모드와 적용 범주

- ID: `editorial:concept:31a6769e-9eb0-5ba4-87fd-a602709a440e`; 검토 키: `editorial:concept:31a6769e-9eb0-5ba4-87fd-a602709a440e`
- 원형: [고정 파일](https://github.com/namola78-svg/securitylearning/blob/19a140b211de943bdfab4ef1480d1c32d433a50b/content/drafts/info-sec-industrial-engineer/file-access/learning-package.json) · `/concepts/0`
- 정의 버전: `draft-1`
- 편집 과정 소속: `cred:info_sec_industrial_engineer`
- 정의: 대상별 소유자·그룹·기타 중 적용 범주를 선택하고 해당 비트를 읽는 편집 개념.
- 개별 정의 판의 승인이 아닌 package revision이며 canonicalId=null이다.
- 본문·문제·카드·실습 참조: block/B1, block/B3, question/Q1, question/Q3, question/Q4, question/Q5, question/Q6, flashcard/FC1, flashcard/FC3, practice/EX1
- 문맥 참고(개별 정의 전체의 직접 출처 승인이 아님): Linux path_resolution(7) · Linux man-pages6.19 displayed; page date2026-02-08 · DESCRIPTION Step2/Step3/Permissions; Linux inode(7) · Linux man-pages6.19 displayed; page date2026-02-08 · The file type and mode; ordinary permission masks

### 목적어: 대상별 인가

- ID: `editorial:concept:896e3d6a-e30f-5e5c-80e3-8b9bd952b710`; 검토 키: `handbook:editorial:concept:896e3d6a-e30f-5e5c-80e3-8b9bd952b710`
- 원형: [고정 파일](https://github.com/namola78-svg/securitylearning/blob/19a140b211de943bdfab4ef1480d1c32d433a50b/content/bridges/handbook-v47/source-values.json) · `/contentOntologyDraft/concepts/26`
- 정의 버전: `개별 버전 없음`
- 편집 과정 소속: `cred:cppg`, `cred:info_sec_industrial_engineer`, `cred:info_process_engineer`, `prog:sw_weakness_diagnostician`
- 정의: 신뢰된 주체가 특정 대상에 특정 행위를 할 수 있는지 현재 조건으로 판단하는 과정.
- 범위 주석: 현재 교재의 설명·자체 교육 계약에서 추출한 개념 초안이다. 정식 용어·출제기준과의 동등성을 뜻하지 않는다.
- 편집 독자/후보 배정이며 공식 과정 소유권 또는 canonical 매핑이 아니다.
- 출처 판: 교재 version47 · 1.47-seven-track-domain-content-draft

## review:four-package:013

- 분류: `RELATED`
- 상태: PROPOSED · 검토자 null · 판정 null · 공개 HOLD
- 근거: 경로 탐색과 대상 행위별 조건을 읽는다.
- 구별할 범위: 운영 환경의 모든 정책·시점·대상별 인가를 검증한 개념은 아니다.
- 사람에게 필요한 판단: 기존 일반 파일 읽기/내용 쓰기 범위를 유지하는가?
- 방향: `COMPARISON_ONLY` · 제안 predicate: `related`

### 주어: 경로 탐색과 대상 행위

- ID: `editorial:concept:d8909e1d-1c9e-58ba-8e8a-19aab4837dcb`; 검토 키: `editorial:concept:d8909e1d-1c9e-58ba-8e8a-19aab4837dcb`
- 원형: [고정 파일](https://github.com/namola78-svg/securitylearning/blob/19a140b211de943bdfab4ef1480d1c32d433a50b/content/drafts/info-sec-industrial-engineer/file-access/learning-package.json) · `/concepts/1`
- 정의 버전: `draft-1`
- 편집 과정 소속: `cred:info_sec_industrial_engineer`
- 정의: 상위 디렉터리 탐색과 기존 일반 파일의 읽기/내용 쓰기 조건을 나누어 확인하는 편집 개념.
- 개별 정의 판의 승인이 아닌 package revision이며 canonicalId=null이다.
- 본문·문제·카드·실습 참조: block/B2, question/Q2, question/Q3, question/Q5, question/Q6, flashcard/FC2, practice/EX1
- 문맥 참고(개별 정의 전체의 직접 출처 승인이 아님): Linux path_resolution(7) · Linux man-pages6.19 displayed; page date2026-02-08 · DESCRIPTION Step2/Step3/Permissions; Linux inode(7) · Linux man-pages6.19 displayed; page date2026-02-08 · The file type and mode; ordinary permission masks

### 목적어: 대상별 인가

- ID: `editorial:concept:896e3d6a-e30f-5e5c-80e3-8b9bd952b710`; 검토 키: `handbook:editorial:concept:896e3d6a-e30f-5e5c-80e3-8b9bd952b710`
- 원형: [고정 파일](https://github.com/namola78-svg/securitylearning/blob/19a140b211de943bdfab4ef1480d1c32d433a50b/content/bridges/handbook-v47/source-values.json) · `/contentOntologyDraft/concepts/26`
- 정의 버전: `개별 버전 없음`
- 편집 과정 소속: `cred:cppg`, `cred:info_sec_industrial_engineer`, `cred:info_process_engineer`, `prog:sw_weakness_diagnostician`
- 정의: 신뢰된 주체가 특정 대상에 특정 행위를 할 수 있는지 현재 조건으로 판단하는 과정.
- 범위 주석: 현재 교재의 설명·자체 교육 계약에서 추출한 개념 초안이다. 정식 용어·출제기준과의 동등성을 뜻하지 않는다.
- 편집 독자/후보 배정이며 공식 과정 소유권 또는 canonical 매핑이 아니다.
- 출처 판: 교재 version47 · 1.47-seven-track-domain-content-draft

## review:four-package:014

- 분류: `OVERLAPPING_SCOPE`
- 상태: PROPOSED · 검토자 null · 판정 null · 공개 HOLD
- 근거: 단순 모델 계산과 실제 요청 결과의 확인을 구분한다.
- 구별할 범위: 파일/프로세스 상태와 계산 전제에 초점이 있고 기존 개념은 더 일반적인 실행·관찰·계획 상태를 다룬다.
- 사람에게 필요한 판단: 상위/하위 범위와 단순 관련성 중 무엇이 적합한가?
- 방향: `COMPARISON_ONLY` · 제안 predicate: `null`

### 주어: 기대값과 운영 근거

- ID: `editorial:concept:7f3a55fe-ad28-5527-8382-4cdcd54a3e65`; 검토 키: `editorial:concept:7f3a55fe-ad28-5527-8382-4cdcd54a3e65`
- 원형: [고정 파일](https://github.com/namola78-svg/securitylearning/blob/19a140b211de943bdfab4ef1480d1c32d433a50b/content/drafts/info-sec-industrial-engineer/file-access/learning-package.json) · `/concepts/2`
- 정의 버전: `draft-1`
- 편집 과정 소속: `cred:info_sec_industrial_engineer`
- 정의: 명시한 단순 모델의 계산, 실제 프로세스/파일 상태와 요청 결과의 확인을 구분하는 편집 개념.
- 개별 정의 판의 승인이 아닌 package revision이며 canonicalId=null이다.
- 본문·문제·카드·실습 참조: block/B4, question/Q6, flashcard/FC4, practice/EX1
- 문맥 참고(개별 정의 전체의 직접 출처 승인이 아님): Linux path_resolution(7) · Linux man-pages6.19 displayed; page date2026-02-08 · DESCRIPTION Step2/Step3/Permissions; Linux inode(7) · Linux man-pages6.19 displayed; page date2026-02-08 · The file type and mode; ordinary permission masks

### 목적어: 검증 근거의 범위

- ID: `editorial:concept:6ce5ba0e-9cbe-513f-a4ae-2ad40e13f4e2`; 검토 키: `handbook:editorial:concept:6ce5ba0e-9cbe-513f-a4ae-2ad40e13f4e2`
- 원형: [고정 파일](https://github.com/namola78-svg/securitylearning/blob/19a140b211de943bdfab4ef1480d1c32d433a50b/content/bridges/handbook-v47/source-values.json) · `/contentOntologyDraft/concepts/34`
- 정의 버전: `개별 버전 없음`
- 편집 과정 소속: `cred:isms_p_auditor`, `cred:cppg`, `cred:info_sec_engineer`, `cred:info_sec_industrial_engineer`, `cred:info_process_industrial_engineer`, `prog:sw_weakness_diagnostician`
- 정의: 실행·관찰·계획의 상태와 적용 환경을 구분해 확인한 주장과 미검증 주장을 나누는 개념.
- 범위 주석: 현재 교재의 설명·자체 교육 계약에서 추출한 개념 초안이다. 정식 용어·출제기준과의 동등성을 뜻하지 않는다.
- 편집 독자/후보 배정이며 공식 과정 소유권 또는 canonical 매핑이 아니다.
- 출처 판: 교재 version47 · 1.47-seven-track-domain-content-draft

## review:four-package:015

- 분류: `KEEP_DISTINCT`
- 상태: PROPOSED · 검토자 null · 판정 null · 공개 HOLD
- 근거: 권한이라는 용어와 그룹 표기가 유사해 보일 수 있다.
- 구별할 범위: UID/GID·소유자/그룹/기타 비트 선택은 역할 배정과 권한/제약의 RBAC 모델과 다르다.
- 사람에게 필요한 판단: POSIX 그룹을 RBAC 역할과 자동 동일시하지 않는가?
- 방향: `COMPARISON_ONLY` · 제안 predicate: `null`

### 주어: 기본 모드와 적용 범주

- ID: `editorial:concept:31a6769e-9eb0-5ba4-87fd-a602709a440e`; 검토 키: `editorial:concept:31a6769e-9eb0-5ba4-87fd-a602709a440e`
- 원형: [고정 파일](https://github.com/namola78-svg/securitylearning/blob/19a140b211de943bdfab4ef1480d1c32d433a50b/content/drafts/info-sec-industrial-engineer/file-access/learning-package.json) · `/concepts/0`
- 정의 버전: `draft-1`
- 편집 과정 소속: `cred:info_sec_industrial_engineer`
- 정의: 대상별 소유자·그룹·기타 중 적용 범주를 선택하고 해당 비트를 읽는 편집 개념.
- 개별 정의 판의 승인이 아닌 package revision이며 canonicalId=null이다.
- 본문·문제·카드·실습 참조: block/B1, block/B3, question/Q1, question/Q3, question/Q4, question/Q5, question/Q6, flashcard/FC1, flashcard/FC3, practice/EX1
- 문맥 참고(개별 정의 전체의 직접 출처 승인이 아님): Linux path_resolution(7) · Linux man-pages6.19 displayed; page date2026-02-08 · DESCRIPTION Step2/Step3/Permissions; Linux inode(7) · Linux man-pages6.19 displayed; page date2026-02-08 · The file type and mode; ordinary permission masks

### 목적어: 역할 기반 접근통제

- ID: `editorial:concept:70e29ce6-8256-5f62-8b79-d87215288faf`; 검토 키: `handbook:editorial:concept:70e29ce6-8256-5f62-8b79-d87215288faf`
- 원형: [고정 파일](https://github.com/namola78-svg/securitylearning/blob/19a140b211de943bdfab4ef1480d1c32d433a50b/content/bridges/handbook-v47/source-values.json) · `/contentOntologyDraft/concepts/18`
- 정의 버전: `개별 버전 없음`
- 편집 과정 소속: `cred:info_sec_engineer`
- 정의: 사용자에게 역할을 배정하고 역할의 권한과 제약을 통해 접근을 관리하는 모델.
- 범위 주석: 기존 원고의 범위와 검토 한계를 유지한다.
- 편집 독자/후보 배정이며 공식 과정 소유권 또는 canonical 매핑이 아니다.
- 출처 판: 교재 version47 · 1.47-seven-track-domain-content-draft

## review:four-package:016

- 분류: `RELATED`
- 상태: PROPOSED · 검토자 null · 판정 null · 공개 HOLD
- 근거: 셸 파일을 읽거나 직접 실행할 때 경로/권한 조건을 참고할 수 있다.
- 구별할 범위: 현재 파일 패키지는 일반 파일 읽기/내용 쓰기만 계산하며 프로그램 실행은 제외한다. C12도 스크립트의 모든 실행 방식에 x를 요구하지 않는다.
- 사람에게 필요한 판단: 프로그램 실행/스크립트 실행의 선수로 승격하기 전에 별도 범위와 근거를 확인하는가?
- 방향: `COMPARISON_ONLY` · 제안 predicate: `related`

### 주어: 경로 탐색과 대상 행위

- ID: `editorial:concept:d8909e1d-1c9e-58ba-8e8a-19aab4837dcb`; 검토 키: `editorial:concept:d8909e1d-1c9e-58ba-8e8a-19aab4837dcb`
- 원형: [고정 파일](https://github.com/namola78-svg/securitylearning/blob/19a140b211de943bdfab4ef1480d1c32d433a50b/content/drafts/info-sec-industrial-engineer/file-access/learning-package.json) · `/concepts/1`
- 정의 버전: `draft-1`
- 편집 과정 소속: `cred:info_sec_industrial_engineer`
- 정의: 상위 디렉터리 탐색과 기존 일반 파일의 읽기/내용 쓰기 조건을 나누어 확인하는 편집 개념.
- 개별 정의 판의 승인이 아닌 package revision이며 canonicalId=null이다.
- 본문·문제·카드·실습 참조: block/B2, question/Q2, question/Q3, question/Q5, question/Q6, flashcard/FC2, practice/EX1
- 문맥 참고(개별 정의 전체의 직접 출처 승인이 아님): Linux path_resolution(7) · Linux man-pages6.19 displayed; page date2026-02-08 · DESCRIPTION Step2/Step3/Permissions; Linux inode(7) · Linux man-pages6.19 displayed; page date2026-02-08 · The file type and mode; ordinary permission masks

### 목적어: C12

- ID: `C12`; 검토 키: `catalog:C12`
- 원형: [고정 파일](https://github.com/namola78-svg/securitylearning/blob/19a140b211de943bdfab4ef1480d1c32d433a50b/content/validation/ontology-catalog.json) · `/concepts/12`
- 정의 버전: `draft-2`
- 편집 과정 소속: `cred:info_process_engineer`
- 정의: 셸 명령을 담고 있으며 셸이 그 명령을 읽어 실행하는 파일.
- 포함 범위: 셸 명령을 담은 파일과 셸에 의한 명령 해석·실행의 관계; 실행 가능한 파일의 명령 호출과 sh의 command_file 피연산자 방식의 구분
- 제외 범위: 모든 스크립트 언어 또는 운영체제 전체; Bash 확장 문법을 모든 셸의 공통 규칙으로 간주; 문자열·표준 입력의 모든 셸 명령 실행을 파일 기반 스크립트와 자동 동일시; 모든 스크립트 파일의 실행 가능 비트를 필수로 간주
- 편집 독자/후보 배정이며 공식 과정 소유권 또는 canonical 매핑이 아니다.
- 고정 catalogue 원천 commit: `014315756832f43234e0d24351c703edc502cb4a`

## review:four-package:017

- 분류: `RELATED`
- 상태: PROPOSED · 검토자 null · 판정 null · 공개 HOLD
- 근거: 관측 도구의 필드/값 의미를 읽고 실제 결과와 구분하는 학습 방식이 관련된다.
- 구별할 범위: 로그 단계와 실행계획 추정 비용·예상 행 수는 서로 다른 도메인의 의미다.
- 사람에게 필요한 판단: 학습 전략의 유사성을 개념 동일성으로 바꾸지 않는가?
- 방향: `COMPARISON_ONLY` · 제안 predicate: `related`

### 주어: 로그 결과의 관찰 단계

- ID: `editorial:concept:3179f225-5239-54fe-90d7-42c3ea1a0a64`; 검토 키: `editorial:concept:3179f225-5239-54fe-90d7-42c3ea1a0a64`
- 원형: [고정 파일](https://github.com/namola78-svg/securitylearning/blob/19a140b211de943bdfab4ef1480d1c32d433a50b/content/drafts/info-sec-engineer/log-evidence/learning-package.json) · `/concepts/0`
- 정의 버전: `draft-1`
- 편집 과정 소속: `cred:info_sec_engineer`
- 정의: 로그 생성 주체의 필드 계약으로 결과 코드가 뒷받침하는 처리 단계를 한정하는 편집 개념.
- 개별 정의 판의 승인이 아닌 package revision이며 canonicalId=null이다.
- 본문·문제·카드·실습 참조: block/B1, question/Q1, question/Q5, question/Q6, flashcard/FC1, practice/EX1
- 문맥 참고(개별 정의 전체의 직접 출처 승인이 아님): NIST SP 800-61r3 · April2025 final · 인쇄25–26쪽, DE.AE-02·03·04·08; RFC 3339 · July2002 · §4.2·5.6

### 목적어: C09-A

- ID: `C09-A`; 검토 키: `catalog:C09-A`
- 원형: [고정 파일](https://github.com/namola78-svg/securitylearning/blob/19a140b211de943bdfab4ef1480d1c32d433a50b/content/validation/ontology-catalog.json) · `/concepts/8`
- 정의 버전: `draft-2`
- 편집 과정 소속: `cred:info_process_engineer`
- 정의: 쿼리의 실행계획 노드와 추정 비용·예상 행 수를 해석하여 처리 방식과 예상 비용 특성을 설명하는 활동.
- 포함 범위: 계획 노드와 처리 경로 해석; 추정 비용·예상 행 수의 의미 구분
- 제외 범위: 추정 비용을 실제 밀리초로 취급; 실제 실행 성능 측정 전체; 쿼리 변경 자체와 성능 개선 보장
- 편집 독자/후보 배정이며 공식 과정 소유권 또는 canonical 매핑이 아니다.
- 고정 catalogue 원천 commit: `014315756832f43234e0d24351c703edc502cb4a`

## review:four-package:018

- 분류: `KEEP_DISTINCT`
- 상태: PROPOSED · 검토자 null · 판정 null · 공개 HOLD
- 근거: 실행 여부를 구분하는 설명을 공유한다.
- 구별할 범위: 문서/면담/시험 방법 구분은 정한 조건의 쿼리 실행 성능 관찰과 같지 않다.
- 사람에게 필요한 판단: 실행 상태의 공통 읽기와 실제 측정 기술을 별도로 유지하는가?
- 방향: `COMPARISON_ONLY` · 제안 predicate: `null`

### 주어: 평가 방법과 실행 여부 구분

- ID: `editorial:concept:be068ea6-6e4a-5a8c-bece-26cd167a58c5`; 검토 키: `editorial:concept:be068ea6-6e4a-5a8c-bece-26cd167a58c5`
- 원형: [고정 파일](https://github.com/namola78-svg/securitylearning/blob/19a140b211de943bdfab4ef1480d1c32d433a50b/content/drafts/isms-p-auditor/control-evidence/learning-package.json) · `/concepts/1`
- 정의 버전: `draft-1`
- 편집 과정 소속: `cred:isms_p_auditor`
- 정의: 자료 검토·설명 확인·조건을 정한 동작 비교 계획을 구분하고 계획의 존재를 실행 결과로 바꾸지 않는 편집 개념.
- 개별 정의 판의 승인이 아닌 package revision이며 canonicalId=null이다.
- 본문·문제·카드·실습 참조: block/B3, question/Q3, question/Q4, question/Q5, flashcard/FC4, practice/EX1
- 문맥 참고(개별 정의 전체의 직접 출처 승인이 아님): NIST SP800-53A Rev.5(2022) · January2022 Rev.5 PDF; not a complete comparison with Release5.2.0 · §2.4.1–2.4.2, printed11/PDFphysical22; KISA ISMS-P 인증심사원 자격검정 안내 · Page read2026-10-25; no exam-year attachment snapshot · ISMS-P 인증심사원 자격검정 안내 heading

### 목적어: C09-B

- ID: `C09-B`; 검토 키: `catalog:C09-B`
- 원형: [고정 파일](https://github.com/namola78-svg/securitylearning/blob/19a140b211de943bdfab4ef1480d1c32d433a50b/content/validation/ontology-catalog.json) · `/concepts/9`
- 정의 버전: `draft-2`
- 편집 과정 소속: `cred:info_process_engineer`
- 정의: 정해진 데이터·환경·실행 조건에서 쿼리를 실행하여 실행 시간과 계획 노드별 실제 행 수를 관찰하고 조건과 함께 기록하는 활동.
- 포함 범위: 실행 조건과 관찰값 기록; 추정치와 실제 시간·행 수 구분; 행 수와 반복 횟수 등 도구 값의 의미 확인
- 제외 범위: 처리량·부하 시험 방법 전체; 반복 측정의 통계 설계; 추정 비용만을 실측으로 보고; 측정만으로 최적화 성공 단정
- 편집 독자/후보 배정이며 공식 과정 소유권 또는 canonical 매핑이 아니다.
- 고정 catalogue 원천 commit: `014315756832f43234e0d24351c703edc502cb4a`

## review:four-package:019

- 분류: `OVERLAPPING_SCOPE`
- 상태: PROPOSED · 검토자 null · 판정 null · 공개 HOLD
- 근거: 완료/성공 표식을 근거가 다루는 주장 범위 안에서 읽는다.
- 구별할 범위: 통제 검토의 모집단·환경과 로그의 생성 주체·처리 단계는 각각 다르다.
- 사람에게 필요한 판단: 공통 학습 내용만 공유하고 각 도메인의 판단 기준을 유지할 수 있는가?
- 방향: `COMPARISON_ONLY` · 제안 predicate: `null`

### 주어: 통제 근거의 주장 범위

- ID: `editorial:concept:fa365448-ecfa-5093-b00f-e435e6ef0d6b`; 검토 키: `editorial:concept:fa365448-ecfa-5093-b00f-e435e6ef0d6b`
- 원형: [고정 파일](https://github.com/namola78-svg/securitylearning/blob/19a140b211de943bdfab4ef1480d1c32d433a50b/content/drafts/isms-p-auditor/control-evidence/learning-package.json) · `/concepts/0`
- 정의 버전: `draft-1`
- 편집 과정 소속: `cred:isms_p_auditor`
- 정의: 자료가 가리키는 대상·환경·기간과 검토하려는 주장을 맞추어 확인 범위를 한정하는 편집 개념.
- 개별 정의 판의 승인이 아닌 package revision이며 canonicalId=null이다.
- 본문·문제·카드·실습 참조: block/B1, block/B2, question/Q1, question/Q2, question/Q4, question/Q6, flashcard/FC1, flashcard/FC2, practice/EX1
- 문맥 참고(개별 정의 전체의 직접 출처 승인이 아님): NIST SP800-53A Rev.5(2022) · January2022 Rev.5 PDF; not a complete comparison with Release5.2.0 · §2.4.1–2.4.2, printed11/PDFphysical22; KISA ISMS-P 인증심사원 자격검정 안내 · Page read2026-10-25; no exam-year attachment snapshot · ISMS-P 인증심사원 자격검정 안내 heading

### 목적어: 로그 결과의 관찰 단계

- ID: `editorial:concept:3179f225-5239-54fe-90d7-42c3ea1a0a64`; 검토 키: `editorial:concept:3179f225-5239-54fe-90d7-42c3ea1a0a64`
- 원형: [고정 파일](https://github.com/namola78-svg/securitylearning/blob/19a140b211de943bdfab4ef1480d1c32d433a50b/content/drafts/info-sec-engineer/log-evidence/learning-package.json) · `/concepts/0`
- 정의 버전: `draft-1`
- 편집 과정 소속: `cred:info_sec_engineer`
- 정의: 로그 생성 주체의 필드 계약으로 결과 코드가 뒷받침하는 처리 단계를 한정하는 편집 개념.
- 개별 정의 판의 승인이 아닌 package revision이며 canonicalId=null이다.
- 본문·문제·카드·실습 참조: block/B1, question/Q1, question/Q5, question/Q6, flashcard/FC1, practice/EX1
- 문맥 참고(개별 정의 전체의 직접 출처 승인이 아님): NIST SP 800-61r3 · April2025 final · 인쇄25–26쪽, DE.AE-02·03·04·08; RFC 3339 · July2002 · §4.2·5.6

## review:four-package:020

- 분류: `OVERLAPPING_SCOPE`
- 상태: PROPOSED · 검토자 null · 판정 null · 공개 HOLD
- 근거: 확인한 범위와 실제로 관찰하지 않은 결과를 구분한다.
- 구별할 범위: 통제 근거 범위와 파일 모드 계산/운영 상태 비교의 전제가 다르다. 같은 C-EVIDENCE 코드도 전역 ID가 아니다.
- 사람에게 필요한 판단: 공통 상위 후보로 묶을지 관련성만 둘지 정의를 대조한다.
- 방향: `COMPARISON_ONLY` · 제안 predicate: `null`

### 주어: 통제 근거의 주장 범위

- ID: `editorial:concept:fa365448-ecfa-5093-b00f-e435e6ef0d6b`; 검토 키: `editorial:concept:fa365448-ecfa-5093-b00f-e435e6ef0d6b`
- 원형: [고정 파일](https://github.com/namola78-svg/securitylearning/blob/19a140b211de943bdfab4ef1480d1c32d433a50b/content/drafts/isms-p-auditor/control-evidence/learning-package.json) · `/concepts/0`
- 정의 버전: `draft-1`
- 편집 과정 소속: `cred:isms_p_auditor`
- 정의: 자료가 가리키는 대상·환경·기간과 검토하려는 주장을 맞추어 확인 범위를 한정하는 편집 개념.
- 개별 정의 판의 승인이 아닌 package revision이며 canonicalId=null이다.
- 본문·문제·카드·실습 참조: block/B1, block/B2, question/Q1, question/Q2, question/Q4, question/Q6, flashcard/FC1, flashcard/FC2, practice/EX1
- 문맥 참고(개별 정의 전체의 직접 출처 승인이 아님): NIST SP800-53A Rev.5(2022) · January2022 Rev.5 PDF; not a complete comparison with Release5.2.0 · §2.4.1–2.4.2, printed11/PDFphysical22; KISA ISMS-P 인증심사원 자격검정 안내 · Page read2026-10-25; no exam-year attachment snapshot · ISMS-P 인증심사원 자격검정 안내 heading

### 목적어: 기대값과 운영 근거

- ID: `editorial:concept:7f3a55fe-ad28-5527-8382-4cdcd54a3e65`; 검토 키: `editorial:concept:7f3a55fe-ad28-5527-8382-4cdcd54a3e65`
- 원형: [고정 파일](https://github.com/namola78-svg/securitylearning/blob/19a140b211de943bdfab4ef1480d1c32d433a50b/content/drafts/info-sec-industrial-engineer/file-access/learning-package.json) · `/concepts/2`
- 정의 버전: `draft-1`
- 편집 과정 소속: `cred:info_sec_industrial_engineer`
- 정의: 명시한 단순 모델의 계산, 실제 프로세스/파일 상태와 요청 결과의 확인을 구분하는 편집 개념.
- 개별 정의 판의 승인이 아닌 package revision이며 canonicalId=null이다.
- 본문·문제·카드·실습 참조: block/B4, question/Q6, flashcard/FC4, practice/EX1
- 문맥 참고(개별 정의 전체의 직접 출처 승인이 아님): Linux path_resolution(7) · Linux man-pages6.19 displayed; page date2026-02-08 · DESCRIPTION Step2/Step3/Permissions; Linux inode(7) · Linux man-pages6.19 displayed; page date2026-02-08 · The file type and mode; ordinary permission masks

## review:four-package:021

- 분류: `RELATED`
- 상태: PROPOSED · 검토자 null · 판정 null · 공개 HOLD
- 근거: 자료 완전성과 수집 공백 때문에 전체 완료/미실행을 확정하지 못한다.
- 구별할 범위: 대상 모집단의 누락과 로그 수집/상관의 공백은 다른 원인과 확인 자료를 갖는다.
- 사람에게 필요한 판단: 누락/공백을 같은 사실로 환산하지 않고 공통 원칙을 공유하는가?
- 방향: `COMPARISON_ONLY` · 제안 predicate: `related`

### 주어: 통제 근거의 주장 범위

- ID: `editorial:concept:fa365448-ecfa-5093-b00f-e435e6ef0d6b`; 검토 키: `editorial:concept:fa365448-ecfa-5093-b00f-e435e6ef0d6b`
- 원형: [고정 파일](https://github.com/namola78-svg/securitylearning/blob/19a140b211de943bdfab4ef1480d1c32d433a50b/content/drafts/isms-p-auditor/control-evidence/learning-package.json) · `/concepts/0`
- 정의 버전: `draft-1`
- 편집 과정 소속: `cred:isms_p_auditor`
- 정의: 자료가 가리키는 대상·환경·기간과 검토하려는 주장을 맞추어 확인 범위를 한정하는 편집 개념.
- 개별 정의 판의 승인이 아닌 package revision이며 canonicalId=null이다.
- 본문·문제·카드·실습 참조: block/B1, block/B2, question/Q1, question/Q2, question/Q4, question/Q6, flashcard/FC1, flashcard/FC2, practice/EX1
- 문맥 참고(개별 정의 전체의 직접 출처 승인이 아님): NIST SP800-53A Rev.5(2022) · January2022 Rev.5 PDF; not a complete comparison with Release5.2.0 · §2.4.1–2.4.2, printed11/PDFphysical22; KISA ISMS-P 인증심사원 자격검정 안내 · Page read2026-10-25; no exam-year attachment snapshot · ISMS-P 인증심사원 자격검정 안내 heading

### 목적어: 연결 근거와 수집 범위

- ID: `editorial:concept:42bf4f7f-0de9-5c9f-8806-966acae289a4`; 검토 키: `editorial:concept:42bf4f7f-0de9-5c9f-8806-966acae289a4`
- 원형: [고정 파일](https://github.com/namola78-svg/securitylearning/blob/19a140b211de943bdfab4ef1480d1c32d433a50b/content/drafts/info-sec-engineer/log-evidence/learning-package.json) · `/concepts/2`
- 정의 버전: `draft-1`
- 편집 과정 소속: `cred:info_sec_engineer`
- 정의: 요청·계정·사람의 연결, 수집 공백과 영향·사고 기준의 미확인을 나누는 편집 개념.
- 개별 정의 판의 승인이 아닌 package revision이며 canonicalId=null이다.
- 본문·문제·카드·실습 참조: block/B3, block/B4, question/Q1, question/Q3, question/Q4, question/Q5, question/Q6, flashcard/FC3, flashcard/FC4, practice/EX1
- 문맥 참고(개별 정의 전체의 직접 출처 승인이 아님): NIST SP 800-61r3 · April2025 final · 인쇄25–26쪽, DE.AE-02·03·04·08; RFC 3339 · July2002 · §4.2·5.6

## review:four-package:022

- 분류: `OVERLAPPING_SCOPE`
- 상태: PROPOSED · 검토자 null · 판정 null · 공개 HOLD
- 근거: 계획·모델 기대값이 실제 실행 결과를 대신하지 못한다.
- 구별할 범위: 평가 방법의 분류와 파일 모델/운영 상태 확인은 동일 범위가 아니다.
- 사람에게 필요한 판단: 실행 상태 구분을 별도 재사용 단위로 분리할 수 있는가?
- 방향: `COMPARISON_ONLY` · 제안 predicate: `null`

### 주어: 평가 방법과 실행 여부 구분

- ID: `editorial:concept:be068ea6-6e4a-5a8c-bece-26cd167a58c5`; 검토 키: `editorial:concept:be068ea6-6e4a-5a8c-bece-26cd167a58c5`
- 원형: [고정 파일](https://github.com/namola78-svg/securitylearning/blob/19a140b211de943bdfab4ef1480d1c32d433a50b/content/drafts/isms-p-auditor/control-evidence/learning-package.json) · `/concepts/1`
- 정의 버전: `draft-1`
- 편집 과정 소속: `cred:isms_p_auditor`
- 정의: 자료 검토·설명 확인·조건을 정한 동작 비교 계획을 구분하고 계획의 존재를 실행 결과로 바꾸지 않는 편집 개념.
- 개별 정의 판의 승인이 아닌 package revision이며 canonicalId=null이다.
- 본문·문제·카드·실습 참조: block/B3, question/Q3, question/Q4, question/Q5, flashcard/FC4, practice/EX1
- 문맥 참고(개별 정의 전체의 직접 출처 승인이 아님): NIST SP800-53A Rev.5(2022) · January2022 Rev.5 PDF; not a complete comparison with Release5.2.0 · §2.4.1–2.4.2, printed11/PDFphysical22; KISA ISMS-P 인증심사원 자격검정 안내 · Page read2026-10-25; no exam-year attachment snapshot · ISMS-P 인증심사원 자격검정 안내 heading

### 목적어: 기대값과 운영 근거

- ID: `editorial:concept:7f3a55fe-ad28-5527-8382-4cdcd54a3e65`; 검토 키: `editorial:concept:7f3a55fe-ad28-5527-8382-4cdcd54a3e65`
- 원형: [고정 파일](https://github.com/namola78-svg/securitylearning/blob/19a140b211de943bdfab4ef1480d1c32d433a50b/content/drafts/info-sec-industrial-engineer/file-access/learning-package.json) · `/concepts/2`
- 정의 버전: `draft-1`
- 편집 과정 소속: `cred:info_sec_industrial_engineer`
- 정의: 명시한 단순 모델의 계산, 실제 프로세스/파일 상태와 요청 결과의 확인을 구분하는 편집 개념.
- 개별 정의 판의 승인이 아닌 package revision이며 canonicalId=null이다.
- 본문·문제·카드·실습 참조: block/B4, question/Q6, flashcard/FC4, practice/EX1
- 문맥 참고(개별 정의 전체의 직접 출처 승인이 아님): Linux path_resolution(7) · Linux man-pages6.19 displayed; page date2026-02-08 · DESCRIPTION Step2/Step3/Permissions; Linux inode(7) · Linux man-pages6.19 displayed; page date2026-02-08 · The file type and mode; ordinary permission masks

## review:four-package:023

- 분류: `RELATED`
- 상태: PROPOSED · 검토자 null · 판정 null · 공개 HOLD
- 근거: 요청/조치 기록과 실제 대상별 후속 확인을 연결해야 한다.
- 구별할 범위: 권한 회수 개선 확인과 개인정보 기간/보존/사본 조치는 적용 기준과 대상이 다르다.
- 사람에게 필요한 판단: 확인 절차의 공통 부분과 보존 의무 검토를 분리하는가?
- 방향: `COMPARISON_ONLY` · 제안 predicate: `related`

### 주어: 개선 조치의 재확인 연결

- ID: `editorial:concept:6b9d31ad-a6f7-5bf9-9510-856e1ffbbe1f`; 검토 키: `editorial:concept:6b9d31ad-a6f7-5bf9-9510-856e1ffbbe1f`
- 원형: [고정 파일](https://github.com/namola78-svg/securitylearning/blob/19a140b211de943bdfab4ef1480d1c32d433a50b/content/drafts/isms-p-auditor/control-evidence/learning-package.json) · `/concepts/2`
- 정의 버전: `draft-1`
- 편집 과정 소속: `cred:isms_p_auditor`
- 정의: 조치 요청·처리 기록·변경 대상·후속 확인을 연결하여 완료 주장의 근거와 미확인을 구분하는 편집 개념.
- 개별 정의 판의 승인이 아닌 package revision이며 canonicalId=null이다.
- 본문·문제·카드·실습 참조: block/B4, question/Q2, question/Q3, question/Q6, flashcard/FC3, practice/EX1
- 문맥 참고(개별 정의 전체의 직접 출처 승인이 아님): NIST SP800-53A Rev.5(2022) · January2022 Rev.5 PDF; not a complete comparison with Release5.2.0 · §2.4.1–2.4.2, printed11/PDFphysical22; KISA ISMS-P 인증심사원 자격검정 안내 · Page read2026-10-25; no exam-year attachment snapshot · ISMS-P 인증심사원 자격검정 안내 heading

### 목적어: 기간·보존·처리 범위

- ID: `editorial:concept:cadfb533-118f-5e7c-9df9-e300d8d89457`; 검토 키: `editorial:concept:cadfb533-118f-5e7c-9df9-e300d8d89457`
- 원형: [고정 파일](https://github.com/namola78-svg/securitylearning/blob/19a140b211de943bdfab4ef1480d1c32d433a50b/content/drafts/cppg/purpose-retention/learning-package.json) · `/concepts/2`
- 정의 버전: `draft-1`
- 편집 과정 소속: `cred:cppg`
- 정의: 목적 종료·기간의 조건·법령 보존 사유와 저장 위치별 조치 범위를 구분하는 편집 개념.
- 개별 정의 판의 승인이 아닌 package revision이며 canonicalId=null이다.
- 본문·문제·카드·실습 참조: block/B3, block/B4, question/Q4, question/Q5, question/Q6, flashcard/FC3, flashcard/FC4, practice/EX1
- 문맥 참고(개별 정의 전체의 직접 출처 승인이 아님): 개인정보 보호법 관련 조문 · 법률제21445호(2026-03-10), 시행2026-09-11; observed2026-10-25 · 제15조·제16조·제21조 관련 부분; CPPG 제48회 시행 공고 · Notice2026-06-22, exam2026-08-23; not the next sitting blueprint · 자격명·시험 당일 효력 법령 안내

## review:four-package:024

- 분류: `KEEP_DISTINCT`
- 상태: PROPOSED · 검토자 null · 판정 null · 공개 HOLD
- 근거: 허용이라는 단어만으로 같은 판단처럼 보일 수 있다.
- 구별할 범위: 개인정보 처리 근거와 OS 기본 비트 계산의 허용은 별도 법적/기술적 층위다.
- 사람에게 필요한 판단: 비트 허용이 적법한 처리 근거라는 잘못된 경로가 생기지 않는가?
- 방향: `COMPARISON_ONLY` · 제안 predicate: `null`

### 주어: 필요성과 처리 근거 구분

- ID: `editorial:concept:f14facd5-d73c-53df-bbba-48bae3a669f8`; 검토 키: `editorial:concept:f14facd5-d73c-53df-bbba-48bae3a669f8`
- 원형: [고정 파일](https://github.com/namola78-svg/securitylearning/blob/19a140b211de943bdfab4ef1480d1c32d433a50b/content/drafts/cppg/purpose-retention/learning-package.json) · `/concepts/1`
- 정의 버전: `draft-1`
- 편집 과정 소속: `cred:cppg`
- 정의: 업무상 필요·화면의 필수/선택 표시와 적용할 수집/이용 근거를 별도로 확인하는 편집 개념.
- 개별 정의 판의 승인이 아닌 package revision이며 canonicalId=null이다.
- 본문·문제·카드·실습 참조: block/B2, question/Q2, question/Q3, flashcard/FC1, practice/EX1
- 문맥 참고(개별 정의 전체의 직접 출처 승인이 아님): 개인정보 보호법 관련 조문 · 법률제21445호(2026-03-10), 시행2026-09-11; observed2026-10-25 · 제15조·제16조·제21조 관련 부분; CPPG 제48회 시행 공고 · Notice2026-06-22, exam2026-08-23; not the next sitting blueprint · 자격명·시험 당일 효력 법령 안내

### 목적어: 기본 모드와 적용 범주

- ID: `editorial:concept:31a6769e-9eb0-5ba4-87fd-a602709a440e`; 검토 키: `editorial:concept:31a6769e-9eb0-5ba4-87fd-a602709a440e`
- 원형: [고정 파일](https://github.com/namola78-svg/securitylearning/blob/19a140b211de943bdfab4ef1480d1c32d433a50b/content/drafts/info-sec-industrial-engineer/file-access/learning-package.json) · `/concepts/0`
- 정의 버전: `draft-1`
- 편집 과정 소속: `cred:info_sec_industrial_engineer`
- 정의: 대상별 소유자·그룹·기타 중 적용 범주를 선택하고 해당 비트를 읽는 편집 개념.
- 개별 정의 판의 승인이 아닌 package revision이며 canonicalId=null이다.
- 본문·문제·카드·실습 참조: block/B1, block/B3, question/Q1, question/Q3, question/Q4, question/Q5, question/Q6, flashcard/FC1, flashcard/FC3, practice/EX1
- 문맥 참고(개별 정의 전체의 직접 출처 승인이 아님): Linux path_resolution(7) · Linux man-pages6.19 displayed; page date2026-02-08 · DESCRIPTION Step2/Step3/Permissions; Linux inode(7) · Linux man-pages6.19 displayed; page date2026-02-08 · The file type and mode; ordinary permission masks

## review:four-package:025

- 분류: `RELATED`
- 상태: PROPOSED · 검토자 null · 판정 null · 공개 HOLD
- 근거: 성공/허용 표기와 실제 전달·작업 완료를 분리한다.
- 구별할 범위: 로그 코드의 관찰 단계와 비트 모델의 계산은 관찰 근거의 종류가 다르다.
- 사람에게 필요한 판단: 로그 관찰과 모델 산술을 같은 evidence 유형으로 합치지 않는가?
- 방향: `COMPARISON_ONLY` · 제안 predicate: `related`

### 주어: 로그 결과의 관찰 단계

- ID: `editorial:concept:3179f225-5239-54fe-90d7-42c3ea1a0a64`; 검토 키: `editorial:concept:3179f225-5239-54fe-90d7-42c3ea1a0a64`
- 원형: [고정 파일](https://github.com/namola78-svg/securitylearning/blob/19a140b211de943bdfab4ef1480d1c32d433a50b/content/drafts/info-sec-engineer/log-evidence/learning-package.json) · `/concepts/0`
- 정의 버전: `draft-1`
- 편집 과정 소속: `cred:info_sec_engineer`
- 정의: 로그 생성 주체의 필드 계약으로 결과 코드가 뒷받침하는 처리 단계를 한정하는 편집 개념.
- 개별 정의 판의 승인이 아닌 package revision이며 canonicalId=null이다.
- 본문·문제·카드·실습 참조: block/B1, question/Q1, question/Q5, question/Q6, flashcard/FC1, practice/EX1
- 문맥 참고(개별 정의 전체의 직접 출처 승인이 아님): NIST SP 800-61r3 · April2025 final · 인쇄25–26쪽, DE.AE-02·03·04·08; RFC 3339 · July2002 · §4.2·5.6

### 목적어: 기대값과 운영 근거

- ID: `editorial:concept:7f3a55fe-ad28-5527-8382-4cdcd54a3e65`; 검토 키: `editorial:concept:7f3a55fe-ad28-5527-8382-4cdcd54a3e65`
- 원형: [고정 파일](https://github.com/namola78-svg/securitylearning/blob/19a140b211de943bdfab4ef1480d1c32d433a50b/content/drafts/info-sec-industrial-engineer/file-access/learning-package.json) · `/concepts/2`
- 정의 버전: `draft-1`
- 편집 과정 소속: `cred:info_sec_industrial_engineer`
- 정의: 명시한 단순 모델의 계산, 실제 프로세스/파일 상태와 요청 결과의 확인을 구분하는 편집 개념.
- 개별 정의 판의 승인이 아닌 package revision이며 canonicalId=null이다.
- 본문·문제·카드·실습 참조: block/B4, question/Q6, flashcard/FC4, practice/EX1
- 문맥 참고(개별 정의 전체의 직접 출처 승인이 아님): Linux path_resolution(7) · Linux man-pages6.19 displayed; page date2026-02-08 · DESCRIPTION Step2/Step3/Permissions; Linux inode(7) · Linux man-pages6.19 displayed; page date2026-02-08 · The file type and mode; ordinary permission masks

## review:four-package:026

- 분류: `RELATED`
- 상태: PROPOSED · 검토자 null · 판정 null · 공개 HOLD
- 근거: 화면/발언 존재가 곧 판단 근거의 승인은 아니라는 학습 원칙을 공유한다.
- 구별할 범위: 통제 효과의 근거 범위는 법적 처리 근거의 성립 판단과 다르다.
- 사람에게 필요한 판단: 공통 검토 습관만 재사용하고 법령 적용 판단은 분리하는가?
- 방향: `COMPARISON_ONLY` · 제안 predicate: `related`

### 주어: 통제 근거의 주장 범위

- ID: `editorial:concept:fa365448-ecfa-5093-b00f-e435e6ef0d6b`; 검토 키: `editorial:concept:fa365448-ecfa-5093-b00f-e435e6ef0d6b`
- 원형: [고정 파일](https://github.com/namola78-svg/securitylearning/blob/19a140b211de943bdfab4ef1480d1c32d433a50b/content/drafts/isms-p-auditor/control-evidence/learning-package.json) · `/concepts/0`
- 정의 버전: `draft-1`
- 편집 과정 소속: `cred:isms_p_auditor`
- 정의: 자료가 가리키는 대상·환경·기간과 검토하려는 주장을 맞추어 확인 범위를 한정하는 편집 개념.
- 개별 정의 판의 승인이 아닌 package revision이며 canonicalId=null이다.
- 본문·문제·카드·실습 참조: block/B1, block/B2, question/Q1, question/Q2, question/Q4, question/Q6, flashcard/FC1, flashcard/FC2, practice/EX1
- 문맥 참고(개별 정의 전체의 직접 출처 승인이 아님): NIST SP800-53A Rev.5(2022) · January2022 Rev.5 PDF; not a complete comparison with Release5.2.0 · §2.4.1–2.4.2, printed11/PDFphysical22; KISA ISMS-P 인증심사원 자격검정 안내 · Page read2026-10-25; no exam-year attachment snapshot · ISMS-P 인증심사원 자격검정 안내 heading

### 목적어: 필요성과 처리 근거 구분

- ID: `editorial:concept:f14facd5-d73c-53df-bbba-48bae3a669f8`; 검토 키: `editorial:concept:f14facd5-d73c-53df-bbba-48bae3a669f8`
- 원형: [고정 파일](https://github.com/namola78-svg/securitylearning/blob/19a140b211de943bdfab4ef1480d1c32d433a50b/content/drafts/cppg/purpose-retention/learning-package.json) · `/concepts/1`
- 정의 버전: `draft-1`
- 편집 과정 소속: `cred:cppg`
- 정의: 업무상 필요·화면의 필수/선택 표시와 적용할 수집/이용 근거를 별도로 확인하는 편집 개념.
- 개별 정의 판의 승인이 아닌 package revision이며 canonicalId=null이다.
- 본문·문제·카드·실습 참조: block/B2, question/Q2, question/Q3, flashcard/FC1, practice/EX1
- 문맥 참고(개별 정의 전체의 직접 출처 승인이 아님): 개인정보 보호법 관련 조문 · 법률제21445호(2026-03-10), 시행2026-09-11; observed2026-10-25 · 제15조·제16조·제21조 관련 부분; CPPG 제48회 시행 공고 · Notice2026-06-22, exam2026-08-23; not the next sitting blueprint · 자격명·시험 당일 효력 법령 안내

## review:four-package:027

- 분류: `PREREQUISITE`
- 상태: PROPOSED · 검토자 null · 판정 null · 공개 HOLD
- 근거: 경로 각 디렉터리의 x와 대상 파일 r/w를 읽으려면 적용 범주와 비트를 먼저 해석해야 한다.
- 구별할 범위: 단원 내부의 제한된 모델 학습 순서 가설이며 공식 과정 선수 관계나 교육 효과를 입증한 것은 아니다.
- 사람에게 필요한 판단: 비트/범주 해석이 경로 조건 해석의 필수 학습 의존인지 전문가가 확인하는가?
- 방향: `SUBJECT_PREPARES_FOR_OBJECT` · 제안 predicate: `prerequisiteOf`

### 주어: 기본 모드와 적용 범주

- ID: `editorial:concept:31a6769e-9eb0-5ba4-87fd-a602709a440e`; 검토 키: `editorial:concept:31a6769e-9eb0-5ba4-87fd-a602709a440e`
- 원형: [고정 파일](https://github.com/namola78-svg/securitylearning/blob/19a140b211de943bdfab4ef1480d1c32d433a50b/content/drafts/info-sec-industrial-engineer/file-access/learning-package.json) · `/concepts/0`
- 정의 버전: `draft-1`
- 편집 과정 소속: `cred:info_sec_industrial_engineer`
- 정의: 대상별 소유자·그룹·기타 중 적용 범주를 선택하고 해당 비트를 읽는 편집 개념.
- 개별 정의 판의 승인이 아닌 package revision이며 canonicalId=null이다.
- 본문·문제·카드·실습 참조: block/B1, block/B3, question/Q1, question/Q3, question/Q4, question/Q5, question/Q6, flashcard/FC1, flashcard/FC3, practice/EX1
- 문맥 참고(개별 정의 전체의 직접 출처 승인이 아님): Linux path_resolution(7) · Linux man-pages6.19 displayed; page date2026-02-08 · DESCRIPTION Step2/Step3/Permissions; Linux inode(7) · Linux man-pages6.19 displayed; page date2026-02-08 · The file type and mode; ordinary permission masks

### 목적어: 경로 탐색과 대상 행위

- ID: `editorial:concept:d8909e1d-1c9e-58ba-8e8a-19aab4837dcb`; 검토 키: `editorial:concept:d8909e1d-1c9e-58ba-8e8a-19aab4837dcb`
- 원형: [고정 파일](https://github.com/namola78-svg/securitylearning/blob/19a140b211de943bdfab4ef1480d1c32d433a50b/content/drafts/info-sec-industrial-engineer/file-access/learning-package.json) · `/concepts/1`
- 정의 버전: `draft-1`
- 편집 과정 소속: `cred:info_sec_industrial_engineer`
- 정의: 상위 디렉터리 탐색과 기존 일반 파일의 읽기/내용 쓰기 조건을 나누어 확인하는 편집 개념.
- 개별 정의 판의 승인이 아닌 package revision이며 canonicalId=null이다.
- 본문·문제·카드·실습 참조: block/B2, question/Q2, question/Q3, question/Q5, question/Q6, flashcard/FC2, practice/EX1
- 문맥 참고(개별 정의 전체의 직접 출처 승인이 아님): Linux path_resolution(7) · Linux man-pages6.19 displayed; page date2026-02-08 · DESCRIPTION Step2/Step3/Permissions; Linux inode(7) · Linux man-pages6.19 displayed; page date2026-02-08 · The file type and mode; ordinary permission masks

## review:four-package:028

- 분류: `PREREQUISITE`
- 상태: PROPOSED · 검토자 null · 판정 null · 공개 HOLD
- 근거: 상관된 로그로 무엇을 주장할지 판단하기 전에 각 필드/결과 단계의 의미를 읽을 필요가 있다.
- 구별할 범위: 요청 키 연결 자체와 결과 의미 판독은 나눌 수 있어 엄격한 필수 선수인지 미확인이다.
- 사람에게 필요한 판단: 권장 읽기 순서와 검증된 필수 선수를 구분할 수 있는가?
- 방향: `SUBJECT_PREPARES_FOR_OBJECT` · 제안 predicate: `prerequisiteOf`

### 주어: 로그 결과의 관찰 단계

- ID: `editorial:concept:3179f225-5239-54fe-90d7-42c3ea1a0a64`; 검토 키: `editorial:concept:3179f225-5239-54fe-90d7-42c3ea1a0a64`
- 원형: [고정 파일](https://github.com/namola78-svg/securitylearning/blob/19a140b211de943bdfab4ef1480d1c32d433a50b/content/drafts/info-sec-engineer/log-evidence/learning-package.json) · `/concepts/0`
- 정의 버전: `draft-1`
- 편집 과정 소속: `cred:info_sec_engineer`
- 정의: 로그 생성 주체의 필드 계약으로 결과 코드가 뒷받침하는 처리 단계를 한정하는 편집 개념.
- 개별 정의 판의 승인이 아닌 package revision이며 canonicalId=null이다.
- 본문·문제·카드·실습 참조: block/B1, question/Q1, question/Q5, question/Q6, flashcard/FC1, practice/EX1
- 문맥 참고(개별 정의 전체의 직접 출처 승인이 아님): NIST SP 800-61r3 · April2025 final · 인쇄25–26쪽, DE.AE-02·03·04·08; RFC 3339 · July2002 · §4.2·5.6

### 목적어: 연결 근거와 수집 범위

- ID: `editorial:concept:42bf4f7f-0de9-5c9f-8806-966acae289a4`; 검토 키: `editorial:concept:42bf4f7f-0de9-5c9f-8806-966acae289a4`
- 원형: [고정 파일](https://github.com/namola78-svg/securitylearning/blob/19a140b211de943bdfab4ef1480d1c32d433a50b/content/drafts/info-sec-engineer/log-evidence/learning-package.json) · `/concepts/2`
- 정의 버전: `draft-1`
- 편집 과정 소속: `cred:info_sec_engineer`
- 정의: 요청·계정·사람의 연결, 수집 공백과 영향·사고 기준의 미확인을 나누는 편집 개념.
- 개별 정의 판의 승인이 아닌 package revision이며 canonicalId=null이다.
- 본문·문제·카드·실습 참조: block/B3, block/B4, question/Q1, question/Q3, question/Q4, question/Q5, question/Q6, flashcard/FC3, flashcard/FC4, practice/EX1
- 문맥 참고(개별 정의 전체의 직접 출처 승인이 아님): NIST SP 800-61r3 · April2025 final · 인쇄25–26쪽, DE.AE-02·03·04·08; RFC 3339 · July2002 · §4.2·5.6

## review:four-package:029

- 분류: `RELATED`
- 상태: PROPOSED · 검토자 null · 판정 null · 공개 HOLD
- 근거: 시각 품질은 여러 기록의 사건 순서를 판단할 때 연결된다.
- 구별할 범위: 요청 키 기반의 상관은 시간 변환을 완료하지 않아도 가능하므로 일반적인 필수 선수로 승인하지 않는다.
- 사람에게 필요한 판단: 시간순 분석과 요청 키 상관을 구별하여 읽기 경로를 정하는가?
- 방향: `COMPARISON_ONLY` · 제안 predicate: `related`

### 주어: 시간 표기와 시계 품질

- ID: `editorial:concept:442dee9e-c745-52fe-95f7-7b4c07d72887`; 검토 키: `editorial:concept:442dee9e-c745-52fe-95f7-7b4c07d72887`
- 원형: [고정 파일](https://github.com/namola78-svg/securitylearning/blob/19a140b211de943bdfab4ef1480d1c32d433a50b/content/drafts/info-sec-engineer/log-evidence/learning-package.json) · `/concepts/1`
- 정의 버전: `draft-1`
- 편집 과정 소속: `cred:info_sec_engineer`
- 정의: 시간대 변환과 시계 오차·전송 지연·사건 순서의 불확실성을 구분하는 편집 개념.
- 개별 정의 판의 승인이 아닌 package revision이며 canonicalId=null이다.
- 본문·문제·카드·실습 참조: block/B2, question/Q2, question/Q6, flashcard/FC2, practice/EX1
- 문맥 참고(개별 정의 전체의 직접 출처 승인이 아님): NIST SP 800-61r3 · April2025 final · 인쇄25–26쪽, DE.AE-02·03·04·08; RFC 3339 · July2002 · §4.2·5.6

### 목적어: 연결 근거와 수집 범위

- ID: `editorial:concept:42bf4f7f-0de9-5c9f-8806-966acae289a4`; 검토 키: `editorial:concept:42bf4f7f-0de9-5c9f-8806-966acae289a4`
- 원형: [고정 파일](https://github.com/namola78-svg/securitylearning/blob/19a140b211de943bdfab4ef1480d1c32d433a50b/content/drafts/info-sec-engineer/log-evidence/learning-package.json) · `/concepts/2`
- 정의 버전: `draft-1`
- 편집 과정 소속: `cred:info_sec_engineer`
- 정의: 요청·계정·사람의 연결, 수집 공백과 영향·사고 기준의 미확인을 나누는 편집 개념.
- 개별 정의 판의 승인이 아닌 package revision이며 canonicalId=null이다.
- 본문·문제·카드·실습 참조: block/B3, block/B4, question/Q1, question/Q3, question/Q4, question/Q5, question/Q6, flashcard/FC3, flashcard/FC4, practice/EX1
- 문맥 참고(개별 정의 전체의 직접 출처 승인이 아님): NIST SP 800-61r3 · April2025 final · 인쇄25–26쪽, DE.AE-02·03·04·08; RFC 3339 · July2002 · §4.2·5.6

## 검토 범위와 보류

HOLD/UNKNOWN과 null은 승인 대기 상태다. 검토자를 지정하거나 판단을 대신 기록하지 않았다. 정식 canonical/RDF snapshot이 없으므로 기존 편집 정의와의 대조가 범위이며, 외부 원천 재조회·권리 승인·운영 반영은 수행하지 않았다.
