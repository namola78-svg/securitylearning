# TA07 보고서 작성 보조 자료 — 2026-10-26

[학습자 워크북](workbook.ko.md) · [빈 답안/예시·추적 데이터](worksheet.json) · [새 데이터 프로필](worksheet.schema.json) · [입력 핀](source-pins.json) · [검증 결과](validation.json) · [회귀 로그](unittest.log) · [기존 탐색 결과](preserved-navigation-validation.json) · [보존 회귀 로그](preserved-navigation.log) · [추가 확인](local-checks.json)

기존 TA07-EX1의 기록 항목을 실제 작성 양식과 편집 완성 예시로 구체화했다. 목표3·문항3·기존 실습 ID와 개념/본문/해설/카드 연결을 재사용한다. 새 원고 설명 보조 자료이며, 새 독립 패키지·문항 ID·온톨로지 엔티티를 추가한 것은 아니다. 현황의6패키지/226엔티티/726관계/전체 완성0을 바꾸지 않는다.

원본 의사코드·G1~G4의 NOT_RUN을 유지하고, 별도 모델의 기존 receipt에서 읽은 과거 합성 관찰은 전용 칸에 제시한다. reviewer7의 ALLOW→DENY와 소유권이 남는 owner7의 ALLOW→ALLOW를 구분한다. 원본 코드 소견·예상 영향·합성 대조군·실제 서비스 재현·동시 철회/캐시 보장을 구별한 보고서 예시를 제공한다.

빈 답안·예측·관찰·보고서 항목은 모두 null이며 learnerState/learnerCompletion=NOT_OBSERVED·score=null·scored=false·automaticGrading=false다. 예시는 학습자의 답안·수행·전문가 판정이 아니다. 판독 기준을 자동 점수/합격선으로 바꾸지 않는다.

PR #123의 고정 HEAD `2006a63a2619ac45f83af6939f87a984d869c620`에 있는 원형을 읽었다. 이 후속 검증기는 교육 모델을 실행하지 않고 기존 receipt를 변경하지 않는다. 새 워크북 데이터1문서의 Draft202012·결정적 렌더링·원형 참조를 검사한다. 이번에 기존 탐색 회귀18개와 보존 schema15문서도 실제 재검사했으며, 신규 워크북19회귀/1문서와 따로 집계한다. 기존 SW22회귀·검토124회귀·전체 제품/브라우저는 이번 후속에서 NOT_RUN이다.

재현(CPython3.12·기존6개 hash lock 의존성):

```bash
python scripts/sw_report_workbook.py
python -m unittest discover -s tests -p 'test_sw_report_workbook.py' -v
```

[기존 본문](../lesson.ko.md) · [기존 실습](../lab.ko.md) · [기존 원형/ID](../source-scope.json) · [기존 온톨로지 후보](../ontology-candidates.ko.md) · [기존 V6 탐색](../../../../bridges/handbook-v47/PACKAGES_V6.ko.md)

공식 매핑·canonical ID·전문가·권리 확인·운영 공개 HOLD, 권리 UNKNOWN·publishable=false. 원형 NOT_REVIEWED와 편집 연결 PROPOSED를 구분한다. 운영 DB·실제 계정·학습 evidence·배포·선행 Draft/main 병합·수동 CI 재실행·runner/결제/필수 검사 설정은 변경하지 않는다.
