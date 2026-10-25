# SELECT 읽기 보충 — 검토와 재현

2026-10-25 KST · #118 고정 HEAD `6d436e3ad66e4688994bd555a11539530c5c7296` 위의 별도 콘텐츠 Draft

[본문](lesson.ko.md) · [문항/실습](practice.ko.json) · [정답·해설](answers.ko.md) · [편집 보충 그래프](learning-supplement.json) · [두 단원 읽기 순서](../../../../INFO_PROCESS_INDUSTRIAL_READING_PATH_20261025.md)

기존 테이블·키 단원을 잇는4목표·4본문 절·6조회 사례·6문항/6해설·4카드·실습1개다. 37엔티티/111관계/37권리 검토 기록은 별도 보충 범위다. 기존5패키지/196엔티티/607관계·V1–V5 현황·공식 매핑·원고·질문·해설·schema/lock/검증기는 원형을 보존한다. 이번37개를 기존 V5 수에 소급 합산하지 않는다.

초기 입력은 부모 lab.sql 원형의 device2/inspection3행과 새 추가1행이다. 새 메모리 연결에서만 구성하며 부모 파일·초기 자료·receipt를 수정하지 않는다. six SELECT의 전체 열 이름·전체 행·순서·before/after 자료를 대조한다. S3/S4는 AND/OR 괄호의 반례를, S5는 복수 정렬과 동률을, S6은 빈 결과를 다룬다. 기존 JOIN/집계/NULL 심화 원고를 복제하지 않는다.

정식 Draft202012 별도3문서(supplement/practice/queries)와 참조·관계·목표/문항/해설·권리·부모 해시·고유 ID·로컬 링크를 검사한다. 기존 hash lock의6개 의존성을 사용하고 외부 schema retrieval을 차단한다. 새 schema는 PROPOSED 편집 프로필이며 runtime DTO가 아니다.

실행:

```bash
python content/drafts/info-process-industrial-engineer/tables-keys/select-reading/verify_queries.py
python scripts/select_reading_review.py
python -m unittest discover -s tests -p 'test_select_reading.py' -v
```

현재 실행 근거는 [조회 receipt](execution.receipt.json)와 [검증 결과](validation.json)다. SQL 기대값은 합성 자료이며 실제 장비·점검·인증/인가·업무 승인·공식 범위·학습자 성취를 입증하지 않는다. 공식 매핑·전문가·권리 확인·공개 HOLD·rightsStatus=UNKNOWN·publishable=false, canonical/학습 evidence 쓰기0이다. main/선행 Draft 병합·배포·운영 DB/실제 계정·CI 수동 재실행·runner/결제 설정 변경은 없다.


## 이번 실제 검증


- 신규 Draft202012 별도3문서/37엔티티/111관계/37권리/18답안 기준/19로컬 링크 PASS.
- Python3.12.14·SQLite3.53.1의6개 메모리 SELECT: 전체 열·행·순서와 원본 자료 불변 PASS.
- 새 회귀9개 PASS. 기존 schema/검토표/교재 연결/온톨로지 회귀124개 PASS.
- 기존 필수5개·정식71문서 및 별도5패키지11문서/32승격 변형 검사 PASS.
- 신규 보충37개와 기존196개를 합친233개 편집 ID 충돌0. 기존5패키지/V5 수는 변경하지 않음.
- 새 독립 workflow YAML·read-only/5분 설정 대조 PASS.

[전체 현재 검증 요약](../../../../validation/evidence/select-reading/validation-summary.json)과 원시 실행 로그는 새 evidence 폴더에 기록했다. 원격 CI는 제출 HEAD의 실제 검사 여부를 PR에서 별도로 관찰한다. 로컬 PASS를 원격/실제 제품/학습 성취 PASS로 바꾸지 않는다.
