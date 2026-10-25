# 후속 검증 — 다섯 패키지 정식 스키마와 검토표

2026-10-25 KST · PR #118 최초 HEAD `e1a6205a4c2266878d983372c23e21c377aaa095` 위의 추가분

[다섯 패키지 검토 안내](../HANDOFF_V5.ko.md)에서 기존29건 검토표와 새 맥락 후보4건의 양쪽 정의·범위·편집 과정·판/판의 부재·지원 본문/문항/카드/실습·기록된 문맥 참고를 읽을 수 있다. 사람의 판정·검토자·승인을 새로 기록하지 않는다.

## 가져온 범위와 보존

PR #116 후속 HEAD `6b812ebdbf06aae3fc9e3fce83417ef30d0893af`에서 다음3파일을 Git blob SHA 그대로 가져왔다.

- `scripts/four_package_schema_review.py`
- `tests/test_four_package_schema_review.py`
- `content/reviews/four-package-ontology-20261025/handoff.ko.md`

같은 고정 commit의 `render_handoff` 함수는 본문을 그대로 별도 `four_package_handoff_render.py`에 두었다. 전체 원본 파일 blob과 선택 함수 SHA-256을 inputs.json에 기록한다. 기존 four_package_ontology_review.py/회귀/독립 workflow/README를 덮어쓰지 않는다. 이는 #116의 전체 후속 커밋 병합이 아니라 검증에 필요한 추가 자료의 선택 연결이다.

원래 #118의118개 입력 핀·첫 검증 기록·탐색/검토 데이터·#117 원고28파일과 V1–V5는 바꾸지 않는다. 이전 README의 시점별 ‘후속 미포함’과 스키마 NOT_RUN/PASS 기록도 당시 이력이다. 이번 결과는 별도 파일에 기록한다.

## 정식 엔진 범위

기존 hash lock6개 의존성의 환경에서 Draft202012Validator를 사용하고 외부 schema retrieval을 거부한다. 원래 네 패키지 package/practice8문서에 정보처리산업기사 package/practice2문서와 현황 V5 1문서를 추가해 **11문서**를 별도로 확인한다. 기존17모듈/정식71문서의 수에 합산하지 않는다. 기존 schema·lock·runtime DTO는 변경하지 않는다.

권리 누락·공개 승격·canonical ID·공식 매핑 위조를 포함한 **32개 독립 오류 변형**의 거부를 확인한다. 검사기 회귀에서 같은 변형을 반복 실행한 횟수로 이 수를 늘리지 않는다. 기존 네 패키지의24개와 새 프로필8개로 구분한다.

두 검토표는 원형에서 결정적으로 렌더링되며, 기존 정의나 사람 승인 표현을 임의로 바꾸거나 정의를 생략하면 검사에 실패한다. 새4후보는 기존29건 의미 분류와 별개다. 이를33개 승인 관계나196개 canonical 개념으로 부르지 않는다.

실행:

```bash
python scripts/five_package_schema_followup.py
python -m unittest discover -s tests -p 'test_four_package_schema_review.py' -v
python -m unittest discover -s tests -p 'test_five_package_schema_followup.py' -v
```

[현재 정식 엔진 결과](schema-result.json) · [현재 회귀/보존 결과](validation.json) · [고정 입력/원천](inputs.json)

## 승인 경계

공식 출제기준 판·세부 항목·동등성·성취·학습 효과·법령/권리 최신성을 승인하지 않는다. 관계 PROPOSED·검토자/판정=null·canonical/학습 evidence 쓰기0·officialMappings=[]·권리 UNKNOWN·전문가/공식 매핑/권리 확인/공개 HOLD·publishable=false다.

교육용 SQL/셸·실제 파일/권한·운영 DB·브라우저/제품·SHACL/RDF·학습자 시험은 이번 후속에서 NOT_RUN이다. 원격 CI는 제출 HEAD의 실제 실행 여부를 별도로 관찰한다. main/선행 Draft 병합·배포·CI 수동 재실행·runner/결제/필수 검사 설정 변경은 없다.


## 이번 실제 로컬 결과

- 정식 Draft202012 엔진11문서 PASS, 독립 오류 변형32건 모두 거부.
- 새 후속10회귀·원형으로 가져온 schema8회귀, 총18개 PASS.
- 기존 PR118 새18·네 패키지47·교재 연결22·합성 온톨로지19, 총106개 보존 회귀 PASS.
- 기존 필수5개/정식71문서 PASS. 신규11문서는 별도 집필 범위이며71에 합산하지 않는다.
- 양쪽 정의를 담은 기존29건 검토표와 신규4건 맥락 검토표의 원형 렌더링 대조 PASS.
- 새/가져온 문서 로컬 링크5개와 추가 workflow YAML/read-only/5분 설정 대조 PASS.
- 읽기 전용 검증에서 교육 예제·운영 작업·canonical/학습 evidence 쓰기0.

원격 검증은 제출 후 실제 run/job/runner/steps를 PR 본문에 기록한다. 과거 PASS/NOT_RUN 기록은 그대로 보존했다.
