# SW 학습 경로 통합 후보 — 2026-10-26

[학습자 읽기·비교 안내](STUDY_PATH.ko.md) · [경로/사례/개념 JSON](index.json) · [부모/보존](lineage.json) · [검증](validation.json) · [신규 회귀](unittest.log) · [TA07 워크북 회귀](preserved-workbook.log) · [TD07 회귀](preserved-metadata.log) · [TA07 인가 회귀](preserved-authorization.log) · [기존 탐색 회귀](preserved-navigation.log) · [추가 확인](local-checks.json)

PR #126의 TA07 보고서 워크북과 PR #128의 TD07 패키지를 별도 후보에서 함께 읽도록 연결한다. 두 원본은 Draft·미병합과 고정 HEAD를 유지한다. 공통 #123의1012개 blob에서 #126은13개, #128은26개를 추가했으며 경로 교집합0이다. 합집합1051개 원형 blob을 수정하지 않고 연결 자료만 추가한다.

이 안내는 새 패키지/문항/온톨로지 엔티티/의미 후보를 늘리지 않는다. 기존7패키지/250엔티티/816관계/26목표 경로, SW2패키지/54엔티티/209관계/5목표를 유지한다. 패키지 보유 과정6·전체 완성0·정보처리기사 후보17모듈과 내부6 credential/1 program 분류를 보존한다. 읽기 순서는 편집 제안이며 공식 선수 관계가 아니다.

TA07의 객체 read 인가와 TD07의 입력 메타데이터 계약은 다른 판정이다. G1 read 허용을 업로드 허가로, P1 메타데이터 통과를 파일 안전으로, P2 거절을 악성 판정으로 전용하지 않는다. P4 bool true와 int1을 같은 JSON 값으로 처리하지 않는다. 여섯 개념은 기존 정의/ID를 재사용한 안내이며 새 동등/계층 관계가 아니다.

새 통합 검증기는 읽기 전용 진입점만 호출하며 교육 코드를 실행하지 않는다. 별도로 보존 회귀를 돌릴 때 발생한 교육 모델 재실행은 그 로그에 따른 현재 합성 관찰로 구분하고, 부모 receipt/원본 NOT_RUN을 바꾸지 않는다. 같은16메타데이터 사례·10인가 사례를 반복 실행한 횟수로 독립 사례 수를 늘리지 않는다. 실제 인증/HTTP/업로드/파일 내용/업로드 인가/동시 철회·캐시/학습자 시험 NOT_RUN.

재현(CPython3.12·기존6개 hash lock 엔진):

```bash
python scripts/sw_learning_path.py
python -m unittest discover -s tests -p 'test_sw_learning_path.py' -v
```

[TA07 워크북](../../drafts/sw-weakness/object-authorization/report-workbook/workbook.ko.md) · [TD07 본문](../../drafts/sw-weakness/upload-metadata/lesson.ko.md) · [TD07 과거 합성 기록](../../drafts/sw-weakness/upload-metadata/execution.receipt.json) · [기존 V7 탐색](../../bridges/handbook-v47/PACKAGES_V7.ko.md)

공식 매핑·canonical ID·전문가·권리 확인·운영 공개 HOLD, 권리 UNKNOWN·검토자/판정=null·publishable=false. canonical/학습 evidence 쓰기0. 원형·기존 schema·입력 핀·workflow·현황·과거 receipt를 덮어쓰지 않는다. main/원본 PR의 GitHub 병합·원본 refs 변경·force push·배포·운영 DB/실제 계정/권한·수동 CI 재실행·runner/결제/필수 검사 설정 변경은 없다.
